# -*- coding: utf-8 -*-
from odoo import models, fields, api
import requests
from bs4 import BeautifulSoup

class TasaTaller(models.Model):
    _name = 'tasa.taller'
    _description = 'Gestor de Tasas de Jose Acosta'

    name = fields.Char(string="Nombre", default="Tasas del Dia", required=True)
    tasa_bcv = fields.Float(string="Tasa BCV (USD/VES)", default=0.00)
    tasa_binance = fields.Float(string="Tasa Binance (USDT/VES)", default=0.00)
    
    afecta_facturacion = fields.Boolean(string="Afectar Facturacion", default=True)
    afecta_ventas = fields.Boolean(string="Afectar Ventas (Presupuestos)", default=True)
    afecta_compras = fields.Boolean(string="Afectar Compras", default=True)
    afecta_pos = fields.Boolean(string="Afectar Punto de Venta (POS)", default=True)

    def _get_bcv_rate(self):
        """ Tus raspadores web originales del modulo viejo """
        url = "https://www.bcv.org.ve/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        try:
            response = requests.get(url, headers=headers, verify=False, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                dolar_container = soup.find('div', id='dolar')
                if dolar_container:
                    tasa_texto = dolar_container.find('strong').text.strip()
                    tasa_texto = tasa_texto.replace(',', '.')
                    return float(tasa_texto)
            return 0.0
        except Exception:
            return 0.0

    def _get_binance_p2p_rate(self):
        """ Tus raspadores web originales del modulo viejo """
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        payload = {
            "asset": "USDT",
            "fiat": "VES",
            "merchantCheck": False,
            "page": 1,
            "payTypes": [],
            "publisherType": None,
            "rows": 3,
            "tradeType": "BUY"
        }
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            if response.status_code == 200:
                json_data = response.json()
                if json_data.get('data') and len(json_data['data']) > 0:
                    primer_anuncio = json_data['data'][0]
                    tasa_comercial = primer_anuncio['adv']['price']
                    return float(tasa_comercial)
            return 0.0
        except Exception:
            return 0.0

    @api.model
    def default_get(self, fields_list):
        """ OBLIGA A ODOO A CARGAR LAS ÚLTIMAS TASAS GUARDADAS AL ABRIR LA PANTALLA """
        res = super(TasaTaller, self).default_get(fields_list)
        
        # Vamos a la gaveta global del sistema a buscar lo que guardó el botón morado
        param_bcv = self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
        param_binance = self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
        
        # Si la gaveta tiene números de internet, los inyecta en las casillas del XML en Chrome
        if param_bcv:
            res['tasa_bcv'] = float(param_bcv)
        if param_binance:
            res['tasa_binance'] = float(param_binance)
            
        return res

    def action_recalcular_tasas_taller(self):
        """ Dispara tus funciones web, escribe en pantalla e inyecta los valores en Odoo """
        self.ensure_one()
        
        # 1. Ejecutamos tus consultas web en tiempo real (Tus raspadores originales intactos)
        bcv_real = self._get_bcv_rate()
        binance_real = self._get_binance_p2p_rate()

        # 2. Si por temas de red local devuelven 0, mantenemos los ultimos del panel
        nueva_bcv = bcv_real if bcv_real > 0 else self.tasa_bcv
        nueva_binance = binance_real if binance_real > 0 else self.tasa_binance

        # 3. Escribimos los datos en el objeto actual
        valores = {
            'tasa_bcv': nueva_bcv,
            'tasa_binance': nueva_binance
        }
        self.write(valores)

        # [CORRECCIÓN COMPLETA ODOO 18]: Forzamos el asentamiento en disco sin vaciar la RAM
        self.flush_recordset(['tasa_bcv', 'tasa_binance'])

        # 4. Registramos los montos en los parametros de Odoo para que las demas pantallas los lean
        self.env['ir.config_parameter'].sudo().set_param('custom_multicurrency.tasa_bcv', str(nueva_bcv))
        self.env['ir.config_parameter'].sudo().set_param('custom_multicurrency.tasa_binance', str(nueva_binance))

        # 5. Notificación interactiva verde en Google Chrome y refresco automático de pantalla
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Gestor de Tasas',
                'message': f'Sincronización Exitosa: BCV ({nueva_bcv:.2f}) | Binance ({nueva_binance:.2f})',
                'sticky': False,
                'type': 'success',
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

# =========================================================================
# 4. PUNTO DE VENTA: CARGA DE PRECIOS EN DÓLARES EN LA MEMORIA DE LA PANTALLA
# =========================================================================
class PosSession(models.Model):
    _inherit = 'pos.session'

    def _loader_params_product_product(self):
        """ Envía la variable del precio en dólares real a la interfaz del cajero """
        result = super(PosSession, self)._loader_params_product_product()
        if 'search_params' in result and 'fields' in result['search_params']:
            # Metemos las variables contables directas para que las consuma OWL
            result['search_params']['fields'].append('precio_bcv_usd')
        return result

# =========================================================================
# 5. ASISTENTE DE PAGO: CÁLCULO DE IGTF (3%) EN VIVO SOBRE EL USD (BCV)
# =========================================================================
class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    @api.onchange('journal_id', 'amount')
    def _onchange_journal_id_igtf_multicurrency(self):
        """ 
        EL MOTOR DEL SIGLO XXI: Cuando se selecciona Zelle/Dólares, convierte 
        la factura de Bs a USD usando la tasa oficial de tu panel y calcula el 3%.
        """
        for wizard in self:
            if wizard.journal_id and wizard.journal_id.apply_igtf:
                # 1. Traemos la tasa BCV real que guardó tu botón morado en el sistema
                param_bcv = self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
                tasa_bcv = float(param_bcv) if param_bcv else 1.0

                # 2. Si la factura original está en Bs (moneda de la compañía)
                if wizard.currency_id == wizard.company_id.currency_id:
                    # Convertimos el importe a dólares reales para que no dé la alerta gris
                    if tasa_bcv > 1.0:
                        monto_en_usd = wizard.amount / tasa_bcv
                        # Calculamos el 3% de IGTF sobre los dólares
                        recargo_igtf_usd = monto_en_usd * 0.03
                        
                        # Setiamos el importe final a recibir en la divisa extranjera
                        wizard.amount = monto_en_usd + recargo_igtf_usd
                else:
                    # Si la factura ya venía en USD, solo le sumamos el 3% plano
                    wizard.amount = wizard.amount * 1.03
            else:
                # Si cambia a un diario normal en Bolívares, Odoo recalcula el monto base original
                wizard._compute_amount()
