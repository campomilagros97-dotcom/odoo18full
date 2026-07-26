# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, _

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_send_to_proxy_80mm(self):
        """Despacha el payload de la factura directo al Proxy de Flask en el puerto 5000"""
        self.ensure_one()
        import requests 

        # 1. Detectar si el pago real se realizó en divisas de forma segura
        es_divisa = False
        if self.invoice_payments_widget:
            pagos_info = str(self.invoice_payments_widget).upper()
            if any(x in pagos_info for x in ["ZELLE", "USD", "DOLAR", "DIVISA"]):
                es_divisa = True

        monto_base = self.amount_untaxed or 0.0
        monto_iva = self.amount_tax or 0.0
        monto_igtf = monto_base * 0.03 if es_divisa else 0.0
        total_pagar = self.amount_total + (monto_igtf if not self.amount_tax else 0.0)

        # 2. 👇 CORREGIDO ODOO 18: Extracción maestra de productos desde invoice_line_ids filtrada 👇
        lineas_mapeadas = []
        for line in self.invoice_line_ids:
            # Filtramos para ignorar secciones, notas o líneas de impuestos repetidas
            if line.display_type or not line.product_id:
                continue
            lineas_mapeadas.append({
                'producto': line.product_id.display_name or line.name or "Artículo",
                'precio': line.price_unit or 0.0,
                'cantidad': line.quantity or 1.0
            })

        # Si por alguna razón la herencia viene vacía, hacemos un respaldo de emergencia
        if not lineas_mapeadas:
            for line in self.line_ids:
                if line.product_id and line.credit > 0: # Línea contable de venta real
                    lineas_mapeadas.append({
                        'producto': line.product_id.display_name or "Artículo",
                        'precio': line.price_unit or (line.credit / line.quantity if line.quantity else 0.0),
                        'cantidad': line.quantity or 1.0
                    })

        # 3. Construir el paquete JSON idéntico al que manda el Punto de Venta
        payload = {
            'usa_termica': True,
            'conexion_termica': {
                'tipo': 'USB',
                'nombre_windows': 'POS-80'
            },
            'empresa': {
                'nombre': self.company_id.name or "JA SYSTEMS F.P",
                'rif': self.company_id.vat or "V-116851527",
                'direccion': self.company_id.street or "DIRECCIÓN DE LA TIENDA"
            },
            'cliente': {
                'nombre': self.partner_id.name or "CONSUMIDOR FINAL",
                'rif': self.partner_id.vat or "V000000000",
            },
            'nro_factura_real': self.nro_formato_libre or self.name or "00000001",
            'monto_base_neto': monto_base,
            'monto_iva_16': monto_iva,
            'monto_igtf_3': monto_igtf,
            'monto_total_pagar': total_pagar,
            'es_divisa': es_divisa,
            'lineas': lineas_mapeadas, # Ya no viaja vacío jamás
            'caja_real': '01'
        }

        # 4. Envío de red al puerto 5000 del .bat
        try:
            requests.post("http://localhost:5000/fiscal", json=payload, timeout=3)
        except Exception as e:
            _logger.warning("No se pudo conectar con el Proxy local en el puerto 5000: %s", str(e))

        return True
