{
    "name": "Barcode — Facturación bridge",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Custom/Bridge",
    "license": "LGPL-3",
    "summary": "Mueve el lector de precios a vista de factura",
    "depends": ["account", "moto_barcode"],
    "data": [
        "views/account_move_views.xml",
    ],
    "installable": True,
    "auto_install": True,
}
