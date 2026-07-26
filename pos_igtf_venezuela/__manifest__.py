# -*- coding: utf-8 -*-
{
    'name': 'Localización Fiscal Venezuela - Punto de Venta IGTF',
    'version': '18.0.1.0',
    'category': 'Point of Sale',
    'summary': 'Módulo independiente para inyección del IGTF (3%) en el POS',
    'author': 'JOSE ACOSTA',
    'depends': ['l10n_ve_contabilidad_v2', 'point_of_sale'],
    'data': [
        'views/pos_config_views.xml',
    ],
    # REGISTRO DE ASSETS ALINEADO MILIMÉTRICAMENTE A TU ÁRBOL DE CARPETAS REAL
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_igtf_venezuela/static/src/app/models/pos_order.js',
            'pos_igtf_venezuela/static/src/app/models/pos_store.js',
            'pos_igtf_venezuela/static/src/app/screens/payment_screen.js',
            'pos_igtf_venezuela/static/src/app/xml/pos_igtf.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
