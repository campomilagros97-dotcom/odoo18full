from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    sale_type = fields.Selection(
        related="sale_line_id.order_id.sale_type",
        string="Channel",
        store=True,
        readonly=True,
    )
