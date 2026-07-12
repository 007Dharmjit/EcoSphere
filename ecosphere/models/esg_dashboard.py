# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgDashboard(models.AbstractModel):
    _name = 'esg.dashboard'
    _description = 'ESG Dashboard Data Provider'

    @api.model
    def get_data(self):
        """Single entry point used by the OWL dashboard (in ecosphere_dashboard).

        Returns a JSON-serialisable dict — the dashboard module only READS this.
        """
        Score = self.env['esg.department.score']
        env_w, soc_w, gov_w = Score._get_weights()

        # Latest scoring period available.
        latest = Score.search([], order='period desc', limit=1)
        period = latest.period if latest else fields.Date.context_today(self).strftime('%Y-%m')
        scores = Score.search([('period', '=', period)], order='total_score desc')

        departments = []
        for idx, score in enumerate(scores):
            departments.append({
                'rank': idx + 1,
                'name': score.department_id.display_name,
                'environmental': round(score.environmental_score, 1),
                'social': round(score.social_score, 1),
                'governance': round(score.governance_score, 1),
                'total': round(score.total_score, 1),
            })

        n = len(scores) or 1
        avg_env = sum(scores.mapped('environmental_score')) / n
        avg_soc = sum(scores.mapped('social_score')) / n
        avg_gov = sum(scores.mapped('governance_score')) / n
        overall = avg_env * env_w + avg_soc * soc_w + avg_gov * gov_w

        # Employee XP leaderboard (top 10). sudo so the read is not rerouted to
        # hr.employee.public (no ESG fields) for a non-HR dashboard viewer.
        top_employees = []
        employees = self.env['hr.employee'].sudo().search(
            [('esg_xp', '>', 0)], order='esg_xp desc', limit=10)
        for idx, emp in enumerate(employees):
            top_employees.append({
                'rank': idx + 1,
                'name': emp.name,
                'xp': emp.esg_xp,
                'badges': emp.badge_count,
                'department': emp.esg_department_id.name or '',
            })

        # Count cards.
        today = fields.Date.context_today(self)
        month_start = today.replace(day=1)
        # sudo: governance issues are manager-only, but the aggregate count is
        # safe to surface on the dashboard.
        open_issues = self.env['esg.compliance.issue'].sudo().search_count(
            [('state', 'in', ('open', 'in_progress'))])
        active_challenges = self.env['esg.challenge'].search_count(
            [('state', '=', 'active')])
        csr_this_month = self.env['esg.csr.activity'].search_count(
            [('date', '>=', month_start)])
        co2e_month = sum(self.env['esg.carbon.transaction'].search([
            ('state', '=', 'confirmed'), ('date', '>=', month_start),
        ]).mapped('co2e_kg'))

        return {
            'period': period,
            'overall_score': round(overall, 1),
            'averages': {
                'environmental': round(avg_env, 1),
                'social': round(avg_soc, 1),
                'governance': round(avg_gov, 1),
            },
            'weights': {
                'environmental': round(env_w * 100),
                'social': round(soc_w * 100),
                'governance': round(gov_w * 100),
            },
            'departments': departments,
            'top_employees': top_employees,
            'counts': {
                'open_issues': open_issues,
                'active_challenges': active_challenges,
                'csr_this_month': csr_this_month,
                'co2e_month': round(co2e_month, 1),
            },
        }
