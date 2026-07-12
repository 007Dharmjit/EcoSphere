# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgCsrActivity(models.Model):
    _name = 'esg.csr.activity'
    _description = 'CSR Activity'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, tracking=True)
    category_id = fields.Many2one(
        'esg.category', string='Category',
        domain="[('type', '=', 'csr')]", tracking=True)
    department_id = fields.Many2one('esg.department', string='Department', tracking=True)
    date = fields.Date(default=fields.Date.context_today, tracking=True)
    location = fields.Char()
    description = fields.Html()
    points = fields.Integer(
        default=10, help="Points awarded to each employee whose participation is approved.")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('open', 'Open'),
        ('closed', 'Closed'),
        ('cancelled', 'Cancelled'),
    ], default='draft', tracking=True)
    participant_ids = fields.One2many(
        'esg.participation', 'activity_id', string='Participants')
    participant_count = fields.Integer(
        compute='_compute_participant_count', string='# Participants')
    active = fields.Boolean(default=True)

    _points_positive = models.Constraint(
        'CHECK(points >= 0)',
        'CSR activity points cannot be negative.',
    )

    @api.depends('participant_ids')
    def _compute_participant_count(self):
        for activity in self:
            activity.participant_count = len(activity.participant_ids)

    def action_open(self):
        self.write({'state': 'open'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})
