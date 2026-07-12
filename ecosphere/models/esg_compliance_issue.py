# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


SEVERITY_PENALTY = {
    'low': 2,
    'medium': 5,
    'high': 10,
    'critical': 20,
}


class EsgComplianceIssue(models.Model):
    _name = 'esg.compliance.issue'
    _description = 'Compliance Issue'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'due_date, severity desc'

    name = fields.Char(
        required=True, copy=False, readonly=True, default='New', index=True)
    title = fields.Char(required=True, tracking=True)
    audit_id = fields.Many2one(
        'esg.audit', string='Audit', ondelete='set null', tracking=True)
    department_id = fields.Many2one(
        related='audit_id.department_id', store=True, string='Department')
    severity = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ], required=True, default='medium', tracking=True)
    description = fields.Html()
    owner_id = fields.Many2one(
        'res.users', string='Owner', required=True, tracking=True)
    due_date = fields.Date(required=True, tracking=True)
    state = fields.Selection([
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ], default='open', tracking=True)
    is_overdue = fields.Boolean(
        compute='_compute_is_overdue', store=True, string='Overdue')

    @api.depends('due_date', 'state')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for issue in self:
            issue.is_overdue = bool(
                issue.due_date and issue.due_date < today
                and issue.state in ('open', 'in_progress'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'esg.compliance.issue') or 'New'
        issues = super().create(vals_list)
        issues._notify_owner_new_issue()
        return issues

    def _notify_owner_new_issue(self):
        """Notify the owner that a new compliance issue was raised."""
        if not self.env['ir.config_parameter'].sudo().get_param(
                'ecosphere.notify_compliance', 'True') == 'True':
            return
        for issue in self:
            if issue.owner_id:
                issue.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=issue.owner_id.id,
                    note=_("New compliance issue assigned to you: %s", issue.title))

    def action_start(self):
        self.write({'state': 'in_progress'})

    def action_resolve(self):
        self.write({'state': 'resolved'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_reopen(self):
        self.write({'state': 'open'})

    @api.model
    def _cron_flag_overdue(self):
        """Daily cron: flag overdue open issues and remind their owners."""
        today = fields.Date.context_today(self)
        overdue = self.search([
            ('state', 'in', ('open', 'in_progress')),
            ('due_date', '<', today),
        ])
        overdue._compute_is_overdue()
        notify = self.env['ir.config_parameter'].sudo().get_param(
            'ecosphere.notify_compliance', 'True') == 'True'
        for issue in overdue:
            if notify and issue.owner_id and not issue.activity_ids:
                issue.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=issue.owner_id.id,
                    note=_("Compliance issue '%s' is overdue (due %s).",
                           issue.title, issue.due_date))
        return True
