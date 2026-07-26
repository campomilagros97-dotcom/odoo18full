from datetime import datetime, time, timedelta

import pytz

from odoo import fields, models
from odoo.tools.float_utils import float_compare, float_is_zero, float_round


class InventoryTurnoverWizard(models.TransientModel):
    _name = "inventory.turnover.wizard"
    _description = "Inventory Turnover"

    date_from = fields.Date(required=True, default=fields.Date.context_today)
    date_to = fields.Date(required=True, default=fields.Date.context_today)
    location_id = fields.Many2one(
        "stock.location",
        string="Location",
        required=True,
        domain=[("usage", "=", "internal")],
    )
    top_n = fields.Integer(
        string="Top sellers",
        default=10,
        help="Number of products marked as top sellers by sales quantity.",
    )
    low_turnover_threshold = fields.Float(
        string="Low turnover threshold",
        default=1.0,
        digits=(16, 4),
        help="Products with turnover below this threshold are flagged as low rotation.",
    )
    line_ids = fields.One2many("inventory.turnover.line", "wizard_id", string="Lines")

    def _tz(self):
        return pytz.timezone(self.env.context.get("tz") or self.env.user.tz or "UTC")

    def _day_end_string(self, day):
        tz = self._tz()
        local_end = tz.localize(datetime.combine(day, time(23, 59, 59)))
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

    def _sales_qty(self, product, location, dt_from, dt_to):
        domain = [
            ("move_id.state", "=", "done"),
            ("date", ">=", dt_from),
            ("date", "<=", dt_to),
            ("product_id", "=", product.id),
            ("location_id", "=", location.id),
            ("location_dest_id.usage", "=", "customer"),
        ]
        total = 0.0
        rounding = product.uom_id.rounding
        for ml in self.env["stock.move.line"].search(domain):
            qty = ml.product_uom_id._compute_quantity(
                ml.quantity,
                product.uom_id,
                rounding_method="HALF-UP",
            )
            total += qty
        return float_round(total, precision_rounding=rounding)

    def _candidate_products(self, location, dt_from, dt_to):
        move_domain = [
            ("move_id.state", "=", "done"),
            ("date", ">=", dt_from),
            ("date", "<=", dt_to),
            "|",
            ("location_id", "=", location.id),
            ("location_dest_id", "=", location.id),
        ]
        from_moves = self.env["stock.move.line"].search(move_domain).mapped("product_id")
        from_quants = self.env["stock.quant"].search(
            [("location_id", "=", location.id)]
        ).mapped("product_id")
        return (from_moves | from_quants).filtered(lambda p: p.is_storable)

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        if self.date_to < self.date_from:
            return {
                "type": "ir.actions.act_window",
                "name": self.env._("Inventory Turnover"),
                "res_model": "inventory.turnover.wizard",
                "view_mode": "form",
                "res_id": self.id,
                "target": "current",
            }

        location = self.location_id
        day_before_from = self.date_from - timedelta(days=1)
        opening_dt = self._day_end_string(day_before_from)
        closing_dt = self._day_end_string(self.date_to)
        # first instant of period: start of date_from in user timezone
        tz = self._tz()
        period_start_local = tz.localize(datetime.combine(self.date_from, time.min))
        period_start_utc = period_start_local.astimezone(pytz.UTC).replace(tzinfo=None)
        period_from = fields.Datetime.to_string(period_start_utc)

        products = self._candidate_products(location, period_from, closing_dt)

        Line = self.env["inventory.turnover.line"]
        seq = 10
        ranking = []
        for product in products:
            sales_qty = self._sales_qty(product, location, period_from, closing_dt)
            opening_qty = self._qty_at_datetime(product, location, opening_dt)
            closing_qty = self._qty_at_datetime(product, location, closing_dt)
            avg_stock_qty = (opening_qty + closing_qty) / 2.0
            if float_is_zero(avg_stock_qty, precision_rounding=product.uom_id.rounding):
                turnover = 0.0
            else:
                turnover = sales_qty / avg_stock_qty
            period_days = max((self.date_to - self.date_from).days + 1, 1)
            avg_days_in_inventory = 0.0
            if turnover > 0:
                avg_days_in_inventory = period_days / turnover
            if (
                float_compare(sales_qty, 0.0, precision_rounding=product.uom_id.rounding)
                == 0
                and float_compare(
                    avg_stock_qty, 0.0, precision_rounding=product.uom_id.rounding
                )
                == 0
            ):
                continue
            line = Line.create(
                {
                    "wizard_id": self.id,
                    "sequence": seq,
                    "product_id": product.id,
                    "sales_qty": sales_qty,
                    "opening_qty": opening_qty,
                    "closing_qty": closing_qty,
                    "avg_stock_qty": avg_stock_qty,
                    "turnover": turnover,
                    "avg_days_in_inventory": avg_days_in_inventory,
                    "is_low_rotation": turnover < self.low_turnover_threshold,
                }
            )
            ranking.append((line, sales_qty))
            seq += 10

        ranking.sort(key=lambda row: row[1], reverse=True)
        for index, (line, sales_qty) in enumerate(ranking, start=1):
            line.is_top_seller = index <= self.top_n and sales_qty > 0

        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Inventory Turnover"),
            "res_model": "inventory.turnover.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class InventoryTurnoverLine(models.TransientModel):
    _name = "inventory.turnover.line"
    _description = "Inventory Turnover Line"
    _order = "sequence, id"

    wizard_id = fields.Many2one(
        "inventory.turnover.wizard", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(default=10)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    sales_qty = fields.Float(digits="Product Unit of Measure")
    opening_qty = fields.Float(digits="Product Unit of Measure")
    closing_qty = fields.Float(digits="Product Unit of Measure")
    avg_stock_qty = fields.Float(digits="Product Unit of Measure")
    turnover = fields.Float(digits=(16, 4))
    avg_days_in_inventory = fields.Float(digits=(16, 2))
    is_low_rotation = fields.Boolean()
    is_top_seller = fields.Boolean()
