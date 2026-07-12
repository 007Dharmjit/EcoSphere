# -*- coding: utf-8 -*-
from odoo import fields, models


class EsgBadge(models.Model):
    _name = 'esg.badge'
    _description = 'ESG Badge'
    _order = 'rule_value, name'

    name = fields.Char(required=True)
    description = fields.Text()
    icon = fields.Image(string='Icon', max_width=256, max_height=256)
    rule_type = fields.Selection([
        ('xp_threshold', 'XP Threshold'),
        ('challenge_count', 'Completed Challenge Count'),
    ], required=True, default='xp_threshold',
        help="Metric checked against the rule value to auto-award this badge.")
    rule_value = fields.Integer(
        required=True, default=100,
        help="Employee earns the badge when the tracked metric reaches this value.")
    employee_ids = fields.Many2many(
        'hr.employee', 'esg_employee_badge_rel', 'badge_id', 'employee_id',
        string='Awarded To')
    holder_count = fields.Integer(
        compute='_compute_holder_count', string='# Holders')
    active = fields.Boolean(default=True)

    _rule_value_positive = models.Constraint(
        'CHECK(rule_value >= 0)',
        'The unlock rule value cannot be negative.',
    )

    def _compute_holder_count(self):
        for badge in self:
            badge.holder_count = len(badge.employee_ids)

    def _is_satisfied_by(self, employee):
        """Return True when the given employee meets this badge's unlock rule."""
        self.ensure_one()
        if self.rule_type == 'xp_threshold':
            return employee.esg_xp >= self.rule_value
        return employee.esg_completed_challenges >= self.rule_value
