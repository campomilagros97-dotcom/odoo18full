{
    "name": "Workshop Service Order",
    "summary": "Workshop service orders and task lifecycle",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["workshop_vehicle_profile", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "security/workshop_rules.xml",
        "views/workshop_service_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
