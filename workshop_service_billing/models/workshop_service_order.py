from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class WorkshopServiceOrder(models.Model):
    _inherit = "workshop.service.order"

    billing_route = fields.Selection(
        [
            ("direct_invoice", "Factura directa"),
            ("sale_order", "Flujo con orden de venta"),
        ],
        string="Ruta de facturación",
        default="direct_invoice",
        required=True,
        tracking=True,
    )
    parts_line_ids = fields.One2many(
        "workshop.parts.consumption.line",
        "order_id",
        string="Consumo de repuestos",
    )
    labor_line_ids = fields.One2many(
        "workshop.labor.line",
        "order_id",
        string="Líneas de mano de obra",
    )
    invoice_ids = fields.Many2many(
        "account.move",
        "workshop_service_order_invoice_rel",
        "order_id",
        "invoice_id",
        string="Facturas",
        domain=[("move_type", "=", "out_invoice")],
    )
    sale_order_ids = fields.Many2many(
        "sale.order",
        "workshop_service_order_sale_rel",
        "order_id",
        "sale_id",
        string="Órdenes de venta",
    )
    invoice_count = fields.Integer(compute="_compute_commercial_counts")
    sale_order_count = fields.Integer(compute="_compute_commercial_counts")
    currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", readonly=True
    )
    labor_amount_total = fields.Monetary(
        string="Total mano de obra", currency_field="currency_id", compute="_compute_totals"
    )
    parts_amount_total = fields.Monetary(
        string="Total repuestos", currency_field="currency_id", compute="_compute_totals"
    )
    amount_total_to_bill = fields.Monetary(
        string="Total a cobrar", currency_field="currency_id", compute="_compute_totals"
    )
    paid_amount_total = fields.Monetary(
        string="Monto pagado", currency_field="currency_id", compute="_compute_payment_summary"
    )
    residual_amount_total = fields.Monetary(
        string="Monto pendiente",
        currency_field="currency_id",
        compute="_compute_payment_summary",
    )
    payment_status = fields.Selection(
        [
            ("no_invoice", "Sin factura"),
            ("not_paid", "No pagado"),
            ("partial", "Pago parcial"),
            ("paid", "Pagado"),
        ],
        string="Estado de pago",
        compute="_compute_payment_summary",
    )
    mechanic_status = fields.Selection(
        [
            ("pending", "Pendiente"),
            ("received", "Recibido por mecánico"),
            ("ready_for_delivery", "Listo para entrega"),
        ],
        string="Estado mecánico",
        default="pending",
        tracking=True,
    )
    mechanic_received_by_id = fields.Many2one(
        "res.users", readonly=True, string="Recibido por mecánico"
    )
    mechanic_received_datetime = fields.Datetime(
        string="Fecha/hora recepción mecánico", readonly=True
    )
    mechanic_ready_by_id = fields.Many2one(
        "res.users", readonly=True, string="Listo por mecánico"
    )
    mechanic_ready_datetime = fields.Datetime(
        string="Fecha/hora listo para entrega", readonly=True
    )
    pre_delivery_validated = fields.Boolean(
        string="Pre-entrega validada", readonly=True, tracking=True
    )
    pre_delivery_validated_by_id = fields.Many2one(
        "res.users", readonly=True, string="Validado por"
    )
    pre_delivery_validated_datetime = fields.Datetime(
        string="Fecha/hora validación pre-entrega", readonly=True
    )
    pre_delivery_issue_count = fields.Integer(
        string="Cantidad de incidencias pre-entrega",
        compute="_compute_pre_delivery_issue_count",
    )
    pre_delivery_last_note = fields.Char(string="Última nota pre-entrega", readonly=True)

    @api.depends("invoice_ids", "sale_order_ids")
    def _compute_commercial_counts(self):
        for order in self:
            order.invoice_count = len(order.invoice_ids)
            order.sale_order_count = len(order.sale_order_ids)

    @api.depends("labor_line_ids.amount", "parts_line_ids.estimated_cost", "parts_line_ids.state")
    def _compute_totals(self):
        for order in self:
            labor_total = sum(order.labor_line_ids.mapped("amount"))
            parts_total = sum(
                order.parts_line_ids.filtered(lambda line: line.state == "done").mapped(
                    "estimated_cost"
                )
            )
            order.labor_amount_total = labor_total
            order.parts_amount_total = parts_total
            order.amount_total_to_bill = labor_total + parts_total

    @api.depends(
        "invoice_ids.state",
        "invoice_ids.payment_state",
        "invoice_ids.amount_total",
        "invoice_ids.amount_residual",
    )
    def _compute_payment_summary(self):
        for order in self:
            invoices = order.invoice_ids.filtered(
                lambda inv: inv.move_type == "out_invoice" and inv.state == "posted"
            )
            if not invoices:
                order.payment_status = "no_invoice"
                order.paid_amount_total = 0.0
                order.residual_amount_total = 0.0
                continue
            total = sum(invoices.mapped("amount_total"))
            residual = sum(invoices.mapped("amount_residual"))
            paid = total - residual
            order.paid_amount_total = paid
            order.residual_amount_total = residual
            if residual <= 0:
                order.payment_status = "paid"
            elif paid <= 0:
                order.payment_status = "not_paid"
            else:
                order.payment_status = "partial"

    @api.depends(
        "state",
        "diagnosis",
        "mechanic_status",
        "task_ids.state",
        "parts_line_ids.state",
        "parts_line_ids.quantity",
        "labor_line_ids.pricing_mode",
        "labor_line_ids.hours",
        "labor_line_ids.rate",
    )
    def _compute_pre_delivery_issue_count(self):
        for order in self:
            order.pre_delivery_issue_count = len(order._get_pre_delivery_issues())

    def _is_manager(self):
        return self.env.user.has_group("workshop_vehicle_profile.group_workshop_manager")

    def _is_advisor(self):
        return self.env.user.has_group("workshop_vehicle_profile.group_workshop_advisor")

    def _is_mechanic(self):
        return self.env.user.has_group("workshop_vehicle_profile.group_workshop_mechanic")

    def _is_mechanic_only(self):
        return self._is_mechanic() and not self._is_advisor() and not self._is_manager()

    def _is_superuser(self):
        return self.env.is_superuser()

    def _ensure_advisor_or_manager(self):
        if self._is_superuser():
            return
        if not (self._is_advisor() or self._is_manager()):
            raise UserError(
                self.env._("Solo asesores o gerentes de taller pueden ejecutar esta acción.")
            )

    def _ensure_mechanic_assigned(self):
        if not self._is_mechanic_only():
            return
        user = self.env.user
        unassigned = self.filtered(
            lambda order: not order.task_ids.filtered(lambda task: task.mechanic_id == user)
        )
        if unassigned:
            raise UserError(
                self.env._("Solo puedes operar en órdenes de servicio donde estés asignado.")
            )

    def _ensure_mechanic_or_management(self):
        if self._is_superuser():
            return
        if self._is_advisor() or self._is_manager():
            return
        if self._is_mechanic_only():
            self._ensure_mechanic_assigned()
            return
        raise UserError(self.env._("No tienes acceso a esta acción."))

    def _invalidate_pre_delivery_validation(self):
        validated_orders = self.filtered("pre_delivery_validated")
        if validated_orders:
            super(WorkshopServiceOrder, validated_orders.with_context(skip_role_checks=True)).write(
                {
                    "pre_delivery_validated": False,
                    "pre_delivery_validated_by_id": False,
                    "pre_delivery_validated_datetime": False,
                    "pre_delivery_last_note": False,
                }
            )

    def _get_pre_delivery_issues(self):
        self.ensure_one()
        issues = []
        if not self.diagnosis:
            issues.append(self.env._("El diagnóstico es obligatorio."))
        open_tasks = self.task_ids.filtered(lambda task: task.state == "todo")
        if open_tasks:
            issues.append(self.env._("Hay tareas pendientes por completar."))
        draft_parts = self.parts_line_ids.filtered(lambda line: line.state == "draft")
        if draft_parts:
            issues.append(self.env._("Hay líneas de repuestos pendientes por consumir."))
        invalid_labor = self.labor_line_ids.filtered(
            lambda line: (line.pricing_mode == "hourly" and line.hours <= 0)
            or line.rate < 0
        )
        if invalid_labor:
            issues.append(self.env._("Hay líneas de mano de obra con valores inválidos."))
        if self.mechanic_status != "ready_for_delivery":
            issues.append(self.env._("El mecánico debe marcar la unidad como lista para entrega."))
        return issues

    def write(self, vals):
        if not self.env.context.get("skip_role_checks"):
            if self._is_mechanic_only():
                blocked_fields = {
                    "vehicle_id",
                    "partner_id",
                    "checkin_datetime",
                    "diagnosis",
                    "company_id",
                    "billing_route",
                }
                if blocked_fields.intersection(vals):
                    raise UserError(
                        self.env._(
                            "Los mecánicos no pueden editar cliente, diagnóstico ni campos comerciales."
                        )
                    )
        result = super().write(vals)
        trigger_fields = {
            "diagnosis",
            "state",
            "mechanic_status",
            "task_ids",
            "vehicle_id",
            "checkin_datetime",
        }
        if (
            not self.env.context.get("skip_pre_delivery_reset")
            and trigger_fields.intersection(vals)
        ):
            self._invalidate_pre_delivery_validation()
        return result

    def action_receive(self):
        self._ensure_advisor_or_manager()
        return super().action_receive()

    def action_diagnose(self):
        self._ensure_advisor_or_manager()
        return super().action_diagnose()

    def action_start(self):
        self._ensure_mechanic_or_management()
        return super().action_start()

    def action_mark_done(self):
        self._ensure_mechanic_or_management()
        return super().action_mark_done()

    def action_cancel(self):
        self._ensure_advisor_or_manager()
        return super().action_cancel()

    def action_reset_to_draft(self):
        self._ensure_advisor_or_manager()
        return super().action_reset_to_draft()

    def action_mechanic_receive_unit(self):
        self._ensure_mechanic_or_management()
        now = fields.Datetime.now()
        for order in self:
            order.write(
                {
                    "mechanic_status": "received",
                    "mechanic_received_by_id": self.env.user.id,
                    "mechanic_received_datetime": now,
                }
            )

    def action_mechanic_ready_for_delivery(self):
        self._ensure_mechanic_or_management()
        now = fields.Datetime.now()
        for order in self:
            order.write(
                {
                    "mechanic_status": "ready_for_delivery",
                    "mechanic_ready_by_id": self.env.user.id,
                    "mechanic_ready_datetime": now,
                }
            )

    def action_validate_pre_delivery(self):
        self._ensure_mechanic_or_management()
        for order in self:
            issues = order._get_pre_delivery_issues()
            if issues:
                raise UserError(
                    self.env._("La validación pre-entrega falló:\n- %s")
                    % "\n- ".join(issues)
                )
            order.with_context(skip_pre_delivery_reset=True).write(
                {
                    "pre_delivery_validated": True,
                    "pre_delivery_validated_by_id": self.env.user.id,
                    "pre_delivery_validated_datetime": fields.Datetime.now(),
                    "pre_delivery_last_note": self.env._("Validación completada correctamente."),
                }
            )

    def action_deliver(self):
        for order in self:
            if not order.pre_delivery_validated:
                raise UserError(
                    self.env._(
                        "Debes completar la validación pre-entrega antes de entregar la unidad."
                    )
                )
            if self._is_mechanic_only():
                assigned_pending = order.task_ids.filtered(
                    lambda task: task.mechanic_id == self.env.user and task.state == "todo"
                )
                if assigned_pending:
                    raise UserError(
                        self.env._(
                            "Aún tienes tareas asignadas pendientes antes de confirmar la entrega."
                        )
                    )
        return super().action_deliver()

    def _get_labor_product(self):
        template = self.env.ref(
            "workshop_service_billing.product_workshop_labor_service_template",
            raise_if_not_found=False,
        )
        product = template.product_variant_id if template else False
        if not product or not product.exists():
            raise UserError(self.env._("El producto de mano de obra de taller no está configurado."))
        return product

    def _prepare_labor_invoice_line_vals(self):
        labor_product = self._get_labor_product()
        line_vals = []
        for labor_line in self.labor_line_ids:
            quantity = labor_line.hours if labor_line.pricing_mode == "hourly" else 1.0
            price_unit = labor_line.rate if labor_line.pricing_mode == "hourly" else labor_line.amount
            line_vals.append(
                {
                    "product_id": labor_product.id,
                    "name": self.env._("Mano de obra - %s") % labor_line.description,
                    "quantity": quantity,
                    "price_unit": price_unit,
                    "tax_ids": [
                        Command.set(
                            labor_product.taxes_id.filtered(
                                lambda tax: tax.company_id == self.company_id
                            ).ids
                        )
                    ],
                }
            )
        return line_vals

    def _prepare_parts_invoice_line_vals(self):
        line_vals = []
        parts_lines = self.parts_line_ids.filtered(lambda line: line.state == "done")
        for part_line in parts_lines:
            line_vals.append(
                {
                    "product_id": part_line.product_id.id,
                    "name": self.env._("Repuesto - %s") % part_line.product_id.display_name,
                    "quantity": part_line.quantity,
                    "price_unit": part_line.product_id.lst_price,
                    "tax_ids": [
                        Command.set(
                            part_line.product_id.taxes_id.filtered(
                                lambda tax: tax.company_id == self.company_id
                            ).ids
                        )
                    ],
                }
            )
        return line_vals

    def _ensure_billable_lines(self):
        if not self.labor_line_ids and not self.parts_line_ids.filtered(
            lambda line: line.state == "done"
        ):
            raise UserError(
                self.env._(
                    "Se requiere al menos una línea de mano de obra o un repuesto consumido para crear documentos de cobro."
                )
            )

    def _ensure_no_active_customer_invoices(self):
        active_invoices = self.invoice_ids.filtered(
            lambda inv: inv.move_type == "out_invoice" and inv.state != "cancel"
        )
        if active_invoices:
            raise UserError(
                self.env._("Esta orden de servicio ya tiene una factura de cliente activa.")
            )

    def _create_direct_invoice(self):
        self.ensure_one()
        self._ensure_billable_lines()
        self._ensure_no_active_customer_invoices()
        if not self.partner_id:
            raise UserError(self.env._("Se requiere cliente para crear una factura."))

        line_vals = self._prepare_labor_invoice_line_vals() + self._prepare_parts_invoice_line_vals()
        invoice = self.env["account.move"].with_company(self.company_id).create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_id.id,
                "invoice_origin": self.name,
                "invoice_line_ids": [Command.create(vals) for vals in line_vals],
            }
        )
        self.write({"invoice_ids": [Command.link(invoice.id)]})
        return invoice

    def _prepare_sale_order_line_vals(self):
        labor_product = self._get_labor_product()
        line_vals = []
        for labor_line in self.labor_line_ids:
            quantity = labor_line.hours if labor_line.pricing_mode == "hourly" else 1.0
            price_unit = labor_line.rate if labor_line.pricing_mode == "hourly" else labor_line.amount
            line_vals.append(
                {
                    "product_id": labor_product.id,
                    "name": self.env._("Mano de obra - %s") % labor_line.description,
                    "product_uom_qty": quantity,
                    "price_unit": price_unit,
                }
            )
        for part_line in self.parts_line_ids.filtered(lambda line: line.state == "done"):
            line_vals.append(
                {
                    "product_id": part_line.product_id.id,
                    "name": self.env._("Repuesto - %s") % part_line.product_id.display_name,
                    "product_uom_qty": part_line.quantity,
                    "price_unit": part_line.product_id.lst_price,
                }
            )
        return line_vals

    def _create_sale_order_for_billing(self):
        self.ensure_one()
        self._ensure_billable_lines()
        if self.parts_line_ids.filtered(lambda line: line.state == "done"):
            raise UserError(
                self.env._(
                    "Para evitar doble descuento de inventario, las órdenes con repuestos consumidos deben facturarse por factura directa."
                )
            )
        active_sale_orders = self.sale_order_ids.filtered(lambda sale: sale.state != "cancel")
        if active_sale_orders:
            raise UserError(
                self.env._("Esta orden de servicio ya tiene una orden de venta activa.")
            )
        if not self.partner_id:
            raise UserError(
                self.env._("Se requiere cliente para crear una orden de venta desde la orden de servicio.")
            )
        line_vals = self._prepare_sale_order_line_vals()
        sale_order = self.env["sale.order"].with_company(self.company_id).create(
            {
                "partner_id": self.partner_id.id,
                "origin": self.name,
                "order_line": [Command.create(vals) for vals in line_vals],
            }
        )
        self.write({"sale_order_ids": [Command.link(sale_order.id)]})
        return sale_order

    def action_create_billing_document(self):
        self.ensure_one()
        self._ensure_advisor_or_manager()
        if not self.pre_delivery_validated:
            raise UserError(
                self.env._("La validación pre-entrega debe completarse antes de facturar.")
            )
        if self.billing_route == "direct_invoice":
            invoice = self._create_direct_invoice()
            return self._open_invoice_action(invoice)

        self._ensure_no_active_customer_invoices()
        sale_order = self._create_sale_order_for_billing()
        if sale_order.state in ("draft", "sent"):
            sale_order.action_confirm()
        invoices = sale_order._create_invoices()
        if invoices:
            self.write({"invoice_ids": [Command.link(invoice.id) for invoice in invoices]})
            return self.action_view_invoices()
        return self._open_sale_action(sale_order)

    def action_view_invoices(self):
        self.ensure_one()
        action = self.env.ref("account.action_move_out_invoice_type").read()[0]
        action["domain"] = [("id", "in", self.invoice_ids.ids)]
        if len(self.invoice_ids) == 1:
            action["views"] = [(False, "form")]
            action["res_id"] = self.invoice_ids.id
        return action

    def action_view_sale_orders(self):
        self.ensure_one()
        action = self.env.ref("sale.action_orders").read()[0]
        action["domain"] = [("id", "in", self.sale_order_ids.ids)]
        if len(self.sale_order_ids) == 1:
            action["views"] = [(False, "form")]
            action["res_id"] = self.sale_order_ids.id
        return action

    def _open_invoice_action(self, invoice):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Factura de cliente"),
            "res_model": "account.move",
            "view_mode": "form",
            "res_id": invoice.id,
            "target": "current",
        }

    def _open_sale_action(self, sale_order):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Orden de venta"),
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": sale_order.id,
            "target": "current",
        }

    def action_open_register_payment(self):
        self.ensure_one()
        self._ensure_advisor_or_manager()
        invoice = self.invoice_ids.filtered(
            lambda inv: inv.move_type == "out_invoice"
            and inv.state in ("draft", "posted")
            and inv.payment_state in ("not_paid", "partial")
        )[:1]
        if not invoice:
            raise UserError(
                self.env._(
                    "No hay facturas disponibles para registrar pago. Crea y publica una factura primero."
                )
            )
        if invoice.state == "draft":
            invoice.action_post()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Registrar pago"),
            "res_model": "account.payment.register",
            "view_mode": "form",
            "target": "new",
            "context": {
                "active_model": "account.move",
                "active_ids": invoice.ids,
            },
        }


class WorkshopServiceTask(models.Model):
    _inherit = "workshop.service.task"

    def write(self, vals):
        result = super().write(vals)
        if {"state", "spent_hours", "estimated_hours"}.intersection(vals):
            self.mapped("order_id")._invalidate_pre_delivery_validation()
        return result


class WorkshopPartsConsumptionLine(models.Model):
    _inherit = "workshop.parts.consumption.line"

    def _ensure_mechanic_can_operate_order(self, order):
        user = self.env.user
        if self.env.is_superuser():
            return
        is_mechanic_only = user.has_group(
            "workshop_vehicle_profile.group_workshop_mechanic"
        ) and not user.has_group("workshop_vehicle_profile.group_workshop_advisor") and not user.has_group(
            "workshop_vehicle_profile.group_workshop_manager"
        )
        if not is_mechanic_only:
            return
        if not order.task_ids.filtered(lambda task: task.mechanic_id == user):
            raise UserError(
                self.env._("Solo puedes consumir repuestos en órdenes de servicio asignadas a ti.")
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            order = self.env["workshop.service.order"].browse(vals.get("order_id"))
            if order:
                self._ensure_mechanic_can_operate_order(order)
        records = super().create(vals_list)
        records.mapped("order_id")._invalidate_pre_delivery_validation()
        return records

    def write(self, vals):
        for order in self.mapped("order_id"):
            self._ensure_mechanic_can_operate_order(order)
        result = super().write(vals)
        if {"state", "quantity", "product_id"}.intersection(vals):
            self.mapped("order_id")._invalidate_pre_delivery_validation()
        return result

    def action_consume(self):
        result = super().action_consume()
        self.mapped("order_id")._invalidate_pre_delivery_validation()
        return result

    def action_cancel(self):
        result = super().action_cancel()
        self.mapped("order_id")._invalidate_pre_delivery_validation()
        return result


class WorkshopLaborLine(models.Model):
    _inherit = "workshop.labor.line"

    def _ensure_mechanic_line_scope(self, vals):
        user = self.env.user
        if self.env.is_superuser():
            return
        is_mechanic_only = user.has_group(
            "workshop_vehicle_profile.group_workshop_mechanic"
        ) and not user.has_group("workshop_vehicle_profile.group_workshop_advisor") and not user.has_group(
            "workshop_vehicle_profile.group_workshop_manager"
        )
        if not is_mechanic_only:
            return
        mechanic_id = vals.get("mechanic_id", user.id)
        if mechanic_id != user.id:
            raise UserError(self.env._("Los mecánicos solo pueden crear líneas de mano de obra para sí mismos."))
        order = self.env["workshop.service.order"].browse(vals.get("order_id"))
        if order and not order.task_ids.filtered(lambda task: task.mechanic_id == user):
            raise UserError(
                self.env._("Solo puedes registrar mano de obra en órdenes de servicio asignadas a ti.")
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._ensure_mechanic_line_scope(vals)
        records = super().create(vals_list)
        records.mapped("order_id")._invalidate_pre_delivery_validation()
        return records

    def write(self, vals):
        user = self.env.user
        is_mechanic_only = user.has_group(
            "workshop_vehicle_profile.group_workshop_mechanic"
        ) and not user.has_group("workshop_vehicle_profile.group_workshop_advisor") and not user.has_group(
            "workshop_vehicle_profile.group_workshop_manager"
        )
        if is_mechanic_only and "mechanic_id" in vals and vals["mechanic_id"] != user.id:
            raise UserError(
                self.env._("Los mecánicos solo pueden reasignar líneas de mano de obra para sí mismos.")
            )
        result = super().write(vals)
        if {"pricing_mode", "hours", "rate", "amount", "mechanic_id"}.intersection(vals):
            self.mapped("order_id")._invalidate_pre_delivery_validation()
        return result
