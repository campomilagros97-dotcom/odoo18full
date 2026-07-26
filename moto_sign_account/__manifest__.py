{
    "name": "Moto Sign - Integración con Facturación",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Accounting",
    "license": "LGPL-3",
    "summary": "Integra firmas digitales (Moto Sign) con facturas de clientes.",
    "depends": ["account", "moto_sign"],
    "data": [
        "security/moto_sign_account_security.xml",
        "views/account_move_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
