{
    "name": "Moto Barcode Integration",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Custom",
    "license": "LGPL-3",
    "depends": [
        "base",
        "product",
        "sale",
        "account",
        #"moto_multicurrency",
        "point_of_sale"
    ],
    "data": [
        "security/ir.model.access.csv",
        "report/product_mass_label_report.xml",
        "views/product_template_views.xml",
        "views/price_consult_wizard_views.xml",
        "views/sale_order_views.xml",
        "views/account_move_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "moto_barcode/static/src/js/barcode_focus.js",
            "moto_barcode/static/src/xml/barcode_focus.xml",
        ],
        "point_of_sale._assets_pos": [
            "moto_barcode/static/src/js/camera_scanner.js",
            "moto_barcode/static/src/xml/camera_scanner.xml",
            "moto_barcode/static/src/js/product_screen_patch.js",
            "moto_barcode/static/src/xml/product_screen_patch.xml",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
