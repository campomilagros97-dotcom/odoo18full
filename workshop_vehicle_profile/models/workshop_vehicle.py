from odoo import api, fields, models


class WorkshopVehicle(models.Model):
    _name = "workshop.vehicle"
    _description = "Vehículo de taller"
    _order = "plate, id"
    _rec_name = "plate"

    plate = fields.Char(string="Placa", required=True)
    internal_code = fields.Char(string="Código interno", required=True)
    partner_id = fields.Many2one("res.partner", string="Cliente", required=True)
    brand = fields.Char(string="Marca", required=True)
    model = fields.Char(string="Modelo", required=True)
    year = fields.Integer(string="Año")
    note = fields.Text(string="Notas")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )

    _sql_constraints = [
        ("workshop_vehicle_plate_unique", "unique(plate)", "La placa debe ser única."),
        (
            "workshop_vehicle_internal_code_unique",
            "unique(internal_code)",
            "El código interno debe ser único.",
        ),
    ]

    def _get_vehicle_display_name(self):
        self.ensure_one()
        return self.plate or self.internal_code or str(self.id)

    @api.depends("plate", "brand", "model", "internal_code")
    def _compute_display_name(self):
        for vehicle in self:
            vehicle.display_name = vehicle._get_vehicle_display_name()

    def name_get(self):
        return [(vehicle.id, vehicle._get_vehicle_display_name()) for vehicle in self]
