# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Business-rule toggles
    esg_auto_emission_calc = fields.Boolean(
        string="Auto Emission Calculation",
        config_parameter='ecosphere.auto_emission_calc', default=True,
        help="Auto-create carbon transactions from purchases, expenses and fleet logs.")
    esg_evidence_required = fields.Boolean(
        string="Require Evidence for Approval",
        config_parameter='ecosphere.evidence_required', default=False,
        help="Block approval of a participation that has no proof attached.")
    esg_badge_auto_award = fields.Boolean(
        string="Auto-Award Badges",
        config_parameter='ecosphere.badge_auto_award', default=True)

    # Scoring weights (must sum to 100)
    esg_weight_env = fields.Integer(
        string="Environmental Weight (%)",
        config_parameter='ecosphere.weight_env', default=40)
    esg_weight_social = fields.Integer(
        string="Social Weight (%)",
        config_parameter='ecosphere.weight_social', default=30)
    esg_weight_gov = fields.Integer(
        string="Governance Weight (%)",
        config_parameter='ecosphere.weight_gov', default=30)

    # Notification toggles
    esg_notify_compliance = fields.Boolean(
        string="Notify on Compliance Issues",
        config_parameter='ecosphere.notify_compliance', default=True)
    esg_notify_participation = fields.Boolean(
        string="Notify on Approval Decisions",
        config_parameter='ecosphere.notify_participation', default=True)
    esg_notify_badge = fields.Boolean(
        string="Notify on Badge Unlocks",
        config_parameter='ecosphere.notify_badge', default=True)
    esg_notify_policy = fields.Boolean(
        string="Policy Acknowledgement Reminders",
        config_parameter='ecosphere.notify_policy', default=True)

    @api.constrains('esg_weight_env', 'esg_weight_social', 'esg_weight_gov')
    def _check_weights(self):
        for settings in self:
            total = (settings.esg_weight_env + settings.esg_weight_social
                     + settings.esg_weight_gov)
            if total != 100:
                raise ValidationError(_(
                    "The ESG weights must sum to 100 (currently %s).", total))

    def set_values(self):
        super().set_values()
        # Weights feed the stored total_score; refresh the current period so a
        # weight change is reflected immediately rather than at the next cron.
        self.env['esg.department.score'].sudo()._recompute_scores()
