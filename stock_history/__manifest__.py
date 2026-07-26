{
    "name": "Stock History",
    "summary": "On-hand quantity per product at a given date and location",
    "version": "18.0.1.0.0",
    "category": "Inventory",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_history_views.xml",
    ],
    "installable": True,
    "application": False,
}
