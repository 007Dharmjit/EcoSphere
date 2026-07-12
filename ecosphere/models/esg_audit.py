# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgAudit(models.Model):
    _name = 'esg.audit'
    _description = 'Governance Audit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'planned_date desc, id desc'

    name = fields.Char(
        required=True, copy=False, readonly=True, default='New', index=True)
    title = fields.Char(required=True, tracking=True)
    audit_type = fields.Selection([
        ('env', 'Environmental'),
        ('social', 'Social'),
        ('gov', 'Governance'),
    ], required=True, default='gov', tracking=True)
    department_id = fields.Many2one('esg.department', string='Department', tracking=True)
    auditor_id = fields.Many2one(
        'res.users', string='Auditor', default=lambda self: self.env.user, tracking=True)
    planned_date = fields.Date(default=fields.Date.context_today, tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], default='draft', tracking=True)
    finding_ids = fields.One2many(
        'esg.compliance.issue', 'audit_id', string='Findings')
    finding_count = fields.Integer(
        compute='_compute_finding_count', string='# Findings')
    summary = fields.Html()

    @api.depends('finding_ids')
    def _compute_finding_count(self):
        for audit in self:
            audit.finding_count = len(audit.finding_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'esg.audit') or 'New'
        return super().create(vals_list)

    def action_start(self):
        self.write({'state': 'in_progress'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_view_findings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Findings',
            'res_model': 'esg.compliance.issue',
            'view_mode': 'list,form',
            'domain': [('audit_id', '=', self.id)],
            'context': {'default_audit_id': self.id},
        }
