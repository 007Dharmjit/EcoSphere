# -*- coding: utf-8 -*-
from odoo import fields, models


class EsgCategory(models.Model):
    _name = 'esg.category'
    _description = 'ESG Category'
    _order = 'type, name'

    name = fields.Char(required=True)
    type = fields.Selection([
        ('csr', 'CSR Activity'),
        ('challenge', 'Challenge'),
    ], required=True, default='csr',
        help="Where this category can be used. CSR categories apply to CSR "
             "activities, Challenge categories apply to gamification challenges.")
    description = fields.Char()
    active = fields.Boolean(default=True)

    _name_type_uniq = models.Constraint(
        'unique(name, type)',
        'A category with this name already exists for this type.',
    )
