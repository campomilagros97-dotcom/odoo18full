from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    workshop_service_order_id = fields.Many2one(
        "workshop.service.order",
        string="Orden de servicio de taller",
        index=True,
        copy=False,
    )
