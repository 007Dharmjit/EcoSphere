# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.tools import date_utils

from .esg_compliance_issue import SEVERITY_PENALTY


class EsgDepartmentScore(models.Model):
    _name = 'esg.department.score'
    _description = 'Department ESG Score'
    _order = 'period desc, total_score desc'
    _rec_name = 'department_id'

    department_id = fields.Many2one(
        'esg.department', string='Department', required=True, ondelete='cascade')
    period = fields.Char(
        required=True, default=lambda self: fields.Date.context_today(self).strftime('%Y-%m'),
        help="Scoring period in YYYY-MM format.")
    environmental_score = fields.Float(string='Environmental', aggregator='avg')
    social_score = fields.Float(string='Social', aggregator='avg')
    governance_score = fields.Float(string='Governance', aggregator='avg')
    total_score = fields.Float(
        compute='_compute_total_score', store=True, string='Total', aggregator='avg')
    computed_on = fields.Datetime(readonly=True)

    _department_period_uniq = models.Constraint(
        'unique(department_id, period)',
        'A score already exists for this department and period.',
    )

    # ------------------------------------------------------------------
    # Weights
    # ------------------------------------------------------------------
    @api.model
    def _get_weights(self):
        """Return the configured (env, social, gov) weights as fractions of 1.

        Falls back to the 40/30/30 defaults if a parameter is missing or was
        somehow set to a non-numeric value, so scoring never crashes on bad
        configuration.
        """
        get = self.env['ir.config_parameter'].sudo().get_param

        def _num(key, default):
            try:
                return float(get(key, default))
            except (TypeError, ValueError):
                return float(default)

        env_w = _num('ecosphere.weight_env', 40)
        soc_w = _num('ecosphere.weight_social', 30)
        gov_w = _num('ecosphere.weight_gov', 30)
        total = env_w + soc_w + gov_w or 100.0
        return env_w / total, soc_w / total, gov_w / total

    @api.depends('environmental_score', 'social_score', 'governance_score')
    def _compute_total_score(self):
        env_w, soc_w, gov_w = self._get_weights()
        for score in self:
            score.total_score = (
                score.environmental_score * env_w
                + score.social_score * soc_w
                + score.governance_score * gov_w
            )

    # ------------------------------------------------------------------
    # Scoring engine — small, readable methods per dimension (0..100)
    # ------------------------------------------------------------------
    @api.model
    def _period_bounds(self, period):
        """Return (start_date, end_date) for a YYYY-MM period string."""
        start = fields.Date.from_string(period + '-01')
        end = date_utils.end_of(start, 'month')
        return start, end

    @api.model
    def _score_environmental(self, department, emissions, avg_emissions):
        """100 if emissions are within the department's reduction goal target;
        scaled down as emissions exceed the target. Without a goal, scale
        against the average department emissions (lowest emitter = best)."""
        goal = self.env['esg.goal'].search([
            ('department_id', '=', department.id),
            ('target_type', '=', 'reduce_emissions'),
            ('state', '=', 'active'),
        ], limit=1)
        if goal and goal.target_value:
            if emissions <= goal.target_value:
                return 100.0
            return max(0.0, 100.0 * goal.target_value / emissions)
        # No goal: benchmark against the average across departments.
        if not avg_emissions:
            return 100.0
        return max(0.0, min(100.0, 100.0 * (2 - emissions / avg_emissions) / 1))

    @api.model
    def _score_social(self, department, start, end):
        """Approved CSR participation rate of the department's employees."""
        employees = department.employee_ids
        if not employees:
            return 0.0
        participants = self.env['esg.participation'].search([
            ('approval_status', '=', 'approved'),
            ('employee_id', 'in', employees.ids),
            ('activity_id.date', '>=', start),
            ('activity_id.date', '<=', end),
        ]).mapped('employee_id')
        return min(100.0, len(participants) / len(employees) * 100.0)

    @api.model
    def _score_governance(self, department):
        """Start at 100, subtract per open compliance issue by severity,
        then blend 50/50 with the department's policy acknowledgement rate."""
        issues = self.env['esg.compliance.issue'].search([
            ('department_id', '=', department.id),
            ('state', 'in', ('open', 'in_progress')),
        ])
        penalty = sum(SEVERITY_PENALTY.get(i.severity, 0) for i in issues)
        issue_score = max(0.0, 100.0 - penalty)

        employees = department.employee_ids
        ack_score = 100.0
        if employees:
            acks = self.env['esg.policy.acknowledgement'].search([
                ('employee_id', 'in', employees.ids),
            ])
            if acks:
                done = acks.filtered(lambda a: a.state == 'acknowledged')
                ack_score = len(done) / len(acks) * 100.0
        return issue_score * 0.5 + ack_score * 0.5

    @api.model
    def _recompute_scores(self, period=None):
        """Recompute per-department scores for the given (or current) period."""
        period = period or fields.Date.context_today(self).strftime('%Y-%m')
        start, end = self._period_bounds(period)
        departments = self.env['esg.department'].search([])
        if not departments:
            return False

        # Average confirmed emissions per department for the benchmark.
        Carbon = self.env['esg.carbon.transaction']
        emissions_by_dept = {}
        for dept in departments:
            emissions_by_dept[dept.id] = sum(Carbon.search([
                ('state', '=', 'confirmed'),
                ('department_id', '=', dept.id),
                ('date', '>=', start),
                ('date', '<=', end),
            ]).mapped('co2e_kg'))
        emitting = [v for v in emissions_by_dept.values() if v]
        avg_emissions = (sum(emitting) / len(emitting)) if emitting else 0.0

        now = fields.Datetime.now()
        for dept in departments:
            emissions = emissions_by_dept[dept.id]
            vals = {
                'environmental_score': self._score_environmental(dept, emissions, avg_emissions),
                'social_score': self._score_social(dept, start, end),
                'governance_score': self._score_governance(dept),
                'computed_on': now,
            }
            existing = self.search([
                ('department_id', '=', dept.id), ('period', '=', period)], limit=1)
            if existing:
                existing.write(vals)
            else:
                self.create(dict(vals, department_id=dept.id, period=period))
        return True

    @api.model
    def _cron_recompute_scores(self):
        return self._recompute_scores()

    def action_recompute_scores(self):
        """Server-action / button entry point (bound to a recordset).

        Runs as sudo: scoring aggregates org-wide data and reads employees, which
        a non-HR ESG manager cannot read directly (hr.employee.public routing).
        """
        self.sudo()._recompute_scores()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    @api.model
    def action_recompute_scores_ui(self):
        """RPC-friendly entry point for the OWL dashboard button.

        Uses @api.model so ``call_kw`` does not require record ids (an instance
        method would make the web client pass ids as the first positional arg).
        Runs as sudo for the same reason as ``action_recompute_scores``.
        """
        self.sudo()._recompute_scores()
        return True
