{
    "name": "Motor de Suscripciones SaaS",
    "version": "18.0.1.0.0",
    "author": "Andes Digital Systems",
    "category": "Sales/Subscriptions",
    "license": "LGPL-3",
    "depends": ["account", "sale", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/moto_subscription_plan_views.xml",
        "views/moto_subscription_views.xml",
        "views/moto_subscription_menus.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
}
