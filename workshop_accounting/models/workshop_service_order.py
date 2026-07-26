from odoo import fields, models
from odoo.exceptions import UserError


class WorkshopServiceOrder(models.Model):
    _inherit = "workshop.service.order"

    sale_order_id = fields.Many2one(
        "sale.order",
        string="Orden de venta",
        copy=False,
        tracking=True,
    )
    purchase_order_ids = fields.One2many(
        "purchase.order",
        "workshop_service_order_id",
        string="Órdenes de compra",
    )
    sale_order_count = fields.Integer(compute="_compute_accounting_counts")
    customer_invoice_count = fields.Integer(compute="_compute_accounting_counts")
    customer_payment_count = fields.Integer(compute="_compute_accounting_counts")
    purchase_order_count = fields.Integer(compute="_compute_accounting_counts")
    vendor_bill_count = fields.Integer(compute="_compute_accounting_counts")
    vendor_payment_count = fields.Integer(compute="_compute_accounting_counts")

    def _get_customer_invoices(self):
        self.ensure_one()
        if not self.sale_order_id:
            return self.env["account.move"]
        return self.sale_order_id.invoice_ids.filtered(
            lambda move: move.move_type in ("out_invoice", "out_refund")
        )

    def _get_vendor_bills(self):
        self.ensure_one()
        return self.purchase_order_ids.mapped("invoice_ids").filtered(
            lambda move: move.move_type in ("in_invoice", "in_refund")
        )

    def _get_reconciled_payments(self, moves):
        payments = self.env["account.payment"]
        for move in moves:
            if hasattr(move, "_get_reconciled_payments"):
                payments |= move._get_reconciled_payments()
        return payments

    def _compute_accounting_counts(self):
        for order in self:
            customer_invoices = order._get_customer_invoices()
            vendor_bills = order._get_vendor_bills()
            order.sale_order_count = 1 if order.sale_order_id else 0
            order.customer_invoice_count = len(customer_invoices)
            order.customer_payment_count = len(order._get_reconciled_payments(customer_invoices))
            order.purchase_order_count = len(order.purchase_order_ids)
            order.vendor_bill_count = len(vendor_bills)
            order.vendor_payment_count = len(order._get_reconciled_payments(vendor_bills))

    def action_open_create_sale_wizard(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(self.env._("La orden de servicio debe tener un cliente antes de facturar."))
        return {
            "name": self.env._("Crear orden de venta"),
            "type": "ir.actions.act_window",
            "res_model": "workshop.create.sale.order.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_order_id": self.id},
        }

    def action_view_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            return self.action_open_create_sale_wizard()
        return {
            "name": self.env._("Orden de venta"),
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sale_order_id.id,
            "target": "current",
        }

    def action_view_customer_invoices(self):
        self.ensure_one()
        invoices = self._get_customer_invoices()
        action = {
            "name": self.env._("Facturas de cliente"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", invoices.ids)],
            "context": {"default_move_type": "out_invoice"},
            "target": "current",
        }
        if len(invoices) == 1:
            action.update({"view_mode": "form", "res_id": invoices.id})
        return action

    def action_view_customer_payments(self):
        self.ensure_one()
        payments = self._get_reconciled_payments(self._get_customer_invoices())
        action = {
            "name": self.env._("Pagos de cliente"),
            "type": "ir.actions.act_window",
            "res_model": "account.payment",
            "view_mode": "list,form",
            "domain": [("id", "in", payments.ids)],
            "target": "current",
        }
        if len(payments) == 1:
            action.update({"view_mode": "form", "res_id": payments.id})
        return action

    def action_open_new_purchase_order(self):
        self.ensure_one()
        return {
            "name": self.env._("Nueva orden de compra"),
            "type": "ir.actions.act_window",
            "res_model": "purchase.order",
            "view_mode": "form",
            "target": "current",
            "context": {
                "default_workshop_service_order_id": self.id,
                "default_origin": self.name,
                "default_company_id": self.company_id.id,
            },
        }

    def action_view_purchase_orders(self):
        self.ensure_one()
        purchase_orders = self.purchase_order_ids
        action = {
            "name": self.env._("Órdenes de compra"),
            "type": "ir.actions.act_window",
            "res_model": "purchase.order",
            "view_mode": "list,form",
            "domain": [("id", "in", purchase_orders.ids)],
            "target": "current",
        }
        if len(purchase_orders) == 1:
            action.update({"view_mode": "form", "res_id": purchase_orders.id})
        return action

    def action_view_vendor_bills(self):
        self.ensure_one()
        vendor_bills = self._get_vendor_bills()
        action = {
            "name": self.env._("Facturas de proveedor"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", vendor_bills.ids)],
            "context": {"default_move_type": "in_invoice"},
            "target": "current",
        }
        if len(vendor_bills) == 1:
            action.update({"view_mode": "form", "res_id": vendor_bills.id})
        return action

    def action_view_vendor_payments(self):
        self.ensure_one()
        payments = self._get_reconciled_payments(self._get_vendor_bills())
        action = {
            "name": self.env._("Pagos a proveedor"),
            "type": "ir.actions.act_window",
            "res_model": "account.payment",
            "view_mode": "list,form",
            "domain": [("id", "in", payments.ids)],
            "target": "current",
        }
        if len(payments) == 1:
            action.update({"view_mode": "form", "res_id": payments.id})
        return action
