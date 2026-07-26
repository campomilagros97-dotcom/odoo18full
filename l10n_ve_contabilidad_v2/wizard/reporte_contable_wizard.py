# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class ReporteContableVeWizard(models.TransientModel):
    _name = 'reporte.contable.ve.wizard'
    _description = 'Asistente de Reportes Venezolanos v4'

    date_from = fields.Date(string='Fecha Desde', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='Fecha Hasta', required=True, default=fields.Date.context_today)
    
    tipo_reporte = fields.Selection([
        ('libro_ventas', 'Libro de Ventas Fiscal (SENIAT)'),
        ('libro_compras', 'Libro de Compras Fiscal (SENIAT)'),
        ('cxc', 'Cuentas por Cobrar (Clientes)'),
        ('cxp', 'Cuentas por Pagar (Proveedores)'),
        ('balance_comprobacion', 'Balance de Comprobación Interno'),
        ('ganancias_perdidas', 'Estado de Ganancias y Pérdidas')
    ], string='Tipo de Reporte', required=True, default='libro_ventas')

    company_id = fields.Many2one('res.company', string='Empresa', required=True, default=lambda self: self.env.company)

    def action_exportar_excel(self):
        self.ensure_one()
        
        # 1. Filtros base del período y empresa
        domain = [
            ('state', '=', 'posted'),
            ('company_id', '=', self.company_id.id)
        ]
        
        domain.extend([
            '|',
            ('invoice_date', '>=', self.date_from), ('invoice_date', '<=', self.date_to),
            ('date', '>=', self.date_from), ('date', '<=', self.date_to)
        ])
        
        if self.tipo_reporte in ['libro_ventas', 'cxc']:
            domain.append(('move_type', 'in', ['out_invoice', 'out_refund']))
        elif self.tipo_reporte in ['libro_compras', 'cxp']:
            domain.append(('move_type', 'in', ['in_invoice', 'in_refund']))
            
        # 🔥 FIJADO: La variable se genera estrictamente ANTES de ser llamada por los retornos inferiores
        records = self.env['account.move'].search(domain, order='date asc, name asc')

        # Estructura plana estándar compatible con Odoo 18
        data = {
            'ids': records.ids,
            'date_from': str(self.date_from),
            'date_to': str(self.date_to),
            'tipo_reporte': self.tipo_reporte,
            'company_id': self.company_id.id,
        }

        # 2. Direccionamiento unificado pasando los argumentos correspondientes
        if self.tipo_reporte == 'libro_ventas':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_libro_ventas_pdf').with_context(date_from=str(self.date_from), date_to=str(self.date_to)).report_action(records, data=data)
        elif self.tipo_reporte == 'libro_compras':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_libro_compras_pdf').with_context(date_from=str(self.date_from), date_to=str(self.date_to)).report_action(records, data=data)
        elif self.tipo_reporte == 'cxc':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_cxc_xlsx').report_action(self, data=data)
        elif self.tipo_reporte == 'cxp':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_cxp_xlsx').report_action(self, data=data)
        elif self.tipo_reporte == 'balance_comprobacion':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_balance_xlsx').report_action(self, data=data)
        elif self.tipo_reporte == 'ganancias_perdidas':
            return self.env.ref('l10n_ve_contabilidad_v2.action_report_ganancias_perdidas_xlsx').report_action(self, data=data)

    def action_ver_vista_previa(self):
        self.ensure_one()
        
        domain = [
            ('state', '=', 'posted'),
            ('company_id', '=', self.company_id.id)
        ]
        
        domain.extend([
            '|',
            ('invoice_date', '>=', self.date_from), ('invoice_date', '<=', self.date_to),
            ('date', '>=', self.date_from), ('date', '<=', self.date_to)
        ])
        
        if self.tipo_reporte == 'libro_ventas':
            domain.append(('move_type', 'in', ['out_invoice', 'out_refund']))
            view_title = 'Vista Previa SENIAT: Ventas'
            view_id = self.env.ref('account.view_out_invoice_tree').id
        elif self.tipo_reporte == 'libro_compras':
            domain.append(('move_type', 'in', ['in_invoice', 'in_refund']))
            view_title = 'Vista Previa SENIAT: Compras'
            view_id = self.env.ref('account.view_in_invoice_bill_tree').id
        elif self.tipo_reporte == 'cxc':
            domain.extend([('move_type', 'in', ['out_invoice', 'out_refund']), ('payment_state', 'in', ['not_paid', 'partial'])])
            view_title = 'Vista Previa CxC: Saldos de Clientes'
            view_id = self.env.ref('account.view_out_invoice_tree').id
        elif self.tipo_reporte == 'cxp':
            domain.extend([('move_type', 'in', ['in_invoice', 'in_refund']), ('payment_state', 'in', ['not_paid', 'partial'])])
            view_title = 'Vista Previa CxP: Obligaciones con Proveedores'
            view_id = self.env.ref('account.view_in_invoice_bill_tree').id
        elif self.tipo_reporte in ['balance_comprobacion', 'ganancias_perdidas']:
            return {
                'name': 'Vista Previa Contable: Saldos de Cuentas' if self.tipo_reporte == 'balance_comprobacion' else 'Vista Previa Financiera: Ingresos y Egresos',
                'type': 'ir.actions.act_window',
                'res_model': 'account.move.line',
                'view_mode': 'list',
                'views': [[False, 'list']], 
                'domain': [
                    ('date', '>=', self.date_from), 
                    ('date', '<=', self.date_to), 
                    ('parent_state', '=', 'posted'),
                    ('company_id', '=', self.company_id.id)
                ] if self.tipo_reporte == 'balance_comprobacion' else [
                    ('date', '>=', self.date_from), 
                    ('date', '<=', self.date_to), 
                    ('parent_state', '=', 'posted'),
                    ('company_id', '=', self.company_id.id),
                    ('account_id.account_type', 'in', ['income', 'income_other', 'expense', 'expense_depreciation', 'expense_direct_cost'])
                ],
                'context': {
                    'create': False, 
                    'edit': False,
                    'expand': True
                },
                'target': 'current',
            }

        return {
            'name': view_title,
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'list',
            'views': [(view_id, 'list')],
            'domain': domain,
            'context': {'create': False, 'edit': False},
            'target': 'current',
        }

# 👇 EXTENSIÓN EXTRA DE SEGURIDAD PARA RESOLVER EL ERROR EN FACTURAS Y COMPRAS 👇
class AccountMove(models.Model):
    _inherit = 'account.move'

    entry_number = fields.Char(string='Número de Control / Entrada', default='')

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Declaramos el campo faltante para que la interfaz XML de los ajustes no colapse
    age_partner_config_id = fields.Many2one(
        'res.partner', 
        string='Configuración de Edad de Contactos (Seguridad)'
    )
