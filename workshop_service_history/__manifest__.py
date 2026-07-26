{
    "name": "Workshop Service History",
    "summary": "Historical consultation of workshop service orders",
    "version": "18.0.1.0.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["workshop_service_order"],
    "data": [
        "security/ir.model.access.csv",
        "views/workshop_service_history_views.xml",
    ],
    "installable": True,
    "application": False,
}
