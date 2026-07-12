# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class EsgPolicy(models.Model):
    _name = 'esg.policy'
    _description = 'ESG Policy'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'effective_date desc, name'

    name = fields.Char(required=True, tracking=True)
    category = fields.Selection([
        ('env', 'Environmental'),
        ('social', 'Social'),
        ('gov', 'Governance'),
    ], required=True, default='gov', tracking=True)
    description = fields.Html()
    attachment = fields.Binary(string='Document')
    attachment_filename = fields.Char(string='Document Filename')
    effective_date = fields.Date(default=fields.Date.context_today, tracking=True)
    requires_acknowledgement = fields.Boolean(default=True, tracking=True)
    acknowledgement_ids = fields.One2many(
        'esg.policy.acknowledgement', 'policy_id', string='Acknowledgements')
    ack_rate = fields.Float(
        compute='_compute_ack_rate', string='Acknowledged (%)', store=False)
    active = fields.Boolean(default=True)

    @api.depends('acknowledgement_ids.state')
    def _compute_ack_rate(self):
        for policy in self:
            acks = policy.acknowledgement_ids
            done = acks.filtered(lambda a: a.state == 'acknowledged')
            policy.ack_rate = (len(done) / len(acks) * 100.0) if acks else 0.0

    def action_request_acknowledgement(self):
        """Create pending acknowledgements for all active employees."""
        Ack = self.env['esg.policy.acknowledgement']
        employees = self.env['hr.employee'].search([])
        for policy in self.filtered('requires_acknowledgement'):
            existing = policy.acknowledgement_ids.mapped('employee_id')
            for employee in employees - existing:
                Ack.create({'policy_id': policy.id, 'employee_id': employee.id})
        return True

    @api.model
    def _cron_policy_reminders(self):
        """Weekly cron: ensure acknowledgements exist and remind employees
        with pending acknowledgements (if the toggle is on)."""
        policies = self.search([('requires_acknowledgement', '=', True)])
        policies.action_request_acknowledgement()
        if not self.env['ir.config_parameter'].sudo().get_param(
                'ecosphere.notify_policy', 'True') == 'True':
            return True
        pending = self.env['esg.policy.acknowledgement'].search([
            ('state', '=', 'pending'),
            ('policy_id.requires_acknowledgement', '=', True),
        ])
        for ack in pending:
            user = ack.employee_id.user_id
            if user and not ack.activity_ids:
                ack.activity_schedule(
                    'mail.mail_activity_data_todo', user_id=user.id,
                    note=_("Please acknowledge the policy '%s'.", ack.policy_id.name))
        return True


class EsgPolicyAcknowledgement(models.Model):
    _name = 'esg.policy.acknowledgement'
    _description = 'Policy Acknowledgement'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    policy_id = fields.Many2one(
        'esg.policy', string='Policy', required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True)
    acknowledged_date = fields.Date()
    state = fields.Selection([
        ('pending', 'Pending'),
        ('acknowledged', 'Acknowledged'),
    ], default='pending', tracking=True)
    user_id = fields.Many2one(
        related='employee_id.user_id', store=True, string='Related User')

    _policy_employee_uniq = models.Constraint(
        'unique(policy_id, employee_id)',
        'This employee already has an acknowledgement record for this policy.',
    )

    def action_acknowledge(self):
        self.write({
            'state': 'acknowledged',
            'acknowledged_date': fields.Date.context_today(self),
        })
        for ack in self:
            ack.message_post(body=_("Policy '%s' acknowledged.", ack.policy_id.name))
