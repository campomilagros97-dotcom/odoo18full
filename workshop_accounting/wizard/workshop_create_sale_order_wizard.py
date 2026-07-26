from odoo import fields, models
from odoo.exceptions import UserError


class WorkshopCreateSaleOrderWizard(models.TransientModel):
    _name = "workshop.create.sale.order.wizard"
    _description = "Crear orden de venta desde orden de servicio de taller"

    order_id = fields.Many2one(
        "workshop.service.order", string="Orden de servicio", required=True
    )
    include_labor = fields.Boolean(string="Incluir mano de obra", default=True)
    include_parts = fields.Boolean(string="Incluir repuestos", default=True)
    parts_pricing_policy = fields.Selection(
        [("list_price", "Precio de venta"), ("cost", "Precio de costo")],
        string="Política de precio de repuestos",
        default="list_price",
        required=True,
    )

    def _get_or_create_labor_product(self):
        product = self.env["product.product"].search(
            [("default_code", "=", "WORKSHOP_LABOR_SERVICE")], limit=1
        )
        if product:
            return product
        template = self.env["product.template"].create(
            {
                "name": self.env._("Servicio de mano de obra de taller"),
                "default_code": "WORKSHOP_LABOR_SERVICE",
                "detailed_type": "service",
                "sale_ok": True,
                "purchase_ok": False,
                "list_price": 0.0,
            }
        )
        return template.product_variant_id

    def _build_order_lines(self):
        self.ensure_one()
        line_commands = []
        labor_product = self._get_or_create_labor_product()

        if self.include_labor:
            labor_lines = self.env["workshop.labor.line"].search([("order_id", "=", self.order_id.id)])
            for labor in labor_lines:
                line_commands.append(
                    (
                        0,
                        0,
                        {
                            "product_id": labor_product.id,
                            "name": self.env._("Mano de obra: %(description)s")
                            % {"description": labor.description},
                            "product_uom_qty": 1.0,
                            "price_unit": labor.amount,
                        },
                    )
                )

        if self.include_parts:
            part_lines = self.env["workshop.parts.consumption.line"].search(
                [("order_id", "=", self.order_id.id), ("state", "=", "done")]
            )
            for part_line in part_lines:
                unit_price = (
                    part_line.product_id.list_price
                    if self.parts_pricing_policy == "list_price"
                    else part_line.product_id.standard_price
                )
                line_commands.append(
                    (
                        0,
                        0,
                        {
                            "product_id": part_line.product_id.id,
                            "name": part_line.product_id.display_name,
                            "product_uom_qty": part_line.quantity,
                            "price_unit": unit_price,
                        },
                    )
                )
        return line_commands

    def action_create_sale_order(self):
        self.ensure_one()
        if self.order_id.sale_order_id:
            return self.order_id.action_view_sale_order()
        if not self.order_id.partner_id:
            raise UserError(self.env._("La orden de servicio no tiene cliente asignado."))
        line_commands = self._build_order_lines()
        if not line_commands:
            raise UserError(
                self.env._("No hay mano de obra ni repuestos consumidos para facturar en esta orden de servicio.")
            )
        sale_order = self.env["sale.order"].create(
            {
                "partner_id": self.order_id.partner_id.id,
                "company_id": self.order_id.company_id.id,
                "origin": self.order_id.name,
                "workshop_service_order_id": self.order_id.id,
                "order_line": line_commands,
            }
        )
        self.order_id.sale_order_id = sale_order.id
        return self.order_id.action_view_sale_order()
