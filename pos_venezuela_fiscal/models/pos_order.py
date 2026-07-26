# -*- coding: utf-8 -*-
from odoo import fields, models, api

class PosOrder(models.Model):
    _inherit = 'pos.order'

    # Campos de auditoría en el backend de Odoo
    fiscal_invoice_number = fields.Char(string="Factura Fiscal SENIAT", readonly=True, copy=False)
    printer_serial_number = fields.Char(string="Serial Impresora Fiscal", readonly=True, copy=False)
    monto_igtf_retenido = fields.Monetary(string="IGTF 3% Retenido", readonly=True, currency_field='currency_id')

    @api.model
    def _order_fields(self, ui_order):
        res = super(PosOrder, self)._order_fields(ui_order)
        res['fiscal_invoice_number'] = ui_order.get('fiscal_invoice_number', 'N/A')
        res['printer_serial_number'] = ui_order.get('printer_serial_number', 'N/A')
        
        # LÓGICA DE DETECCIÓN: Si el pago fue en divisas, calculamos y guardamos el 3% en la base de datos
        monto_total = ui_order.get('amount_total', 0)
        lineas_pago = ui_order.get('statement_ids', [])
        
        for pago in lineas_pago:
            # Detectamos si el método de pago usado fue divisas (Zelle / Dólares)
            if 'zelle' in str(pago).lower() or 'paypal' in str(pago).lower() or 'usd' in str(pago).lower():
                res['monto_igtf_retenido'] = monto_total * 0.03
                
        return res
