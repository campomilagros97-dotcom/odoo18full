# -*- coding: utf-8 -*-
{
    'name': 'Localización Contable Fiscal Venezuela v2 (Elegante)',
    'version': '18.0.3.0',
    'category': 'Accounting/Localizations',
    'summary': 'Asistente de Inicialización Nacional, Diarios Bimonetarios y Control SENIAT',
    'author': 'Jose Acosta',
    'depends': ['account', 'report_xlsx'],
    'data': [
        # 1. Seguridad y Accesos Técnicos (Obligatorio primero)
        'security/ir.model.access.csv',
        'data/l10n_ve_security_data.xml',
        
        # 2. Secuencias del SENIAT (Talonario Formato Libre)
        'data/ir_sequence_data.xml',
                
        # 3. Vistas de Pantalla e Inyecciones de Campos
        'views/account_move_views.xml',
        'views/account_journal_views.xml',
        'views/account_move_print_button.xml',
        'views/account_move_fiscal_button.xml', 
        'views/account_payment_register_views.xml',
        'views/l10n_ve_initializer_views.xml',
        
        # 👇 COMPONENTES DE CONTROL DE REPORTES Y WIZARDS DEL SENIAT 👇
        'report/ir_actions_report.xml',
        'report/libro_ventas_pdf_template.xml',
        'report/libro_compras_pdf_template.xml',  # ← ¡INYECTADO AQUÍ! Tu archivo aparte de compras
        'wizard/reporte_contable_wizard_view.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
