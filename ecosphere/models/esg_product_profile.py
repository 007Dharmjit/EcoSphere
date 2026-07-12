# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgProductProfile(models.Model):
    _name = 'esg.product.profile'
    _description = 'Product ESG Profile'
    _order = 'product_id'

    product_id = fields.Many2one(
        'product.product', required=True, ondelete='cascade')
    emission_factor_id = fields.Many2one(
        'esg.emission.factor', string='Emission Factor',
        domain="[('source_model', 'in', ('purchase', 'manual'))]",
        help="Preferred emission factor used when this product is purchased.")
    recyclable = fields.Boolean()
    eco_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Fair'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], default='3', string='Eco Rating')
    notes = fields.Text()
    active = fields.Boolean(default=True)

    _product_uniq = models.Constraint(
        'unique(product_id)',
        'This product already has an ESG profile.',
    )

    @api.depends('product_id')
    def _compute_display_name(self):
        for record in self:
            record.display_name = record.product_id.display_name or ''
