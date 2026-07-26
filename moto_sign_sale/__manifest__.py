{
    "name": "Moto Sign - Integración con Ventas",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Sales",
    "license": "LGPL-3",
    "summary": "Integra firmas digitales (Moto Sign) con presupuestos y órdenes de venta.",
    "depends": ["sale", "moto_sign"],
    "data": [
        "views/sale_order_views.xml",
        "views/moto_sign_sale_menus.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
