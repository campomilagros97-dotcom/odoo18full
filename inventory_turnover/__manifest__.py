{
    "name": "Inventory Turnover",
    "summary": "Sales quantity divided by average stock over a period (MVP)",
    "version": "18.0.1.0.0",
    "category": "Inventory",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["stock", "sale"],
    "data": [
        "security/ir.model.access.csv",
        "views/inventory_turnover_views.xml",
    ],
    "installable": True,
    "application": False,
}
