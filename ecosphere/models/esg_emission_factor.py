# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgEmissionFactor(models.Model):
    _name = 'esg.emission.factor'
    _description = 'Carbon Emission Factor'
    _order = 'source_model, name'

    name = fields.Char(required=True)
    source_model = fields.Selection([
        ('purchase', 'Purchase'),
        ('expense', 'Expense'),
        ('fleet_fuel', 'Fleet Fuel'),
        ('manual', 'Manual'),
    ], required=True, default='manual',
        help="Which ERP operation this factor is matched against when carbon "
             "transactions are auto-created.")
    unit = fields.Char(
        required=True, default='unit',
        help="Unit of the quantity the factor is multiplied by "
             "(e.g. kg, litre, km, currency).")
    factor_value = fields.Float(
        string='Factor (kg CO₂e / unit)', required=True, default=1.0,
        digits=(16, 4),
        help="Kilograms of CO₂-equivalent emitted per unit of activity.")
    valid_from = fields.Date(default=fields.Date.context_today)
    company_id = fields.Many2one(
        'res.company', default=lambda self: self.env.company)
    active = fields.Boolean(default=True)

    _factor_value_positive = models.Constraint(
        'CHECK(factor_value >= 0)',
        'The emission factor value cannot be negative.',
    )

    @api.depends('name', 'unit')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.name} ({record.factor_value} kg/{record.unit})"

    @api.model
    def _match_factor(self, source_model, company=None):
        """Return the best active emission factor for a given source model.

        Picks the most recently valid active factor for that source, falling
        back to the company scope. Returns an empty recordset if none match.
        """
        domain = [('source_model', '=', source_model), ('active', '=', True)]
        if company:
            domain += ['|', ('company_id', '=', company.id), ('company_id', '=', False)]
        return self.search(domain, order='valid_from desc, id desc', limit=1)
