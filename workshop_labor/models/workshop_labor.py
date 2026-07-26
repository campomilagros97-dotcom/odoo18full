from odoo import api, fields, models
from odoo.exceptions import UserError


class WorkshopLaborLine(models.Model):
    _name = "workshop.labor.line"
    _description = "Línea de mano de obra"
    _order = "id desc"

    order_id = fields.Many2one(
        "workshop.service.order",
        string="Orden de servicio",
        required=True,
        ondelete="cascade",
        index=True,
    )
    mechanic_id = fields.Many2one("res.users", string="Mecánico", required=True)
    description = fields.Char(string="Descripción", required=True)
    pricing_mode = fields.Selection(
        [("hourly", "Por hora"), ("fixed", "Fijo")],
        string="Modo de cobro",
        default="hourly",
        required=True,
    )
    hours = fields.Float(string="Horas", default=1.0)
    rate = fields.Float(string="Tarifa", default=0.0)
    amount = fields.Float(string="Monto", compute="_compute_amount", store=True)
    company_id = fields.Many2one(related="order_id.company_id", store=True, readonly=True)

    @api.depends("pricing_mode", "hours", "rate")
    def _compute_amount(self):
        for line in self:
            if line.pricing_mode == "hourly":
                line.amount = line.hours * line.rate
            else:
                line.amount = line.rate

    @api.model_create_multi
    def create(self, vals_list):
        orders = self.env["workshop.service.order"].browse(
            [vals["order_id"] for vals in vals_list if vals.get("order_id")]
        )
        if orders.filtered(lambda order: order.state == "cancelled"):
            raise UserError(self.env._("No se pueden agregar líneas de mano de obra en órdenes canceladas."))
        return super().create(vals_list)

    def write(self, vals):
        if self.filtered(lambda line: line.order_id.state == "cancelled"):
            raise UserError(self.env._("No se pueden modificar líneas de mano de obra en órdenes canceladas."))
        return super().write(vals)


class WorkshopProfitabilityWizard(models.TransientModel):
    _name = "workshop.profitability.wizard"
    _description = "Asistente de rentabilidad de taller"

    date_from = fields.Date(
        string="Desde", required=True, default=fields.Date.context_today
    )
    date_to = fields.Date(string="Hasta", required=True, default=fields.Date.context_today)
    line_ids = fields.One2many(
        "workshop.profitability.line", "wizard_id", string="Órdenes"
    )

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        domain = [("checkin_datetime", ">=", self.date_from), ("checkin_datetime", "<=", self.date_to)]
        orders = self.env["workshop.service.order"].search(domain)
        labor_model = self.env["workshop.labor.line"]
        parts_model = self.env["workshop.parts.consumption.line"]
        line_model = self.env["workshop.profitability.line"]
        for order in orders:
            labor_cost = sum(labor_model.search([("order_id", "=", order.id)]).mapped("amount"))
            parts_cost = sum(
                parts_model.search([("order_id", "=", order.id), ("state", "=", "done")]).mapped(
                    "estimated_cost"
                )
            )
            expected_revenue = 0.0
            total_cost = labor_cost + parts_cost
            line_model.create(
                {
                    "wizard_id": self.id,
                    "order_id": order.id,
                    "vehicle_id": order.vehicle_id.id,
                    "partner_id": order.partner_id.id,
                    "labor_cost": labor_cost,
                    "parts_cost": parts_cost,
                    "expected_revenue": expected_revenue,
                    "total_cost": total_cost,
                    "margin": expected_revenue - total_cost,
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Costo y rentabilidad de taller"),
            "res_model": "workshop.profitability.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class WorkshopProfitabilityLine(models.TransientModel):
    _name = "workshop.profitability.line"
    _description = "Línea de rentabilidad de taller"
    _order = "id desc"

    wizard_id = fields.Many2one(
        "workshop.profitability.wizard", required=True, ondelete="cascade"
    )
    order_id = fields.Many2one("workshop.service.order", string="Orden de servicio")
    vehicle_id = fields.Many2one("workshop.vehicle", string="Vehículo")
    partner_id = fields.Many2one("res.partner", string="Cliente")
    labor_cost = fields.Float(string="Costo mano de obra")
    parts_cost = fields.Float(string="Costo repuestos")
    expected_revenue = fields.Float(string="Ingreso esperado")
    total_cost = fields.Float(string="Costo total")
    margin = fields.Float(string="Margen")
