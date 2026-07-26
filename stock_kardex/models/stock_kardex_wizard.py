from datetime import timedelta

from odoo import fields, models
from odoo.tools.float_utils import float_compare, float_round


class StockKardexWizard(models.TransientModel):
    _name = "stock.kardex.wizard"
    _description = "Stock Kardex"

    date_from = fields.Datetime(required=True, default=lambda self: fields.Datetime.now())
    date_to = fields.Datetime(required=True, default=lambda self: fields.Datetime.now())
    location_id = fields.Many2one(
        "stock.location",
        string="Location",
        required=True,
        domain=[("usage", "=", "internal")],
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        domain=[("is_storable", "=", True)],
    )
    line_ids = fields.One2many("stock.kardex.line", "wizard_id", string="Lines")

    def _signed_qty_product_uom(self, ml, location):
        """Positive = into location, negative = out of location."""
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

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        location = self.location_id
        opening_dt = self.date_from - timedelta(seconds=1)

        ml_domain = [
            ("move_id.state", "=", "done"),
            ("date", ">=", self.date_from),
            ("date", "<=", self.date_to),
            "|",
            ("location_id", "=", location.id),
            ("location_dest_id", "=", location.id),
        ]
        if self.product_id:
            ml_domain.append(("product_id", "=", self.product_id.id))

        move_lines = self.env["stock.move.line"].search(ml_domain, order="date asc, id asc")
        products = self.product_id or move_lines.mapped("product_id")
        openings = {
            p.id: self._qty_at_datetime(p, location, opening_dt) for p in products
        }
        events = []
        for ml in move_lines:
            signed = self._signed_qty_product_uom(ml, location)
            if float_compare(signed, 0.0, precision_rounding=ml.product_id.uom_id.rounding) == 0:
                continue
            qty_in = signed if signed > 0 else 0.0
            qty_out = -signed if signed < 0 else 0.0
            unit_cost = ml.product_id.standard_price
            cost = abs(signed) * unit_cost
            events.append(
                {
                    "ml": ml,
                    "product": ml.product_id,
                    "qty_in": qty_in,
                    "qty_out": qty_out,
                    "unit_cost": unit_cost,
                    "cost": cost,
                }
            )

        Line = self.env["stock.kardex.line"]
        balances = dict(openings)
        seq = 10
        for ev in events:
            p = ev["product"]
            rounding = p.uom_id.rounding
            balances[p.id] = balances.get(p.id, 0.0) + ev["qty_in"] - ev["qty_out"]
            Line.create(
                {
                    "wizard_id": self.id,
                    "sequence": seq,
                    "datetime": ev["ml"].date,
                    "product_id": p.id,
                    "reference": ev["ml"].move_id.reference or ev["ml"].move_id.name,
                    "qty_in": ev["qty_in"],
                    "qty_out": ev["qty_out"],
                    "balance": balances[p.id],
                    "unit_cost": ev["unit_cost"],
                    "cost": ev["cost"],
                }
            )
            seq += 10

        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Stock Kardex"),
            "res_model": "stock.kardex.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class StockKardexLine(models.TransientModel):
    _name = "stock.kardex.line"
    _description = "Stock Kardex Line"
    _order = "sequence, id"

    wizard_id = fields.Many2one("stock.kardex.wizard", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    datetime = fields.Datetime()
    product_id = fields.Many2one("product.product", string="Product", required=True)
    reference = fields.Char()
    qty_in = fields.Float(digits="Product Unit of Measure")
    qty_out = fields.Float(digits="Product Unit of Measure")
    balance = fields.Float(digits="Product Unit of Measure")
    unit_cost = fields.Float()
    cost = fields.Float()
