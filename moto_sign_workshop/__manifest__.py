{
    "name": "Sign — Workshop Bridge",
    "version": "18.0.1.0.1",
    "author": "Andes Digital Systems",
    "category": "Custom/Bridge",
    "license": "LGPL-3",
    "summary": "Integra firmas digitales en órdenes de servicio de taller",
    "depends": [
        "workshop_service_order",
        "moto_sign",
        "moto_multicurrency_workshop",
    ],
    "data": [
        "report/delivery_sheet_report.xml",
        "views/workshop_service_order_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "installable": True,
    "auto_install": True,
}
