from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    subscription_id = fields.Many2one(
        'moto.subscription', string="Suscripción", copy=False, index=True,
    )
