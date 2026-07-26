from odoo import models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare


class StockMove(models.Model):
    _inherit = "stock.move"

    def _action_done(self, cancel_backorder=False):
        self._stock_no_negative_check()
        return super()._action_done(cancel_backorder=cancel_backorder)

    def _stock_no_negative_qty_in_product_uom(self):
        self.ensure_one()
        if self.move_line_ids:
            qty = 0.0
            for ml in self.move_line_ids:
                qty += ml.product_uom_id._compute_quantity(
                    ml.quantity,
                    self.product_id.uom_id,
                    rounding_method="HALF-UP",
                )
            return qty
        return self.product_uom._compute_quantity(
            self.quantity,
            self.product_id.uom_id,
            rounding_method="HALF-UP",
        )

    def _stock_no_negative_check(self):
        for move in self:
            if not move.product_id.is_storable:
                continue
            if move.location_id.usage != "internal":
                continue
            rounding = move.product_id.uom_id.rounding
            qty = move._stock_no_negative_qty_in_product_uom()
            if float_compare(qty, 0.0, precision_rounding=rounding) <= 0:
                continue
            available = self.env["stock.quant"]._get_available_quantity(
                move.product_id,
                move.location_id,
                lot_id=False,
                package_id=False,
                owner_id=False,
                strict=False,
            )
            if float_compare(available, qty, precision_rounding=rounding) < 0:
                raise UserError(
                    self.env._(
                        "Insufficient stock for %(product)s at %(location)s: "
                        "need %(need)s, available %(avail)s."
                    )
                    % {
                        "product": move.product_id.display_name,
                        "location": move.location_id.display_name,
                        "need": qty,
                        "avail": available,
                    }
                )
