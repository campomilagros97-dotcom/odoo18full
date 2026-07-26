{
    "name": "Workshop Labor",
    "summary": "Labor registration and workshop cost/profitability report",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["workshop_service_order", "workshop_parts_consumption"],
    "data": [
        "security/ir.model.access.csv",
        "security/workshop_rules.xml",
        "views/workshop_labor_views.xml",
        "views/workshop_profitability_views.xml",
    ],
    "installable": True,
    "application": False,
}
