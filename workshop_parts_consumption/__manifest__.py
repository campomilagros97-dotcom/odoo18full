{
    "name": "Workshop Parts Consumption",
    "summary": "Consume spare parts from service orders with stock traceability",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["workshop_service_order", "stock", "sale_stock"],
    "data": [
        "security/ir.model.access.csv",
        "security/workshop_rules.xml",
        "views/res_config_settings_views.xml",
        "views/workshop_service_order_views.xml",
        "views/workshop_parts_consumption_views.xml",
    ],
    "installable": True,
    "application": False,
}
