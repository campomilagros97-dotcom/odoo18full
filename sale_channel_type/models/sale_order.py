from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    sale_type = fields.Selection(
        [
            ("store", "Store"),
            ("workshop", "Workshop"),
        ],
        string="Channel",
        default="store",
        required=True,
    )
