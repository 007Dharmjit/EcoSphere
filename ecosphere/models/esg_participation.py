# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, AccessError

APPROVAL_FIELDS = {'approval_status', 'points_earned'}


class EsgParticipation(models.Model):
    _name = 'esg.participation'
    _description = 'CSR Activity Participation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, tracking=True)
    activity_id = fields.Many2one(
        'esg.csr.activity', string='CSR Activity', required=True,
        ondelete='cascade', tracking=True)
    department_id = fields.Many2one(
        related='activity_id.department_id', store=True, string='Department')
    proof = fields.Binary(string='Proof', attachment=True)
    proof_filename = fields.Char(string='Proof Filename')
    approval_status = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='pending', tracking=True, string='Approval')
    points_earned = fields.Integer(readonly=True, tracking=True)
    completion_date = fields.Date()
    user_id = fields.Many2one(
        related='employee_id.user_id', store=True, string='Related User')

    _employee_activity_uniq = models.Constraint(
        'unique(employee_id, activity_id)',
        'This employee is already registered for this CSR activity.',
    )

    def _evidence_required(self):
        return self.env['ir.config_parameter'].sudo().get_param(
            'ecosphere.evidence_required', 'False') == 'True'

    def _ensure_manager(self):
        """Only ESG Managers (or higher / system) may approve or reject."""
        if not self.env.su and not self.env.user.has_group(
                'ecosphere.group_ecosphere_manager'):
            raise AccessError(_(
                "Only ESG Managers can approve, reject or reset participations."))

    def write(self, vals):
        # Employees may edit their own record (e.g. attach proof) but must not
        # change the approval decision or the points awarded.
        if (APPROVAL_FIELDS & set(vals) and not self.env.su
                and not self.env.user.has_group('ecosphere.group_ecosphere_manager')):
            raise AccessError(_(
                "Only ESG Managers can change the approval status or points "
                "of a participation."))
        return super().write(vals)

    def action_approve(self):
        self._ensure_manager()
        evidence_required = self._evidence_required()
        for participation in self:
            if evidence_required and not participation.proof:
                raise ValidationError(_(
                    "Evidence is required: attach a proof file before approving "
                    "the participation of %s.", participation.employee_id.name))
            participation.write({
                'approval_status': 'approved',
                'points_earned': participation.activity_id.points,
                'completion_date': participation.completion_date or fields.Date.context_today(participation),
            })
            participation.employee_id._recompute_esg_xp()
            participation.message_post(body=_(
                "Participation approved — %s points earned.",
                participation.activity_id.points))
            participation._notify_employee(_(
                "Your participation in '%s' was approved (%s points).",
                participation.activity_id.name, participation.activity_id.points))

    def action_reject(self):
        self._ensure_manager()
        for participation in self:
            participation.write({'approval_status': 'rejected', 'points_earned': 0})
            participation.employee_id._recompute_esg_xp()
            participation._notify_employee(_(
                "Your participation in '%s' was rejected.",
                participation.activity_id.name))

    def action_reset_pending(self):
        self._ensure_manager()
        self.write({'approval_status': 'pending', 'points_earned': 0})
        for participation in self:
            participation.employee_id._recompute_esg_xp()

    def _notify_employee(self, message):
        """Post a notification to the participating employee's related user."""
        self.ensure_one()
        if not self.env['ir.config_parameter'].sudo().get_param(
                'ecosphere.notify_participation', 'True') == 'True':
            return
        user = self.employee_id.user_id
        if user:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id, note=message)
