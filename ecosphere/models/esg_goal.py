# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgGoal(models.Model):
    _name = 'esg.goal'
    _description = 'ESG Sustainability Goal'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'deadline, name'

    name = fields.Char(required=True, tracking=True)
    department_id = fields.Many2one('esg.department', string='Department', tracking=True)
    target_type = fields.Selection([
        ('reduce_emissions', 'Reduce Emissions'),
        ('csr_participation', 'CSR Participation'),
        ('compliance', 'Compliance'),
    ], required=True, default='reduce_emissions', tracking=True)
    target_value = fields.Float(required=True, help="Target value in the goal unit.")
    unit = fields.Char(default='kg CO₂e')
    deadline = fields.Date(tracking=True)
    current_value = fields.Float(
        compute='_compute_progress', string='Current Value', store=False)
    progress = fields.Float(
        compute='_compute_progress', string='Progress (%)', store=False,
        help="How close the goal is to being met, as a percentage.")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('achieved', 'Achieved'),
        ('missed', 'Missed'),
    ], default='draft', tracking=True)
    active = fields.Boolean(default=True)

    _target_value_positive = models.Constraint(
        'CHECK(target_value >= 0)',
        'The goal target value cannot be negative.',
    )

    @api.depends('target_type', 'target_value', 'department_id')
    def _compute_progress(self):
        Carbon = self.env['esg.carbon.transaction']
        Participation = self.env['esg.participation']
        Issue = self.env['esg.compliance.issue']
        for goal in self:
            current = 0.0
            progress = 0.0
            if goal.target_type == 'reduce_emissions':
                # Lower emissions than the target = better. 100% when at/under target.
                domain = [('state', '=', 'confirmed')]
                if goal.department_id:
                    domain.append(('department_id', '=', goal.department_id.id))
                current = sum(Carbon.search(domain).mapped('co2e_kg'))
                if goal.target_value:
                    progress = min(100.0, (goal.target_value / current) * 100.0) if current else 100.0
            elif goal.target_type == 'csr_participation':
                domain = [('approval_status', '=', 'approved')]
                if goal.department_id:
                    domain.append(('activity_id.department_id', '=', goal.department_id.id))
                current = float(Participation.search_count(domain))
                if goal.target_value:
                    progress = min(100.0, (current / goal.target_value) * 100.0)
            else:  # compliance
                domain = [('state', 'in', ('resolved', 'closed'))]
                if goal.department_id:
                    domain.append(('department_id', '=', goal.department_id.id))
                current = float(Issue.search_count(domain))
                if goal.target_value:
                    progress = min(100.0, (current / goal.target_value) * 100.0)
            goal.current_value = current
            goal.progress = progress

    def action_activate(self):
        self.write({'state': 'active'})

    def action_mark_achieved(self):
        self.write({'state': 'achieved'})

    def action_mark_missed(self):
        self.write({'state': 'missed'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})
