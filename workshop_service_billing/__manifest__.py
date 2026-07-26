{
    "name": "Workshop Service Billing",
    "summary": "Role-aware workshop operations with billing and payments from service orders",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": [
        "workshop_labor",
        "workshop_parts_consumption",
        "account",
        "sale_management",
    ],
    "data": [
        "data/workshop_service_billing_data.xml",
        "views/workshop_service_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
