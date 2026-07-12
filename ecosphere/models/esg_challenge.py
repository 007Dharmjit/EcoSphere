# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, AccessError

CHALLENGE_APPROVAL_FIELDS = {'approval_status', 'xp_awarded'}


class EsgChallenge(models.Model):
    _name = 'esg.challenge'
    _description = 'Sustainability Challenge'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'deadline, id desc'
    _rec_name = 'title'

    title = fields.Char(required=True, tracking=True)
    category_id = fields.Many2one(
        'esg.category', string='Category',
        domain="[('type', '=', 'challenge')]", tracking=True)
    description = fields.Html()
    xp = fields.Integer(string='XP Reward', default=50, tracking=True)
    difficulty = fields.Selection([
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ], default='medium', tracking=True)
    evidence_required = fields.Boolean(
        default=True,
        help="When enabled, a participation cannot be approved without a proof file.")
    deadline = fields.Date(tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('under_review', 'Under Review'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ], default='draft', tracking=True)
    participation_ids = fields.One2many(
        'esg.challenge.participation', 'challenge_id', string='Participations')
    participation_count = fields.Integer(
        compute='_compute_participation_count', string='# Participations')
    active = fields.Boolean(default=True)

    _xp_positive = models.Constraint(
        'CHECK(xp >= 0)',
        'Challenge XP cannot be negative.',
    )

    @api.depends('participation_ids')
    def _compute_participation_count(self):
        for challenge in self:
            challenge.participation_count = len(challenge.participation_ids)

    def action_activate(self):
        self.write({'state': 'active'})

    def action_submit_review(self):
        self.write({'state': 'under_review'})

    def action_complete(self):
        self.write({'state': 'completed'})

    def action_archive_challenge(self):
        """Archive is reachable from any state (state field, not active flag)."""
        self.write({'state': 'archived'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})


class EsgChallengeParticipation(models.Model):
    _name = 'esg.challenge.participation'
    _description = 'Challenge Participation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    challenge_id = fields.Many2one(
        'esg.challenge', string='Challenge', required=True,
        ondelete='cascade', tracking=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, tracking=True)
    progress = fields.Integer(default=0, help="Completion progress from 0 to 100.")
    proof = fields.Binary(string='Proof', attachment=True)
    proof_filename = fields.Char(string='Proof Filename')
    approval_status = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='pending', tracking=True, string='Approval')
    xp_awarded = fields.Integer(readonly=True, tracking=True)
    user_id = fields.Many2one(
        related='employee_id.user_id', store=True, string='Related User')

    _employee_challenge_uniq = models.Constraint(
        'unique(employee_id, challenge_id)',
        'This employee already joined this challenge.',
    )

    _progress_range = models.Constraint(
        'CHECK(progress >= 0 AND progress <= 100)',
        'Progress must be between 0 and 100.',
    )

    def _ensure_manager(self):
        """Only ESG Managers (or higher / system) may approve or reject."""
        if not self.env.su and not self.env.user.has_group(
                'ecosphere.group_ecosphere_manager'):
            raise AccessError(_(
                "Only ESG Managers can approve, reject or reset challenge "
                "participations."))

    def write(self, vals):
        # Employees may edit their own record (progress, proof) but must not
        # change the approval decision or the XP awarded.
        if (CHALLENGE_APPROVAL_FIELDS & set(vals) and not self.env.su
                and not self.env.user.has_group('ecosphere.group_ecosphere_manager')):
            raise AccessError(_(
                "Only ESG Managers can change the approval status or XP of a "
                "challenge participation."))
        return super().write(vals)

    def action_approve(self):
        self._ensure_manager()
        for participation in self:
            challenge = participation.challenge_id
            if challenge.evidence_required and not participation.proof:
                raise ValidationError(_(
                    "Evidence is required for challenge '%s': attach a proof "
                    "file before approving.", challenge.title))
            participation.write({
                'approval_status': 'approved',
                'progress': 100,
                'xp_awarded': challenge.xp,
            })
            participation.employee_id._recompute_esg_xp()
            participation.message_post(body=_(
                "Challenge participation approved — %s XP awarded.", challenge.xp))
            participation._notify_employee(_(
                "Your submission for '%s' was approved (%s XP).",
                challenge.title, challenge.xp))

    def action_reject(self):
        self._ensure_manager()
        for participation in self:
            participation.write({'approval_status': 'rejected', 'xp_awarded': 0})
            participation.employee_id._recompute_esg_xp()
            participation._notify_employee(_(
                "Your submission for '%s' was rejected.",
                participation.challenge_id.title))

    def action_reset_pending(self):
        self._ensure_manager()
        self.write({'approval_status': 'pending', 'xp_awarded': 0})
        for participation in self:
            participation.employee_id._recompute_esg_xp()

    def _notify_employee(self, message):
        self.ensure_one()
        if not self.env['ir.config_parameter'].sudo().get_param(
                'ecosphere.notify_participation', 'True') == 'True':
            return
        user = self.employee_id.user_id
        if user:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id, note=message)
