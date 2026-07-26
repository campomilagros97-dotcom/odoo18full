# -*- coding: utf-8 -*-
{
    'name': 'Multimoneda BCV y Binance',
    'version': '18.0.1.0.16',
    'author': 'POR JOSE ACOSTA',
    'category': 'Accounting',
    'summary': 'Gestion de tasas BCV/Binance y afectacion de modulos',
    'depends': ['account', 'sale_management', 'purchase', 'point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_config_settings_views.xml',
        'views/account_move_views.xml',
    ],
    # === ESTA ES LA RUTA EXACTA PARA TU CARPETA ===
    'assets': {
        'point_of_sale._assets_pos': [
            'custom_multicurrency/static/src/js/pos_store.js',
            'custom_multicurrency/static/src/xml/pos_receipt.xml', 
            'custom_multicurrency/static/src/xml/product_card.xml',
            'custom_multicurrency/static/src/js/pos_orderline.js',  
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}

