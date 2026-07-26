# -*- coding: utf-8 -*-
from odoo import models, fields

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Declaramos el campo requerido por la vista XML del Punto de Venta
    age_partner_config_id = fields.Many2one(
        'res.partner', 
        string='Configuración de Edad de Contactos',
        config_parameter='l10n_ve_contabilidad_v2.age_partner_config_id'
    )
