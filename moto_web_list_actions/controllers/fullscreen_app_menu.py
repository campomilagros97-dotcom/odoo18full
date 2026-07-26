# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class FullscreenAppMenuController(http.Controller):
    @http.route(
        "/moto_web_list_actions/fullscreen_app_menu_enabled",
        type="json",
        auth="user",
    )
    def fullscreen_app_menu_enabled(self):
        enabled = request.env["ir.config_parameter"].sudo().get_param(
            "moto_web_list_actions.enable_fullscreen_app_menu",
            default="False",
        )
        return {"enabled": str(enabled).lower() in ("1", "true", "yes", "on")}
