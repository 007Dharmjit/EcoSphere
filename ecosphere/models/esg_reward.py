# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EsgReward(models.Model):
    _name = 'esg.reward'
    _description = 'ESG Reward'
    _order = 'points_required, name'

    name = fields.Char(required=True)
    description = fields.Text()
    image = fields.Image(string='Image', max_width=512, max_height=512)
    points_required = fields.Integer(required=True, default=100)
    stock_qty = fields.Integer(string='Stock', default=1)
    available = fields.Boolean(
        compute='_compute_available', store=True, string='In Stock')
    redemption_ids = fields.One2many(
        'esg.reward.redemption', 'reward_id', string='Redemptions')
    active = fields.Boolean(default=True)

    @api.depends('stock_qty')
    def _compute_available(self):
        for reward in self:
            reward.available = reward.stock_qty > 0

    def action_redeem(self):
        """Redeem this reward for the current user's employee.

        Blocks unless stock is available AND the employee has enough points;
        atomically decrements stock, creates a redemption and deducts points.
        """
        self.ensure_one()
        employee = self.env.user.employee_id
        if not employee:
            raise UserError(_("Your user is not linked to an employee record."))
        if self.stock_qty <= 0:
            raise UserError(_("'%s' is out of stock.", self.name))
        if employee.esg_points_available < self.points_required:
            raise UserError(_(
                "Not enough points to redeem '%s'. You have %s, need %s.",
                self.name, employee.esg_points_available, self.points_required))
        self.sudo().stock_qty -= 1
        self.env['esg.reward.redemption'].sudo().create({
            'employee_id': employee.id,
            'reward_id': self.id,
            'points_spent': self.points_required,
        })
        employee._recompute_esg_xp()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': _("Reward redeemed"),
                'message': _("You redeemed '%s' for %s points.",
                             self.name, self.points_required),
                'sticky': False,
            },
        }


class EsgRewardRedemption(models.Model):
    _name = 'esg.reward.redemption'
    _description = 'Reward Redemption'
    _order = 'date desc, id desc'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True)
    reward_id = fields.Many2one(
        'esg.reward', string='Reward', required=True, ondelete='restrict')
    points_spent = fields.Integer(required=True)
    date = fields.Datetime(default=fields.Datetime.now)
    state = fields.Selection([
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], default='done')
    user_id = fields.Many2one(
        related='employee_id.user_id', store=True, string='Related User')

    def action_cancel(self):
        """Cancel a redemption: refund points and restock."""
        for redemption in self.filtered(lambda r: r.state == 'done'):
            redemption.reward_id.sudo().stock_qty += 1
            redemption.state = 'cancelled'
            redemption.employee_id._recompute_esg_xp()
