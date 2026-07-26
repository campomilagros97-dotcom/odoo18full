{
    "name": "Moto Sign — Firma Digital de Taller",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Tools",
    "license": "LGPL-3",
    "depends": ["mail"],
    "data": [
        "security/moto_sign_security.xml",
        "security/ir.model.access.csv",
        "report/moto_sign_report.xml",
        "views/moto_sign_request_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "moto_sign/static/src/scss/moto_sign.scss",
            "moto_sign/static/src/js/signature_widget.js",
            "moto_sign/static/src/xml/signature_widget.xml",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
