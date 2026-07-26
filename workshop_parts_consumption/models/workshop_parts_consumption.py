from odoo import api, fields, models
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    workshop_warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Almacén de taller",
    )
    store_warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Almacén de tienda",
    )
    workshop_consume_location_id = fields.Many2one(
        "stock.location",
        string="Ubicación de consumo de taller",
        domain="[('usage', 'in', ('inventory', 'production', 'customer'))]",
    )


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    workshop_warehouse_id = fields.Many2one(
        related="company_id.workshop_warehouse_id",
        readonly=False,
        string="Almacén de taller",
    )
    store_warehouse_id = fields.Many2one(
        related="company_id.store_warehouse_id",
        readonly=False,
        string="Almacén de tienda",
    )
    workshop_consume_location_id = fields.Many2one(
        related="company_id.workshop_consume_location_id",
        readonly=False,
        string="Ubicación de consumo de taller",
    )


class WorkshopServiceOrder(models.Model):
    _inherit = "workshop.service.order"

    workshop_warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Almacén de taller",
        domain="[('company_id', '=', company_id)]",
        default=lambda self: self.env.company.workshop_warehouse_id,
    )
    store_warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Almacén de tienda",
        domain="[('company_id', '=', company_id)]",
        default=lambda self: self.env.company.store_warehouse_id,
    )
    internal_transfer_ids = fields.One2many(
        "stock.picking",
        "workshop_service_order_id",
        string="Traspasos internos",
    )
    internal_transfer_count = fields.Integer(
        string="Traspasos",
        compute="_compute_internal_transfer_count",
    )

    @api.depends("internal_transfer_ids")
    def _compute_internal_transfer_count(self):
        for order in self:
            order.internal_transfer_count = len(order.internal_transfer_ids)

    def _ensure_warehouse_config(self):
        self.ensure_one()
        if not self.store_warehouse_id:
            raise UserError(self.env._("Debes configurar el almacén de tienda en la orden."))
        if not self.workshop_warehouse_id:
            raise UserError(self.env._("Debes configurar el almacén de taller en la orden."))
        if not self.store_warehouse_id.lot_stock_id:
            raise UserError(self.env._("El almacén de tienda no tiene ubicación de stock definida."))
        if not self.workshop_warehouse_id.lot_stock_id:
            raise UserError(self.env._("El almacén de taller no tiene ubicación de stock definida."))

    def action_create_internal_transfer(self):
        self.ensure_one()
        self._ensure_warehouse_config()
        source_location = self.store_warehouse_id.lot_stock_id
        destination_location = self.workshop_warehouse_id.lot_stock_id
        transfer_type = self.store_warehouse_id.int_type_id or self.env["stock.picking.type"].search(
            [
                ("code", "=", "internal"),
                ("warehouse_id", "=", self.store_warehouse_id.id),
                ("company_id", "=", self.company_id.id),
            ],
            limit=1,
        )
        if not transfer_type:
            raise UserError(self.env._("No existe tipo de operación interno para el almacén de tienda."))

        pending_lines = self.parts_line_ids.filtered(lambda line: line.state == "draft")
        if not pending_lines:
            raise UserError(self.env._("No hay líneas de repuestos en borrador para solicitar."))
        move_commands = []
        for line in pending_lines:
            if line.quantity <= 0:
                continue
            move_commands.append(
                (
                    0,
                    0,
                    {
                        "name": line.product_id.display_name,
                        "product_id": line.product_id.id,
                        "product_uom_qty": line.quantity,
                        "product_uom": line.product_id.uom_id.id,
                        "location_id": source_location.id,
                        "location_dest_id": destination_location.id,
                    },
                )
            )
        if not move_commands:
            raise UserError(self.env._("No hay cantidades válidas para crear el traspaso interno."))

        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": transfer_type.id,
                "location_id": source_location.id,
                "location_dest_id": destination_location.id,
                "origin": self.name,
                "company_id": self.company_id.id,
                "workshop_service_order_id": self.id,
                "move_ids_without_package": move_commands,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Traspaso interno"),
            "res_model": "stock.picking",
            "view_mode": "form",
            "res_id": picking.id,
            "target": "current",
        }

    def action_view_internal_transfers(self):
        self.ensure_one()
        action = self.env.ref("stock.action_picking_tree_all").read()[0]
        action["domain"] = [("id", "in", self.internal_transfer_ids.ids)]
        if len(self.internal_transfer_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.internal_transfer_ids.id
        return action


class StockPicking(models.Model):
    _inherit = "stock.picking"

    workshop_service_order_id = fields.Many2one(
        "workshop.service.order",
        string="Orden de servicio de taller",
        index=True,
        copy=False,
    )


class WorkshopPartsConsumptionLine(models.Model):
    _name = "workshop.parts.consumption.line"
    _description = "Línea de consumo de repuestos"
    _order = "id desc"

    order_id = fields.Many2one(
        "workshop.service.order",
        string="Orden de servicio",
        required=True,
        ondelete="cascade",
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Producto",
        required=True,
        domain=[("is_storable", "=", True)],
    )
    quantity = fields.Float(string="Cantidad", default=1.0, required=True)
    uom_id = fields.Many2one(
        "uom.uom", string="Unidad de medida", related="product_id.uom_id", readonly=True
    )
    source_location_id = fields.Many2one(
        "stock.location",
        string="Ubicación origen",
        required=True,
        domain=[("usage", "=", "internal")],
        default=lambda self: self._default_source_location_id(),
    )
    consume_location_id = fields.Many2one(
        "stock.location",
        string="Ubicación consumo",
        required=True,
        domain=[("usage", "in", ("inventory", "production", "customer"))],
        default=lambda self: self._default_consume_location_id(),
    )
    stock_move_id = fields.Many2one(
        "stock.move", string="Movimiento de inventario", readonly=True, copy=False
    )
    estimated_cost = fields.Float(
        string="Costo estimado", compute="_compute_estimated_cost", store=True
    )
    state = fields.Selection(
        [("draft", "Borrador"), ("done", "Hecho"), ("cancelled", "Cancelado")],
        string="Estado",
        default="draft",
        required=True,
    )
    company_id = fields.Many2one(related="order_id.company_id", store=True, readonly=True)

    @api.model
    def _default_source_location_id(self):
        wh = self.env.company.workshop_warehouse_id or self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)],
            limit=1,
        )
        if wh and wh.lot_stock_id:
            return wh.lot_stock_id
        return self.env["stock.location"].search([("usage", "=", "internal")], limit=1)

    @api.model
    def _default_consume_location_id(self):
        company_location = self.env.company.workshop_consume_location_id
        if company_location:
            return company_location
        return self.env["stock.location"].search(
            [("usage", "in", ("inventory", "production", "customer"))], limit=1
        )

    @api.onchange("order_id")
    def _onchange_order_id_locations(self):
        for line in self:
            order = line.order_id
            if order and order.workshop_warehouse_id and order.workshop_warehouse_id.lot_stock_id:
                line.source_location_id = order.workshop_warehouse_id.lot_stock_id
            company_consume = order.company_id.workshop_consume_location_id if order else False
            if company_consume:
                line.consume_location_id = company_consume

    @api.depends("product_id", "quantity")
    def _compute_estimated_cost(self):
        for line in self:
            line.estimated_cost = line.product_id.standard_price * line.quantity

    def _validate_before_consume(self):
        for line in self:
            if line.state != "draft":
                raise UserError(self.env._("Solo se pueden consumir líneas en borrador."))
            if line.quantity <= 0:
                raise UserError(self.env._("La cantidad debe ser mayor que cero."))
            if line.order_id.state == "cancelled":
                raise UserError(self.env._("No se pueden consumir repuestos para órdenes canceladas."))
            workshop_location = line.order_id.workshop_warehouse_id.lot_stock_id
            if workshop_location and line.source_location_id != workshop_location:
                raise UserError(
                    self.env._("El consumo debe salir desde la ubicación de stock del almacén de taller.")
                )
            available = self.env["stock.quant"]._get_available_quantity(
                line.product_id, line.source_location_id
            )
            if available < line.quantity:
                raise UserError(
                    self.env._(
                        "No hay suficiente inventario de %(product)s en %(location)s. Disponible: %(available)s"
                    )
                    % {
                        "product": line.product_id.display_name,
                        "location": line.source_location_id.display_name,
                        "available": available,
                    }
                )

    def action_consume(self):
        self._validate_before_consume()
        for line in self:
            move = self.env["stock.move"].create(
                {
                    "name": self.env._("Consumo de taller %s") % line.order_id.name,
                    "product_id": line.product_id.id,
                    "product_uom_qty": line.quantity,
                    "product_uom": line.product_id.uom_id.id,
                    "location_id": line.source_location_id.id,
                    "location_dest_id": line.consume_location_id.id,
                    "origin": line.order_id.name,
                    "company_id": line.order_id.company_id.id,
                }
            )
            move._action_confirm()
            move._action_assign()
            if move.move_line_ids:
                for move_line in move.move_line_ids:
                    move_line.quantity = line.quantity
            else:
                self.env["stock.move.line"].create(
                    {
                        "move_id": move.id,
                        "product_id": line.product_id.id,
                        "product_uom_id": line.product_id.uom_id.id,
                        "quantity": line.quantity,
                        "location_id": line.source_location_id.id,
                        "location_dest_id": line.consume_location_id.id,
                        "company_id": line.order_id.company_id.id,
                    }
                )
            move._action_done()
            line.write({"stock_move_id": move.id, "state": "done"})

    def action_cancel(self):
        self.write({"state": "cancelled"})
