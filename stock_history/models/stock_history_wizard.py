from datetime import datetime, time

import pytz

from odoo import fields, models
from odoo.tools.float_utils import float_compare, float_round


class StockHistoryWizard(models.TransientModel):
    _name = "stock.history.wizard"
    _description = "Stock History"

    as_of_date = fields.Date(required=True, default=fields.Date.context_today)
    location_id = fields.Many2one(
        "stock.location",
        string="Location",
        required=True,
        domain=[("usage", "=", "internal")],
    )
    line_ids = fields.One2many("stock.history.line", "wizard_id", string="Lines")

    def _dt_to(self):
        self.ensure_one()
        tzname = self.env.context.get("tz") or self.env.user.tz or "UTC"
        tz = pytz.timezone(tzname)
        local_end = tz.localize(datetime.combine(self.as_of_date, time(23, 59, 59)))
        utc_naive = local_end.astimezone(pytz.UTC).replace(tzinfo=None)
        return fields.Datetime.to_string(utc_naive)

    def _signed_qty_product_uom(self, ml, location):
        qty = ml.product_uom_id._compute_quantity(
            ml.quantity,
            ml.product_id.uom_id,
            rounding_method="HALF-UP",
        )
        if ml.location_dest_id == location:
            return qty
        if ml.location_id == location:
            return -qty
        return 0.0

    def _qty_at_datetime(self, product, location, dt_to):
        domain = [
            ("move_id.state", "=", "done"),
            ("date", "<=", dt_to),
            ("product_id", "=", product.id),
            "|",
            ("location_id", "=", location.id),
            ("location_dest_id", "=", location.id),
        ]
        total = 0.0
        rounding = product.uom_id.rounding
        for ml in self.env["stock.move.line"].search(domain):
            total += self._signed_qty_product_uom(ml, location)
        return float_round(total, precision_rounding=rounding)

    def _candidate_products(self, location, dt_to):
        ml_domain = [
            ("move_id.state", "=", "done"),
            ("date", "<=", dt_to),
            "|",
            ("location_id", "=", location.id),
            ("location_dest_id", "=", location.id),
        ]
        from_moves = self.env["stock.move.line"].search(ml_domain).mapped("product_id")
        from_quants = self.env["stock.quant"].search(
            [("location_id", "=", location.id)]
        ).mapped("product_id")
        return (from_moves | from_quants).filtered(lambda p: p.is_storable)

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        dt_to = self._dt_to()
        location = self.location_id
        products = self._candidate_products(location, dt_to)
        Line = self.env["stock.history.line"]
        seq = 10
        for product in products:
            qty = self._qty_at_datetime(product, location, dt_to)
            if float_compare(qty, 0.0, precision_rounding=product.uom_id.rounding) == 0:
                continue
            Line.create(
                {
                    "wizard_id": self.id,
                    "sequence": seq,
                    "product_id": product.id,
                    "quantity": qty,
                }
            )
            seq += 10
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Stock History"),
            "res_model": "stock.history.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class StockHistoryLine(models.TransientModel):
    _name = "stock.history.line"
    _description = "Stock History Line"
    _order = "sequence, id"

    wizard_id = fields.Many2one("stock.history.wizard", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    quantity = fields.Float(digits="Product Unit of Measure")
