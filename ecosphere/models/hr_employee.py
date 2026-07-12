# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    esg_department_id = fields.Many2one(
        'esg.department', string='ESG Department')
    esg_xp = fields.Integer(
        string='ESG XP', compute='_compute_esg_xp', store=True,
        help="Total experience points: approved challenge XP + approved CSR points.")
    esg_points_spent = fields.Integer(
        string='Points Spent', compute='_compute_esg_xp', store=True)
    esg_points_available = fields.Integer(
        string='Points Available', compute='_compute_esg_xp', store=True)
    esg_completed_challenges = fields.Integer(
        string='Completed Challenges', compute='_compute_esg_xp', store=True)
    badge_ids = fields.Many2many(
        'esg.badge', 'esg_employee_badge_rel', 'employee_id', 'badge_id',
        string='ESG Badges')
    badge_count = fields.Integer(compute='_compute_badge_count', string='# Badges')
    esg_rank = fields.Integer(
        string='ESG Rank', compute='_compute_esg_rank',
        help="Leaderboard position by XP (1 = highest).")

    @api.depends('badge_ids')
    def _compute_badge_count(self):
        for employee in self:
            employee.badge_count = len(employee.badge_ids)

    def _compute_esg_xp(self):
        Challenge = self.env['esg.challenge.participation']
        Participation = self.env['esg.participation']
        Redemption = self.env['esg.reward.redemption']
        for employee in self:
            challenge_xp = sum(Challenge.search([
                ('employee_id', '=', employee.id),
                ('approval_status', '=', 'approved'),
            ]).mapped('xp_awarded'))
            csr_points = sum(Participation.search([
                ('employee_id', '=', employee.id),
                ('approval_status', '=', 'approved'),
            ]).mapped('points_earned'))
            spent = sum(Redemption.search([
                ('employee_id', '=', employee.id),
                ('state', '=', 'done'),
            ]).mapped('points_spent'))
            completed = Challenge.search_count([
                ('employee_id', '=', employee.id),
                ('approval_status', '=', 'approved'),
            ])
            employee.esg_xp = challenge_xp + csr_points
            employee.esg_points_spent = spent
            employee.esg_points_available = employee.esg_xp - spent
            employee.esg_completed_challenges = completed

    def _compute_esg_rank(self):
        # sudo so the ranking search never gets rerouted to hr.employee.public
        # (which lacks the ESG fields) when read by a non-HR user.
        ranked = self.sudo().search([], order='esg_xp desc, id')
        rank_map = {emp.id: idx + 1 for idx, emp in enumerate(ranked)}
        for employee in self:
            employee.esg_rank = rank_map.get(employee.id, 0)

    def _recompute_esg_xp(self):
        """Recompute XP-derived fields, then re-run badge auto-award.

        Runs as sudo so ESG managers (who may not have HR write access) can
        approve participations and trigger badge awards without access errors.
        """
        records = self.sudo()
        records._compute_esg_xp()
        records._auto_award_badges()

    def _auto_award_badges(self):
        """Award every badge whose unlock rule is satisfied and not yet owned.

        Controlled by the ``ecosphere.badge_auto_award`` settings toggle.
        """
        if not self.env['ir.config_parameter'].sudo().get_param(
                'ecosphere.badge_auto_award', 'True') == 'True':
            return
        badges = self.env['esg.badge'].search([])
        notify = self.env['ir.config_parameter'].sudo().get_param(
            'ecosphere.notify_badge', 'True') == 'True'
        for employee in self:
            for badge in badges:
                if badge in employee.badge_ids:
                    continue
                if badge._is_satisfied_by(employee):
                    employee.badge_ids = [(4, badge.id)]
                    employee.message_post(body=_("Badge unlocked: %s", badge.name))
                    if notify and employee.user_id:
                        employee.activity_schedule(
                            'mail.mail_activity_data_todo',
                            user_id=employee.user_id.id,
                            note=_("Congratulations! You unlocked the '%s' badge.",
                                   badge.name))

    @api.model
    def _cron_recompute_gamification(self):
        """Nightly safety net: recompute XP + badges for all employees."""
        self.search([])._recompute_esg_xp()
        return True


class HrEmployeePublic(models.Model):
    """Mirror the ESG gamification fields onto the public employee model.

    Odoo routes ``hr.employee`` reads/searches/views to ``hr.employee.public``
    for users without HR-officer rights (which ESG managers/admins are not).
    Exposing these as related fields (computed with sudo) lets the leaderboard
    and any employee-facing view work for every ESG user.
    """
    _inherit = 'hr.employee.public'

    esg_department_id = fields.Many2one(
        'esg.department', related='employee_id.esg_department_id', string='ESG Department')
    esg_xp = fields.Integer(related='employee_id.esg_xp', string='ESG XP')
    esg_points_available = fields.Integer(
        related='employee_id.esg_points_available', string='Points Available')
    esg_completed_challenges = fields.Integer(
        related='employee_id.esg_completed_challenges', string='Completed Challenges')
    badge_count = fields.Integer(related='employee_id.badge_count', string='# Badges')
    esg_rank = fields.Integer(related='employee_id.esg_rank', string='ESG Rank')
