# -*- coding: utf-8 -*-
"""Auto Emission Calculation hooks.

When the ``ecosphere.auto_emission_calc`` setting is ON (default), confirming a
purchase order, posting an expense or logging a fleet service auto-creates a
confirmed ``esg.carbon.transaction`` using the matching active emission factor.
Each source line/record is stamped with a unique ``source_reference`` so
re-confirming a document does not double-count emissions.
"""
from odoo import api, models


class EsgEmissionMixin(models.AbstractModel):
    _name = 'esg.emission.mixin'
    _description = 'ESG Auto-Emission Helper'

    @api.model
    def _auto_emission_enabled(self):
        return self.env['ir.config_parameter'].sudo().get_param(
            'ecosphere.auto_emission_calc', 'True') == 'True'

    @api.model
    def _create_carbon_transaction(self, factor, quantity, source_model,
                                   source_reference, date=False,
                                   department=False, company=False):
        """Create a confirmed carbon transaction.

        No-op without a factor, without a quantity, or when a transaction for
        the same source reference already exists (idempotent on re-confirm).
        """
        Carbon = self.env['esg.carbon.transaction'].sudo()
        if not factor or not quantity or not source_reference:
            return Carbon.browse()
        if Carbon.search_count([
                ('source_model', '=', source_model),
                ('source_reference', '=', source_reference)]):
            return Carbon.browse()
        return Carbon.create({
            'emission_factor_id': factor.id,
            'quantity': quantity,
            'source_model': source_model,
            'source_reference': source_reference,
            'date': date or False,
            'department_id': department and department.id or False,
            'company_id': (company or self.env.company).id,
            'state': 'confirmed',
        })


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def button_confirm(self):
        res = super().button_confirm()
        Mixin = self.env['esg.emission.mixin']
        if not Mixin._auto_emission_enabled():
            return res
        Factor = self.env['esg.emission.factor']
        Profile = self.env['esg.product.profile']
        for order in self.filtered(lambda o: o.state == 'purchase'):
            generic = Factor._match_factor('purchase', order.company_id)
            for line in order.order_line.filtered(lambda l: l.product_qty > 0):
                # Prefer the product's own ESG profile factor, else the generic one.
                profile = Profile.search([('product_id', '=', line.product_id.id)], limit=1)
                factor = profile.emission_factor_id or generic
                Mixin._create_carbon_transaction(
                    factor, line.product_qty, 'purchase',
                    f"{order.name} · {line.product_id.display_name} [L{line.id}]",
                    date=order.date_order and order.date_order.date(),
                    company=order.company_id)
        return res


class HrExpense(models.Model):
    _inherit = 'hr.expense'

    def action_post(self):
        res = super().action_post()
        Mixin = self.env['esg.emission.mixin']
        if not Mixin._auto_emission_enabled():
            return res
        Factor = self.env['esg.emission.factor']
        for expense in self:
            factor = Factor._match_factor('expense', expense.company_id)
            Mixin._create_carbon_transaction(
                factor, expense.total_amount, 'expense',
                f"{expense.name} [E{expense.id}]",
                date=expense.date,
                department=expense.employee_id.esg_department_id,
                company=expense.company_id)
        return res


class FleetVehicleLogServices(models.Model):
    _inherit = 'fleet.vehicle.log.services'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        Mixin = self.env['esg.emission.mixin']
        if not Mixin._auto_emission_enabled():
            return records
        Factor = self.env['esg.emission.factor']
        for record in records.filtered(lambda r: r.amount):
            factor = Factor._match_factor('fleet_fuel', record.company_id)
            Mixin._create_carbon_transaction(
                factor, record.amount, 'fleet_fuel',
                f"{record.vehicle_id.display_name or 'Fleet'} [S{record.id}]",
                date=record.date, company=record.company_id)
        return records
