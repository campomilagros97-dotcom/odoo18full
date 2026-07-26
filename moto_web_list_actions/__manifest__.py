{
    "name": "List: imprimir en menú de acciones",
    "summary": "Menú de acciones en lista: exportar e imprimir selección o dominio a PDF.",
    "version": "18.0.1.1.0",
    "category": "Hidden",
    "license": "LGPL-3",
    "depends": ["web", "base_setup"],
    "data": [
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "moto_web_list_actions/static/src/js/list_controller_pdf.js",
            "moto_web_list_actions/static/src/xml/list_view_actions_print.xml",
            "moto_web_list_actions/static/src/js/fullscreen_app_menu.js",
            "moto_web_list_actions/static/src/xml/fullscreen_app_menu.xml",
            "moto_web_list_actions/static/src/scss/fullscreen_app_menu.scss",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": True,
}
