# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PosConfig(models.Model):
    _inherit = 'pos.config'

    # Campos computados que leerán tus parámetros exactos del sistema
    tasa_bcv_real = fields.Float(string="Tasa BCV Real POS", compute="_compute_tasas_sistema")
    tasa_binance_real = fields.Float(string="Tasa Binance Real POS", compute="_compute_tasas_sistema")

    def _compute_tasas_sistema(self):
        for config in self:
            # Tu lógica exacta de extracción usando tu prefijo técnico
            param_bcv = config.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = config.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            
            # Asignamos los valores reales o tus respaldos del código
            config.tasa_bcv_real = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 50.12
            config.tasa_binance_real = float(param_binance) if param_binance and float(param_binance) > 0 else 51.50

class PosSession(models.Model):
    _inherit = 'pos.session'

    def _pos_data_process(self, pos_data):
        """ Método de inyección seguro que no genera Error 500 """
        super()._pos_data_process(pos_data)
        
        # Si Odoo 18 ya empaquetó la configuración de la caja, le forzamos los datos leídos
        if 'pos.config' in pos_data and self.config_id:
            for config in pos_data['pos.config']:
                if config.get('id') == self.config_id.id:
                    config['tasa_bcv_real'] = self.config_id.tasa_bcv_real
                    config['tasa_binance_real'] = self.config_id.tasa_binance_real
