from datetime import timedelta

from odoo import fields, models


class SaleChannelProfitabilityWizard(models.TransientModel):
    _name = "sale.channel.profitability.wizard"
    _description = "Sale Channel Profitability Wizard"

    date_from = fields.Date(required=True, default=fields.Date.context_today)
    date_to = fields.Date(required=True, default=fields.Date.context_today)
    line_ids = fields.One2many(
        "sale.channel.profitability.line", "wizard_id", string="Lines"
    )

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        end_date = self.date_to + timedelta(days=1)
        domain = [
            ("state", "in", ["sale", "done"]),
            ("order_id.date_order", ">=", self.date_from),
            ("order_id.date_order", "<", end_date),
        ]
        sale_lines = self.env["sale.order.line"].search(domain)
        channels = {
            "store": {"orders": set(), "revenue": 0.0, "cost": 0.0},
            "workshop": {"orders": set(), "revenue": 0.0, "cost": 0.0},
        }
        for line in sale_lines:
            channel = line.order_id.sale_type or "store"
            if channel not in channels:
                continue
            qty = line.qty_delivered if line.qty_delivered else line.product_uom_qty
            cost = line.product_id.standard_price * qty
            channels[channel]["orders"].add(line.order_id.id)
            channels[channel]["revenue"] += line.price_subtotal
            channels[channel]["cost"] += cost

        Line = self.env["sale.channel.profitability.line"]
        for sequence, key in enumerate(("store", "workshop"), start=1):
            revenue = channels[key]["revenue"]
            estimated_cost = channels[key]["cost"]
            margin = revenue - estimated_cost
            Line.create(
                {
                    "wizard_id": self.id,
                    "sequence": sequence * 10,
                    "sale_type": key,
                    "orders_count": len(channels[key]["orders"]),
                    "revenue": revenue,
                    "estimated_cost": estimated_cost,
                    "margin": margin,
                    "margin_pct": (margin / revenue * 100.0) if revenue else 0.0,
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Channel Profitability"),
            "res_model": "sale.channel.profitability.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class SaleChannelProfitabilityLine(models.TransientModel):
    _name = "sale.channel.profitability.line"
    _description = "Sale Channel Profitability Line"
    _order = "sequence"

    wizard_id = fields.Many2one(
        "sale.channel.profitability.wizard", required=True, ondelete="cascade"
    )
    sequence = fields.Integer(default=10)
    sale_type = fields.Selection(
        [("store", "Store"), ("workshop", "Workshop")], required=True
    )
    orders_count = fields.Integer()
    revenue = fields.Float()
    estimated_cost = fields.Float()
    margin = fields.Float()
    margin_pct = fields.Float(digits=(16, 2))
