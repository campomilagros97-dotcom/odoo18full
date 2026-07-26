{
    'name': 'PoV Maquinas Fiscales SENIAT Venezuela',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    "author": "Andes Digital Systems/Jose Acosta",
    'summary': 'Integracion universal de impresoras fiscales según normativa SENIAT.',
    'depends': [
        'point_of_sale',
        'pos_igtf_venezuela', # <--- SOLUCONADO: Forzamos la compatibilidad con el módulo de IGTF
    ],
    'data': [
        'views/pos_config_views.xml',
        'views/pos_order_views.xml',
        'views/report_invoice_document.xml', 
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_venezuela_fiscal/static/src/js/payment_screen.js',
            'pos_venezuela_fiscal/static/src/xml/order_receipt.xml',
            'pos_venezuela_fiscal/static/src/xml/report_buttons.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
