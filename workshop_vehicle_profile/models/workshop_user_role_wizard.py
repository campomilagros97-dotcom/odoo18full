# -*- coding: utf-8 -*-

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError


class WorkshopUserRoleWizard(models.TransientModel):
    _name = "workshop.user.role.wizard"
    _description = "Asignar rol de taller a usuarios"

    user_ids = fields.Many2many(
        "res.users",
        string="Usuarios",
        required=True,
        domain=[("share", "=", False)],
        help="Usuarios internos a los que se aplicarán los permisos de taller marcados abajo.",
    )
    group_manager = fields.Boolean(string="Gerente de taller")
    group_advisor = fields.Boolean(string="Asesor de taller")
    group_mechanic = fields.Boolean(string="Mecánico de taller")

    @api.model
    def _check_can_manage(self):
        user = self.env.user
        if user.has_group("base.group_erp_manager") or user.has_group(
            "workshop_vehicle_profile.group_workshop_manager"
        ):
            return
        raise AccessError(
            self.env._(
                "Solo un gerente de taller o un administrador con derechos de acceso "
                "puede asignar estos roles."
            )
        )

    def _workshop_group_refs(self):
        return {
            "manager": self.env.ref("workshop_vehicle_profile.group_workshop_manager"),
            "advisor": self.env.ref("workshop_vehicle_profile.group_workshop_advisor"),
            "mechanic": self.env.ref("workshop_vehicle_profile.group_workshop_mechanic"),
        }

    def action_apply(self):
        self._check_can_manage()
        self.ensure_one()
        refs = self._workshop_group_refs()
        wanted = []
        if self.group_manager:
            wanted.append(refs["manager"])
        if self.group_advisor:
            wanted.append(refs["advisor"])
        if self.group_mechanic:
            wanted.append(refs["mechanic"])

        for user in self.user_ids:
            if user.share:
                raise UserError(
                    self.env._(
                        "No se pueden asignar roles de taller a usuarios portal o públicos (%s).",
                        user.display_name,
                    )
                )
            group_commands = [Command.unlink(g.id) for g in refs.values()]
            for g in wanted:
                group_commands.append(Command.link(g.id))
            user.sudo().write({"groups_id": group_commands})

        return {"type": "ir.actions.act_window_close"}
