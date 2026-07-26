{
    "name": "Workshop Vehicle Profile",
    "summary": "Master data of customer motorcycles for workshop operations",
    "version": "18.0.1.1.0",
    "category": "Services/Workshop",
    "author": "Andes Digital Systems",
    "license": "LGPL-3",
    "depends": ["base"],
    "data": [
        "security/workshop_security.xml",
        "security/ir.model.access.csv",
        "views/workshop_vehicle_views.xml",
        "views/workshop_user_role_wizard_views.xml",
    ],
    "installable": True,
    "application": False,
}
