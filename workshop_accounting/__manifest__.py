{
    "name": "Workshop Accounting Bridge",
    "summary": "Bridge workshop orders with sales, purchases, AR and AP flows",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["account", "sale", "purchase", "workshop_labor"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
        "views/purchase_order_views.xml",
        "views/workshop_service_order_views.xml",
        "wizard/workshop_create_sale_order_wizard_views.xml",
    ],
    "installable": True,
    "application": False,
}
