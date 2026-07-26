from odoo import models, fields, api, tools, _
import os
import logging

_logger = logging.getLogger(__name__)

class MotoMasterLoader(models.TransientModel):
    _name = 'moto.master.loader'
    _description = 'Asistente de Carga de Maestros Venezuela'

    load_accounts = fields.Boolean("Plan de Cuentas (PUC)", default=True)
    load_journals = fields.Boolean("Diarios y Bancos", default=True)
    load_taxes = fields.Boolean("Impuestos (IVA/IGTF)", default=True)
    load_fiscal_config = fields.Boolean("Unidad Tributaria y Cat. Fiscales", default=True)
    load_withholdings = fields.Boolean("Conceptos ISLR y Pos. Fiscales", default=True)
    load_partners = fields.Boolean("Clientes y Proveedores (Demo)", default=False)
    load_products = fields.Boolean("Catálogo de Productos (Demo)", default=False)

    def execute_load(self):
        """Ejecuta la carga de los archivos seleccionados manualmente"""
        self.ensure_one()
        base_path = "/mnt/extra-addons/moto_demo_data/data/"

        mappings = []
        
        # 1. Finanzas y Fiscal
        if self.load_accounts:
            mappings.extend(['account.account.csv', 'account_puc_ve.xml'])
        
        if self.load_journals:
            mappings.extend(['res.bank.csv', 'res.partner.bank.csv', 'account.journal.csv', 'pos.payment.method.csv'])
            
        if self.load_taxes:
            mappings.extend(['taxes_ve.xml', 'igtf_demo.xml'])
            
        if self.load_fiscal_config:
            mappings.extend(['account.ut.csv', 'account.fiscal.category.csv'])
            
        if self.load_withholdings:
            mappings.extend(['account.retention.islr.concept.csv', 'account.fiscal.position.csv', 'account.fiscal.position.tax.csv'])

        # 2. Datos Maestros y Sincronización
        if self.load_partners:
            mappings.extend(['res.partner.csv', 'bank_accounts_demo.xml'])
            
        if self.load_products:
            # Aquí incluimos los archivos de sincronización que antes fallaban
            mappings.extend(['product.category.csv', 'product.template.csv', 'pos.category.csv', 'demo_master_data.xml', 'external_refs_sync.xml', 'pos_config_demo.xml'])

        # 3. Transacciones (Solo si se cargó todo lo anterior)
        if self.load_products and self.load_partners:
            mappings.extend(['demo_transactions.xml'])

        # Ejecucion
        failed_files = []
        for filename in mappings:
            file_path = os.path.join(base_path, filename)
            if os.path.exists(file_path):
                # Sincronizar y desvincular temporalmente metodos de pago
                if filename == 'account.journal.csv':
                    try:
                        all_journals = self.env['account.journal'].with_context(active_test=False).search([('company_id', '=', self.env.company.id)])
                        all_puc_accounts = self.env['account.account'].with_context(active_test=False).search([('company_ids', 'in', self.env.company.id)])
                        puc_map = {acc.code.replace('.', ''): acc for acc in all_puc_accounts}
                        
                        # 1. Primero migramos los diarios para que usen las cuentas del PUC con puntos
                        for j in all_journals:
                            vals = {}
                            for field in ['default_account_id', 'suspense_account_id', 'profit_account_id', 'loss_account_id']:
                                acc = getattr(j, field, False)
                                if acc:
                                    current_code_clean = acc.code.replace('.', '')
                                    if current_code_clean in puc_map:
                                        target_acc = puc_map[current_code_clean]
                                        if acc.id != target_acc.id:
                                            _logger.info("CARGA MAESTRA: Actualizando campo %s en diario %s (%s) a cuenta PUC con puntos %s", field, j.name, j.code, target_acc.code)
                                            vals[field] = target_acc.id
                            if vals:
                                j.write(vals)

                        # 2. Ahora que los diarios ya no estan asociados a las cuentas sin puntos,
                        # procedemos a deprecar y renombrar las cuentas sin puntos de la base de datos de forma segura
                        dotless_accs = [acc for acc in all_puc_accounts if '.' not in acc.code and acc.code.isdigit() and not acc.deprecated]
                        for acc in dotless_accs:
                            try:
                                _logger.info("CARGA MAESTRA: Deprecando y liberando cuenta sin puntos %s (%s)", acc.name, acc.code)
                                acc.write({
                                    'deprecated': True,
                                    'code': acc.code + '.old.' + str(acc.id)
                                })
                                # Si tiene XML ID de moto_demo_data, lo removemos para evitar colisiones
                                imd = self.env['ir.model.data'].search([
                                    ('model', '=', 'account.account'),
                                    ('res_id', '=', acc.id)
                                ])
                                if imd:
                                    imd.unlink()
                            except Exception as write_err:
                                _logger.error("CARGA MAESTRA: Error al deprecar cuenta sin puntos %s: %s", acc.code, write_err)
                    except Exception as migrate_err:
                        _logger.warning("CARGA MAESTRA: Error al migrar cuentas de diarios y limpiar PUC sin puntos: %s", migrate_err)

                    try:
                        import csv
                        # 1. Vincular diarios existentes en DB por codigo a sus XML_IDs del CSV para evitar error de clave duplicada
                        csv_file_path = os.path.join(base_path, 'account.journal.csv')
                        if os.path.exists(csv_file_path):
                            with open(csv_file_path, mode='r', encoding='utf-8') as csv_f:
                                reader = csv.DictReader(csv_f)
                                IMD = self.env['ir.model.data']
                                for row in reader:
                                    xml_id = f"moto_demo_data.{row['id']}"
                                    code = row['code']
                                    existing_j = self.env['account.journal'].with_context(active_test=False).search([
                                        ('code', '=', code),
                                        ('company_id', '=', self.env.company.id)
                                    ], limit=1)
                                    if existing_j:
                                        if not existing_j.active:
                                            existing_j.active = True
                                        module, name = xml_id.split('.')
                                        existing_imd = IMD.search([
                                            ('model', '=', 'account.journal'),
                                            ('res_id', '=', existing_j.id),
                                            ('module', '=', module),
                                            ('name', '=', name)
                                        ])
                                        if not existing_imd:
                                            _logger.info("CARGA MAESTRA: Vinculando diario existente %s (%s) a XML_ID %s", existing_j.name, code, xml_id)
                                            IMD.create({
                                                'module': module,
                                                'name': name,
                                                'model': 'account.journal',
                                                'res_id': existing_j.id,
                                                'noupdate': True,
                                            })
                    except Exception as ex:
                        _logger.warning("CARGA MAESTRA: Error al vincular diarios existentes: %s", ex)

                    try:
                        linked_methods = self.env['pos.payment.method'].with_context(active_test=False).search([('journal_id', '!=', False)])
                        if linked_methods:
                            _logger.info("CARGA MAESTRA: Desvinculando temporalmente %s metodos de pago para actualizar diarios", len(linked_methods))
                            linked_methods.write({'journal_id': False})
                    except Exception as je:
                        _logger.warning("CARGA MAESTRA: Error al desvincular metodos de pago: %s", je)

                # Auto-cerrar sesiones POS abiertas con 0 ordenes antes de procesar metodos de pago
                if filename == 'pos.payment.method.csv':
                    try:
                        import csv
                        csv_file_path = os.path.join(base_path, 'pos.payment.method.csv')
                        if os.path.exists(csv_file_path):
                            with open(csv_file_path, mode='r', encoding='utf-8') as csv_f:
                                reader = csv.DictReader(csv_f)
                                IMD = self.env['ir.model.data']
                                for row in reader:
                                    xml_id = f"moto_demo_data.{row['id']}"
                                    name = row['name']
                                    existing_m = self.env['pos.payment.method'].with_context(active_test=False).search([
                                        ('name', '=', name),
                                        ('company_id', '=', self.env.company.id)
                                    ], limit=1)
                                    if existing_m:
                                        if not existing_m.active:
                                            existing_m.active = True
                                        module, xname = xml_id.split('.')
                                        existing_imd = IMD.search([
                                            ('model', '=', 'pos.payment.method'),
                                            ('res_id', '=', existing_m.id),
                                            ('module', '=', module),
                                            ('name', '=', xname)
                                        ])
                                        if not existing_imd:
                                            _logger.info("CARGA MAESTRA: Vinculando metodo de pago existente %s a XML_ID %s", existing_m.name, xml_id)
                                            IMD.create({
                                                'module': module,
                                                'name': xname,
                                                'model': 'pos.payment.method',
                                                'res_id': existing_m.id,
                                                'noupdate': True,
                                            })
                    except Exception as ex:
                        _logger.warning("CARGA MAESTRA: Error al vincular metodos de pago existentes: %s", ex)

                    try:
                        open_sessions = self.env['pos.session'].search([('state', '=', 'opened')])
                        for session in open_sessions:
                            if not session.order_ids:
                                _logger.info("CARGA MAESTRA: Cerrando sesion POS vacia %s para evitar bloqueo en Odoo 18", session.name)
                                session.action_pos_session_closing_control()
                    except Exception as se:
                        _logger.warning("CARGA MAESTRA: Error intentando cerrar sesion POS vacia: %s", se)

                _logger.info("CARGA MAESTRA: Procesando %s", filename)
                try:
                    with self.env.cr.savepoint():
                        tools.convert_file(self.env, 'moto_demo_data', 'data/' + filename, {}, mode='init', noupdate=True, kind='data')
                except Exception as e:
                    _logger.error("Error cargando %s: %s", filename, e)
                    failed_files.append(filename)

        if failed_files:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Proceso Parcial'),
                    'message': _('Se cargaron datos pero fallaron estos archivos: %s. Revisa el log.', ', '.join(failed_files)),
                    'type': 'warning',
                    'sticky': True,
                }
            }

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Proceso Completado'),
                'message': _('Todos los maestros y referencias han sido cargados exitosamente.'),
                'type': 'success',
                'sticky': False,
            }
        }
