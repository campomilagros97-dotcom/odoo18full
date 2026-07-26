{
    "name": "POS Barcode Auto Focus",
    "version": "18.0.1.0.0",
    "category": "Custom/Bridge",
    "license": "LGPL-3",
    "summary": "Foco persistente para lector de barras en POS",
    "depends": ["moto_barcode", "point_of_sale"],
    "author": "Andes Digital Systems",
    "data": [],
    "assets": {
        "point_of_sale._assets_pos": [
            "moto_barcode_pos/static/src/xml/pos_barcode_focus.xml",
            "moto_barcode_pos/static/src/js/pos_barcode_focus.js",
        ],
    },
    "installable": True,
    "auto_install": True,
}
