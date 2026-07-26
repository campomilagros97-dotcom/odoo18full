# -*- coding: utf-8 -*-
import requests
from odoo import models, fields, api
from odoo.exceptions import UserError

class ResCurrency(models.Model):
    _inherit = 'res.currency'

    # Conservamos los campos booleanos del paso anterior
    affects_accounting = fields.Boolean(string='Contabilidad', default=True)
    affects_invoicing = fields.Boolean(string='Facturación', default=True)
    affects_sale = fields.Boolean(string='Ventas', default=False)
    affects_pos = fields.Boolean(string='Punto de Venta (POS)', default=False)
    
    audit_notes = fields.Text(string='Notas de Auditoría de Tasa')
    
    # Nuevo campo para identificar si es una criptomoneda de Binance
    is_binance_crypto = fields.Boolean(string='¿Es Crypto de Binance?', default=False)
    binance_symbol = fields.Char(string='Símbolo en Binance', help="Ejemplo: BTCUSDT, USDTARS, USDTEUR")

    def action_update_rate_from_binance(self):
        """ Método para conectarse a Binance y actualizar la tasa de la divisa actual """
        self.ensure_one()
        if not self.binance_symbol:
            raise UserError("Por favor, define el Símbolo en Binance (ej. BTCUSDT) antes de actualizar.")

        # URL de la API pública de Tickets de Binance (No requiere API Key para lectura de precios públicos)
        url = f"https://binance.com{self.binance_symbol.upper()}"
        
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                # Binance devuelve el precio puro (ej: {"symbol":"BTCUSDT","price":"64320.10"})
                binance_price = float(data.get('price', 0))
                
                if binance_price <= 0:
                    raise UserError("La API de Binance devolvió un precio menor o igual a cero.")

                # Odoo guarda las tasas como "Unidades de moneda extranjera por 1 unidad de la moneda de la compañía"
                # Ejemplo: Si la compañía es USD y la moneda es BTC, 1 USD = 0.000015 BTC. Osea: 1 / precio_binance
                # Si estás cotizando USDT contra tu moneda local (ej: USDTEUR), calcula según tu divisa base.
                
                # Para USDT puro si tu base es USD: la tasa suele ser muy cercana a 1.
                new_rate = 1.0 / binance_price if binance_price else 1.0

                # Creamos el registro en el histórico de tasas de Odoo
                self.env['res.currency.rate'].create({
                    'currency_id': self.id,
                    'rate': new_rate,
                    'name': fields.Date.context_today(self)
                })
                
                # Guardamos registro en las notas de auditoría
                self.audit_notes = f"Tasa actualizada automáticamente desde Binance API. Precio del par {self.binance_symbol}: {binance_price}."
            else:
                raise UserError(f"Error de Binance API (Código {response.status_code}): {response.text}")
                
        except requests.exceptions.RequestException as e:
            raise UserError(f"No se pudo conectar con Binance. Error: {str(e)}")
