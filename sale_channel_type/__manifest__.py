{
    "name": "Sale Channel Type",
    "summary": "Store vs workshop channel on sale orders and stock moves",
    "version": "18.0.1.0.0",
    "category": "Sales",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["sale_stock"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
        "views/stock_move_views.xml",
        "views/channel_profitability_views.xml",
    ],
    "installable": True,
    "application": False,
}
