{
    "name": "Stock Kardex",
    "summary": "Stock ledger (qty in, qty out, balance, cost) by location and period",
    "version": "18.0.1.0.0",
    "category": "Inventory",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_kardex_views.xml",
    ],
    "installable": True,
    "application": False,
}
