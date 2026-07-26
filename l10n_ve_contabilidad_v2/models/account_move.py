# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    nro_control = fields.Char(string='Número de Control', copy=False, tracking=True, readonly=False, store=True)
    nro_formato_libre = fields.Char(string='Nro. Formato Libre', copy=False, tracking=True, readonly=False, store=True)
    fiscal_serial_machine = fields.Char(string='Serial Máquina Fiscal', copy=False, tracking=True, readonly=False, store=True)

    # Detecta el interruptor del panel en tiempo real en la factura de Odoo 18
    l10n_ve_metodo_emision = fields.Selection(
        related='company_id.l10n_ve_tipo_facturacion', 
        string='Método de Facturación Empresa', 
        store=True, 
        readonly=True
    )

    def action_post(self):
        """
        Sobreescribe la publicación de la factura en Odoo 18.
        Asigna los correlativos automáticos según tu panel visual de switches.
        """
        res = super(AccountMove, self).action_post()
        
        for move in self:
            if move.move_type == 'out_invoice':
                metodo = move.l10n_ve_metodo_emision or 'formato_libre'
                
                # CASO 1: Si en tu panel marcaste Formatos Libres / Talonario
                if metodo == 'formato_libre':
                    move.fiscal_serial_machine = False
                    
                    # Buscamos la secuencia real que el usuario enlazó en el Diario Contable
                    if not move.nro_formato_libre:
                        journal = move.journal_id
                        if journal and journal.is_formato_libre_journal and journal.sequence_formato_libre_id:
                            # Dispara el siguiente número correlativo del talonario físico (Ej: FL-00000001)
                            nuevo_correlativo = journal.sequence_formato_libre_id.next_by_id()
                            move.nro_formato_libre = nuevo_correlativo
                            move.nro_control = nuevo_correlativo
                        else:
                            # Respaldo dinámico secundario si el usuario no asoció un talonario al diario
                            partes = move.name.split('/') if move.name else []
                            consecutivo = partes[-1] if partes else "00000001"
                            move.nro_formato_libre = f"FL-{consecutivo}"
                            move.nro_control = consecutivo
                
                # CASO 2: Si en tu panel marcaste Máquina Fiscal Homologada
                elif metodo == 'maquina_fiscal':
                    move.nro_formato_libre = False
                    move.nro_control = "N/A"
                    
                    # 👇 BUSQUEDA DINÁMICA: Buscamos la configuración del PoV de esta empresa 👇
                    pos_config = self.env['pos.config'].search([('company_id', '=', move.company_id.id)], limit=1)
                    
                    if pos_config and pos_config.fiscal_serial and pos_config.fiscal_serial != "No Detectado":
                        # Si el botón azul del PoV detectó un serial real, lo inyectamos en la factura
                        move.fiscal_serial_machine = pos_config.fiscal_serial
                    else:
                        # Si no hay PoV o no ha detectado nada, usamos el de la empresa o el respaldo de fábrica
                        move.fiscal_serial_machine = move.company_id.l10n_ve_serial_fiscal_empresa or "AGM1100542"
        return res


# 👇 ¡NUEVA INYECCIÓN AQUÍ! Incorporamos la herencia del Diario Contable en el mismo archivo 👇
class AccountJournal(models.Model):
    _inherit = 'account.journal'

    # Campos requeridos para activar y almacenar las secuencias físicas del talonario de contingencia
    is_formato_libre_journal = fields.Boolean(string="Generar Número de Control", default=False)
    sequence_formato_libre_id = fields.Many2one('ir.sequence', string='Secuencia de Formato Libre', copy=False)


class ResCompany(models.Model):
    _inherit = 'res.company'

    l10n_ve_tipo_facturacion = fields.Selection([
        ('formato_libre', 'Formatos Libres / Talonario'),
        ('maquina_fiscal', 'Máquina Fiscal Homologada'),
        ('electronica', 'Factura Electrónica')
    ], string='Método de Facturación Legal', default='formato_libre')

    l10n_ve_tipo_contribuyente = fields.Selection([
        ('ordinario', 'Contribuyente Ordinario'),
        ('especial', 'Contribuyente Especial'),
        ('formal', 'Contribuyente Formal'),
        ('no_domiciliado', 'No Domiciliado')
    ], string='Tipo de Contribuyente', default='ordinario')

    l10n_ve_serial_fiscal_empresa = fields.Char(string='Serial de Máquina Fiscal (Empresa)', help="Ejemplo: STFA000001")

    # VARIABLES ESTÉTICAS COMPATIBLES CON TOGGLE NATIVO ODOO 18
    factura_libre_on = fields.Boolean(string="Formato Libre Activo", compute='_compute_tipo_facturacion_switches', inverse='_inverse_factura_libre_on')
    maquina_fiscal_on = fields.Boolean(string="Máquina Fiscal Activa", compute='_compute_tipo_facturacion_switches', inverse='_inverse_maquina_fiscal_on')
    electronica_on = fields.Boolean(string="Electrónica Activa", compute='_compute_tipo_facturacion_switches', inverse='_inverse_electronica_on')

    @api.depends('l10n_ve_tipo_facturacion')
    def _compute_tipo_facturacion_switches(self):
        """ Sincroniza los switches verdes basados en el estado actual de la empresa """
        for company in self:
            company.factura_libre_on = (company.l10n_ve_tipo_facturacion == 'formato_libre')
            company.maquina_fiscal_on = (company.l10n_ve_tipo_facturacion == 'maquina_fiscal')
            company.electronica_on = (company.l10n_ve_tipo_facturacion == 'electronica')

    def _inverse_factura_libre_on(self):
        for company in self:
            if company.factura_libre_on:
                company.l10n_ve_tipo_facturacion = 'formato_libre'

    def _inverse_maquina_fiscal_on(self):
        for company in self:
            if company.maquina_fiscal_on:
                company.l10n_ve_tipo_facturacion = 'maquina_fiscal'

    def _inverse_electronica_on(self):
        for company in self:
            if company.electronica_on:
                company.l10n_ve_tipo_facturacion = 'electronica'

    def action_open_localizacion_ve(self):
        self.ensure_one()
        return {
            'name': _('Configuración Localización Venezuela'),
            'type': 'ir.actions.act_window',
            'res_model': 'res.company',
            'view_mode': 'form',
            'res_id': self.id,
            'view_id': self.env.ref('l10n_ve_contabilidad_v2.view_company_form_l10n_ve_panel_form').id,
            'target': 'current',
        }

    def action_test_local_hardware(self):
        """Envía una trama de verificación al proxy para validar el estatus de la tiquera o máquina"""
        self.ensure_one()
        import requests

        url = "http://localhost:5000/fiscal"
        payload = {
            'ping_test': True,
            'marca': self.l10n_ve_tipo_facturacion
        }
        
        try:
            response = requests.post(url, json=payload, timeout=3)
            if response.status_code == 200:
                result = response.json()
                status_proxy = result.get("status", "")
                serial_detectado = result.get("serial_maquina")
                
                if status_proxy == "error" or not serial_detectado or serial_detectado == "No Detectado":
                    raise UserError("Modo Simulación Activo: El proxy responde pero no hay hardware físico real conectado.")
                
                self.l10n_ve_serial_fiscal_empresa = serial_detectado
            else:
                raise UserError("Error de Hardware: El servidor local de impresión respondió con un estado erróneo.")
        except requests.exceptions.RequestException:
            raise UserError("Conexión Fallida: No se pudo contactar al proxy local en el puerto 5000. Verifique el proceso .bat")


# 👇 INYECCIÓN CORRECTIVA: Campo falso para solventar el crash visual de entry_number en Odoo 18 👇
class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    entry_number = fields.Char(
        string='Número de Asiento (Legacy)', 
        compute='_compute_entry_number_legacy',
        store=False
    )

    @api.depends('move_id.name')
    def _compute_entry_number_legacy(self):
        """ Satisface la demanda de la vista heredada mapeando el nombre real del asiento """
        for line in self:
            line.entry_number = line.move_id.name or ''
