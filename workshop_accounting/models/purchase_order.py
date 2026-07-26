from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    workshop_service_order_id = fields.Many2one(
        "workshop.service.order",
        string="Orden de servicio de taller",
        index=True,
        copy=False,
    )
