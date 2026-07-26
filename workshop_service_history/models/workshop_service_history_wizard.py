from odoo import fields, models


class WorkshopServiceHistoryWizard(models.TransientModel):
    _name = "workshop.service.history.wizard"
    _description = "Asistente de historial de servicios"

    vehicle_id = fields.Many2one("workshop.vehicle", string="Vehículo")
    partner_id = fields.Many2one("res.partner", string="Cliente")
    date_from = fields.Date(string="Desde")
    date_to = fields.Date(string="Hasta")
    line_ids = fields.One2many(
        "workshop.service.history.line", "wizard_id", string="Historial"
    )

    def action_compute(self):
        self.ensure_one()
        self.line_ids.unlink()
        domain = [("state", "in", ("done", "delivered"))]
        if self.vehicle_id:
            domain.append(("vehicle_id", "=", self.vehicle_id.id))
        if self.partner_id:
            domain.append(("partner_id", "=", self.partner_id.id))
        if self.date_from:
            domain.append(("checkin_datetime", ">=", self.date_from))
        if self.date_to:
            domain.append(("checkin_datetime", "<=", self.date_to))

        orders = self.env["workshop.service.order"].search(
            domain, order="checkin_datetime desc"
        )
        line_model = self.env["workshop.service.history.line"]
        for order in orders:
            line_model.create(
                {
                    "wizard_id": self.id,
                    "order_id": order.id,
                    "vehicle_id": order.vehicle_id.id,
                    "partner_id": order.partner_id.id,
                    "checkin_datetime": order.checkin_datetime,
                    "diagnosis": order.diagnosis,
                    "state": order.state,
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Historial de servicio"),
            "res_model": "workshop.service.history.wizard",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }


class WorkshopServiceHistoryLine(models.TransientModel):
    _name = "workshop.service.history.line"
    _description = "Línea de historial de servicio"
    _order = "checkin_datetime desc, id desc"

    wizard_id = fields.Many2one(
        "workshop.service.history.wizard", required=True, ondelete="cascade"
    )
    order_id = fields.Many2one("workshop.service.order", string="Orden de servicio")
    vehicle_id = fields.Many2one("workshop.vehicle", string="Vehículo")
    partner_id = fields.Many2one("res.partner", string="Cliente")
    checkin_datetime = fields.Datetime(string="Fecha/hora de ingreso")
    diagnosis = fields.Text(string="Diagnóstico")
    state = fields.Selection(
        [
            ("draft", "Borrador"),
            ("received", "Recibido"),
            ("diagnosed", "Diagnosticado"),
            ("in_progress", "En progreso"),
            ("done", "Hecho"),
            ("delivered", "Entregado"),
            ("cancelled", "Cancelado"),
        ],
        string="Estado",
    )
