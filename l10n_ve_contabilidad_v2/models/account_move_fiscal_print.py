# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, _

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_send_to_fiscal_printer(self):
        """Prepara las tramas de comandos fiscales y las despacha al puerto de la máquina fiscal"""
        self.ensure_one()
        import requests  # Importación interna para evitar pantallas en blanco

        # 1. Detectamos la moneda de pago de Odoo 18
        es_divisa = False
        if self.invoice_payments_widget:
            pagos_info = str(self.invoice_payments_widget).upper()
            if any(x in pagos_info for x in ["ZELLE", "USD", "DOLAR", "DIVISA"]):
                es_divisa = True

        monto_base = self.amount_untaxed or 0.0
        monto_iva = self.amount_tax or 0.0
        monto_igtf = monto_base * 0.03 if es_divisa else 0.0
        total_pagar = self.amount_total + (monto_igtf if not self.amount_tax else 0.0)

        # 2. Estructuramos los comandos puros del protocolo de impresión fiscal (SENIAT)
        # Python traducirá esto en comandos reales i01, i02, etc. en el archivo local
        lineas_fiscales = []
        for line in self.invoice_line_ids:
            if line.display_type:
                continue
            lineas_fiscales.append({
                'producto': line.product_id.display_name or line.name or "Articulo",
                'precio': line.price_unit or 0.0,
                'cantidad': line.quantity or 1.0,
                'tasa_iva': 16.00 if line.tax_ids else 0.00
            })

        payload_fiscal = {
            'usa_fiscal': True,
            'marca_impresora_fiscal': 'THE_FACTORY',  # Cambia según la marca (Aclas, Bixolon, etc.)
            'conexion_fiscal': {
                'tipo': 'SERIAL',
                'puerto_serial': 'COM1'  # Tu puerto COM físico real de la máquina
            },
            'cliente': {
                'nombre': self.partner_id.name or "CONSUMIDOR FINAL",
                'rif': self.partner_id.vat or "V000000000",
                'direccion': self.partner_id.street or "BARCELONA"
            },
            'monto_base_neto': monto_base,
            'monto_iva_16': monto_iva,
            'monto_igtf_3': monto_igtf,
            'monto_total_pagar': total_pagar,
            'es_divisa': es_divisa,
            'lineas': lineas_fiscales
        }

        # 3. Disparar orden asíncrona hacia el Proxy de Python
        try:
            requests.post("http://localhost:5000/fiscal", json=payload_fiscal, timeout=5)
        except Exception as e:
            _logger.warning("No se pudo enviar la orden a la impresora fiscal física: %s", str(e))

        return True
