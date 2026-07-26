from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    enable_fullscreen_app_menu = fields.Boolean(
        string="Menú de aplicaciones en pantalla completa",
        config_parameter="moto_web_list_actions.enable_fullscreen_app_menu",
        default=False,
        help="Activa un lanzador de aplicaciones en overlay de pantalla completa.",
    )
