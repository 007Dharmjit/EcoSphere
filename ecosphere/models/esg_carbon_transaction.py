# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgCarbonTransaction(models.Model):
    _name = 'esg.carbon.transaction'
    _description = 'Carbon Transaction'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'
    _rec_name = 'reference'

    reference = fields.Char(
        required=True, copy=False, readonly=True, default='New', index=True)
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    department_id = fields.Many2one('esg.department', string='Department', tracking=True)
    emission_factor_id = fields.Many2one(
        'esg.emission.factor', string='Emission Factor', required=True, tracking=True)
    source_model = fields.Selection([
        ('purchase', 'Purchase'),
        ('expense', 'Expense'),
        ('fleet_fuel', 'Fleet Fuel'),
        ('manual', 'Manual'),
    ], required=True, default='manual', tracking=True)
    source_reference = fields.Char(
        string='Source Document',
        help="Human-readable reference of the ERP record that generated this "
             "transaction (e.g. the purchase order number).")
    quantity = fields.Float(required=True, default=1.0)
    unit = fields.Char(related='emission_factor_id.unit', readonly=True)
    co2e_kg = fields.Float(
        string='CO₂e (kg)', compute='_compute_co2e', store=True,
        aggregator='sum', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
    ], default='draft', tracking=True)
    notes = fields.Text()
    company_id = fields.Many2one(
        'res.company', default=lambda self: self.env.company)

    @api.depends('quantity', 'emission_factor_id.factor_value')
    def _compute_co2e(self):
        for record in self:
            record.co2e_kg = record.quantity * record.emission_factor_id.factor_value

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'esg.carbon.transaction') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_draft(self):
        self.write({'state': 'draft'})
