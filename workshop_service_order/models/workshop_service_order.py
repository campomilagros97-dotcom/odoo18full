from odoo import api, fields, models
from odoo.exceptions import UserError


class WorkshopServiceOrder(models.Model):
    _name = "workshop.service.order"
    _description = "Orden de servicio de taller"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "checkin_datetime desc, id desc"

    name = fields.Char(
        string="Referencia de orden",
        required=True,
        copy=False,
        default=lambda self: self.env._("Nuevo"),
        tracking=True,
    )
    vehicle_id = fields.Many2one(
        "workshop.vehicle", string="Vehículo", required=True, tracking=True
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Cliente",
        related="vehicle_id.partner_id",
        store=True,
        readonly=True,
    )
    checkin_datetime = fields.Datetime(
        string="Fecha/hora de ingreso",
        required=True, default=lambda self: fields.Datetime.now(), tracking=True
    )
    diagnosis = fields.Text(string="Diagnóstico")
    notes = fields.Text(string="Notas")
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
        default="draft",
        required=True,
        tracking=True,
    )
    task_ids = fields.One2many("workshop.service.task", "order_id", string="Tareas")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", self.env._("Nuevo")) == self.env._("Nuevo"):
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("workshop.service.order")
                    or self.env._("Nuevo")
                )
        return super().create(vals_list)

    def _ensure_editable(self):
        blocked = self.filtered(lambda order: order.state == "cancelled")
        if blocked:
            raise UserError(self.env._("Las órdenes de servicio canceladas no se pueden modificar."))

    def write(self, vals):
        if any(key in vals for key in ("vehicle_id", "checkin_datetime", "diagnosis", "task_ids")):
            self._ensure_editable()
        return super().write(vals)

    def action_receive(self):
        self.write({"state": "received"})

    def action_diagnose(self):
        self.write({"state": "diagnosed"})

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_mark_done(self):
        self.write({"state": "done"})

    def action_deliver(self):
        self.write({"state": "delivered"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})


class WorkshopServiceTask(models.Model):
    _name = "workshop.service.task"
    _description = "Tarea de servicio de taller"
    _order = "id"

    order_id = fields.Many2one(
        "workshop.service.order", required=True, ondelete="cascade", index=True
    )
    description = fields.Char(string="Descripción", required=True)
    mechanic_id = fields.Many2one("res.users", string="Mecánico")
    estimated_hours = fields.Float(string="Horas estimadas", default=1.0)
    spent_hours = fields.Float(string="Horas invertidas")
    state = fields.Selection(
        [("todo", "Por hacer"), ("done", "Hecho"), ("cancelled", "Cancelado")],
        string="Estado",
        default="todo",
        required=True,
    )

    @api.constrains("spent_hours")
    def _check_spent_hours(self):
        for task in self:
            if task.spent_hours < 0:
                raise UserError(self.env._("Las horas invertidas deben ser positivas."))
