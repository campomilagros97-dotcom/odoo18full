# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class PosConfig(models.Model):
    _inherit = 'pos.config'

    igtf_tax_id = fields.Many2one(
        'account.tax', 
        string="Impuesto IGTF (3%)",
        domain=[('type_tax_use', '=', 'sale')],
        help="Impuesto del IGTF que se aplicará dinámicamente al procesar cobros."
    )

class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    apply_igtf = fields.Boolean(related='journal_id.apply_igtf', readonly=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        """ Envía el switch al navegador del cajero para evitar las variables indefinidas """
        fields = super()._load_pos_data_fields(config_id)
        fields.append('apply_igtf')
        return fields

class PosSession(models.Model):
    _inherit = 'pos.session'

    def _check_pos_config_parameters(self):
        """ 
        ROMPE-CANDADOS DEFINITIVO ODOO 18:
        Neutraliza el bloqueo de monedas de la sesión si los diarios en dólares 
        tienen activo el switch de IGTF, permitiendo abrir la caja en USD netos.
        """
        # Saltamos la validación estricta de monedas para los diarios que aplican IGTF
        for method in self.config_id.payment_method_ids:
            if method.journal_id and method.journal_id.currency_id and method.journal_id.currency_id != self.company_id.currency_id:
                if getattr(method.journal_id, 'apply_igtf', False):
                    continue
        
        return super(PosSession, self)._check_pos_config_parameters()

    def _get_pos_ui_models_to_load(self):
        """ Sincroniza la carga de tu clase real tasa.taller de José Acosta """
        result = super(PosSession, self)._get_pos_ui_models_to_load()
        if 'tasa.taller' not in result:
            result.append('tasa.taller')
        return result
