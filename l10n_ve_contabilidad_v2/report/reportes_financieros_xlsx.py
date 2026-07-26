# -*- coding: utf-8 -*-
from odoo import models, api

class ReportLibroVentasPdfShort(models.AbstractModel):
    _name = 'report.l10n_ve_contabilidad_v2.ventas_pdf_short'
    _description = 'Puente Seguro PDF Ventas'

    @api.model
    def _get_report_values(self, docids, data=None):
        return {
            'doc_ids': docids,
            'doc_model': 'account.move',
            'docs': self.env['account.move'].browse(docids),
            'res_company': self.env.company,
        }

class ReportLibroComprasPdfShort(models.AbstractModel):
    _name = 'report.l10n_ve_contabilidad_v2.compras_pdf_short'
    _description = 'Puente Seguro PDF Compras'

    @api.model
    def _get_report_values(self, docids, data=None):
        return {
            'doc_ids': docids,
            'doc_model': 'account.move',
            'docs': self.env['account.move'].browse(docids),
            'res_company': self.env.company,
        }

# =========================================================================
# 2. REPORTES DE CUENTAS POR COBRAR Y CUENTAS POR PAGAR (EXCEL)
# =========================================================================

class ReportCuentasPorCobrarXlsx(models.AbstractModel):
    _name = 'report.l10n_ve_cxc_excel'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Reporte Excel de Cuentas por Cobrar'

    def generate_xlsx_report(self, workbook, data, wizards):
        for wizard in wizards:
            sheet = workbook.add_worksheet('Cuentas por Cobrar')
            bold = workbook.add_format({'bold': True})
            currency = workbook.add_format({'num_format': '#,##0.00'})
            
            sheet.write(1, 1, "REPORTE DE CUENTAS POR COBRAR (CLIENTES)", bold)
            sheet.write(3, 1, "Factura", bold)
            sheet.write(3, 2, "Cliente", bold)
            sheet.write(3, 3, "Fecha", bold)
            sheet.write(3, 4, "Monto Original", bold)
            sheet.write(3, 5, "Saldo Pendiente", bold)

            records = self.env['account.move'].browse(data.get('ids', []))
            row = 4
            for move in records:
                if move.payment_state in ['not_paid', 'partial']:
                    sheet.write(row, 1, move.name)
                    sheet.write(row, 2, move.partner_id.name)
                    sheet.write(row, 3, str(move.invoice_date))
                    sheet.write(row, 4, move.amount_total, currency)
                    sheet.write(row, 5, move.amount_residual, currency)
                    row += 1

class ReportCuentasPorPagarXlsx(models.AbstractModel):
    _name = 'report.l10n_ve_cxp_excel'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Reporte Excel de Cuentas por Pagar'

    def generate_xlsx_report(self, workbook, data, wizards):
        for wizard in wizards:
            sheet = workbook.add_worksheet('Cuentas por Pagar')
            bold = workbook.add_format({'bold': True})
            currency = workbook.add_format({'num_format': '#,##0.00'})
            
            sheet.write(1, 1, "REPORTE DE CUENTAS POR PAGAR (PROVEEDORES)", bold)
            sheet.write(3, 1, "Factura / Control", bold)
            sheet.write(3, 2, "Proveedor", bold)
            sheet.write(3, 3, "Fecha", bold)
            sheet.write(3, 4, "Monto Original", bold)
            sheet.write(3, 5, "Saldo Pendiente", bold)

            records = self.env['account.move'].browse(data.get('ids', []))
            row = 4
            for move in records:
                if move.payment_state in ['not_paid', 'partial']:
                    sheet.write(row, 1, move.name or move.ref)
                    sheet.write(row, 2, move.partner_id.name)
                    sheet.write(row, 3, str(move.invoice_date))
                    sheet.write(row, 4, move.amount_total, currency)
                    sheet.write(row, 5, move.amount_residual, currency)
                    row += 1
# =========================================================================
# 3. REPORTES FINANCIEROS (EXCEL)
# =========================================================================

class ReportGananciasPerdidasXlsx(models.AbstractModel):
    _name = 'report.l10n_ve_ganancias_perdidas_excel'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Reporte Excel de Ganancias y Pérdidas'

    def generate_xlsx_report(self, workbook, data, wizards):
        for wizard in wizards:
            sheet = workbook.add_worksheet('Ganancias y Pérdidas')
            
            title_style = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
            header_style = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3', 'border': 1})
            bold_style = workbook.add_format({'bold': True})
            currency_style = workbook.add_format({'num_format': '#,##0.00'})
            bold_currency_style = workbook.add_format({'bold': True, 'num_format': '#,##0.00'})

            fecha_desde = wizard.date_from or data.get('date_from')
            fecha_hasta = wizard.date_to or data.get('date_to')
            company_id = wizard.company_id.id or data.get('company_id')

            sheet.write(1, 1, "ESTADO DE GANANCIAS Y PÉRDIDAS", title_style)
            sheet.write(2, 1, f"Período: {fecha_desde} al {fecha_hasta}", bold_style)
            
            sheet.write(4, 1, "Código Cuenta", header_style)
            sheet.write(4, 2, "Descripción", header_style)
            sheet.write(4, 3, "Monto", header_style)

            dom_base = [
                ('date', '>=', fecha_desde),
                ('date', '<=', fecha_hasta),
                ('parent_state', '=', 'posted'),
                ('company_id', '=', company_id)
            ]

            sheet.write(5, 1, "INGRESOS OPERACIONALES", bold_style)
            dom_ingresos = dom_base + [('account_id.account_type', 'in', ['income', 'income_other'])]
            lineas_ingresos = self.env['account.move.line'].search(dom_ingresos)
            
            cuentas_ingresos = lineas_ingresos.mapped('account_id')
            row = 6
            total_ingresos = 0
            
            for cuenta in cuentas_ingresos:
                saldo = sum(lineas_ingresos.filtered(lambda l: l.account_id == cuenta).mapped('balance')) * -1
                sheet.write(row, 1, cuenta.code)
                sheet.write(row, 2, cuenta.name)
                sheet.write(row, 3, saldo, currency_style)
                total_ingresos += saldo
                row += 1

            sheet.write(row, 2, "TOTAL INGRESOS", bold_style)
            sheet.write(row, 3, total_ingresos, bold_currency_style)
            
            row += 2
            sheet.write(row, 1, "COSTOS Y GASTOS", bold_style)
            row += 1
            
            dom_gastos = dom_base + [('account_id.account_type', 'in', ['expense', 'expense_depreciation', 'expense_direct_cost'])]
            lineas_gastos = self.env['account.move.line'].search(dom_gastos)
            
            cuentas_gastos = lineas_gastos.mapped('account_id')
            total_gastos = 0
            
            for cuenta in cuentas_gastos:
                saldo = sum(lineas_gastos.filtered(lambda l: l.account_id == cuenta).mapped('balance'))
                sheet.write(row, 1, cuenta.code)
                sheet.write(row, 2, cuenta.name)
                sheet.write(row, 3, saldo, currency_style)
                total_gastos += saldo
                row += 1

            sheet.write(row, 2, "TOTAL COSTOS Y GASTOS", bold_style)
            sheet.write(row, 3, total_gastos, bold_currency_style)
            
            row += 2
            utilidad_neta = total_ingresos - total_gastos
            sheet.write(row, 2, "UTILIDAD O PÉRDIDA NETA DEL EJERCICIO", header_style)
            sheet.write(row, 3, utilidad_neta, bold_currency_style)

class ReportBalanceComprobacionXlsx(models.AbstractModel):
    _name = 'report.l10n_ve_balance_excel'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Reporte Excel de Balance de Comprobación'

    def generate_xlsx_report(self, workbook, data, wizards):
        for wizard in wizards:
            sheet = workbook.add_worksheet('Balance de Comprobación')
            
            title_style = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
            header_style = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3', 'border': 1, 'align': 'center'})
            bold_style = workbook.add_format({'bold': True})
            currency_style = workbook.add_format({'num_format': '#,##0.00'})
            bold_currency_style = workbook.add_format({'bold': True, 'num_format': '#,##0.00'})

            fecha_desde = wizard.date_from or data.get('date_from')
            fecha_hasta = wizard.date_to or data.get('date_to')
            company_id = wizard.company_id.id or data.get('company_id')

            sheet.write(1, 1, "BALANCE DE COMPROBACIÓN INTERNO", title_style)
            sheet.write(2, 1, f"Período: {fecha_desde} al {fecha_hasta}", bold_style)
            
            sheet.write(4, 1, "Código Cuenta", header_style)
            sheet.write(4, 2, "Descripción de la Cuenta", header_style)
            sheet.write(4, 3, "Total Debe", header_style)
            sheet.write(4, 4, "Total Haber", header_style)
            sheet.write(4, 5, "Saldo Final", header_style)

            dom_balance = [
                ('date', '>=', fecha_desde),
                ('date', '<=', fecha_hasta),
                ('parent_state', '=', 'posted'),
                ('company_id', '=', company_id)
            ]
            lineas = self.env['account.move.line'].search(dom_balance)
            cuentas = lineas.mapped('account_id')

            row = 5
            total_debe_gen = 0
            total_haber_gen = 0

            for cuenta in cuentas:
                lineas_cuenta = lineas.filtered(lambda l: l.account_id == cuenta)
                debe = sum(lineas_cuenta.mapped('debit'))
                haber = sum(lineas_cuenta.mapped('credit'))
                saldo = debe - haber

                sheet.write(row, 1, cuenta.code)
                sheet.write(row, 2, cuenta.name)
                sheet.write(row, 3, debe, currency_style)
                sheet.write(row, 4, haber, currency_style)
                sheet.write(row, 5, saldo, currency_style)

                total_debe_gen += debe
                total_haber_gen += haber
                row += 1

            sheet.write(row, 2, "TOTALES GENERALES", bold_style)
            sheet.write(row, 3, total_debe_gen, bold_currency_style)
            sheet.write(row, 4, total_haber_gen, bold_currency_style)
            sheet.write(row, 5, total_debe_gen - total_haber_gen, bold_currency_style)
