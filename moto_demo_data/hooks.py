from odoo import api, SUPERUSER_ID

def pre_init_hook(env):
    """
    Este hook se ejecuta antes de cargar los datos del módulo.
    Busca registros existentes por nombre/código y les asigna el XML_ID
    para que Odoo los actualice en lugar de intentar crearlos y fallar por duplicados.
    """
    # 1. Vincular Diarios por Código
    journals_to_sync = {
        'CSHB': 'moto_demo_data.journal_cash_vef',
        'CSHD': 'moto_demo_data.journal_cash_usd',
        'BNK': 'moto_demo_data.journal_bank_national',
        'ZELLE': 'moto_demo_data.journal_bank_zelle',
        'POST': 'moto_demo_data.journal_pos_terminal',
        'PMOV': 'moto_demo_data.journal_pago_movil',
    }
    _sync_records(env, 'account.journal', 'code', journals_to_sync)

    # 2. Vincular Cuentas por Código
    accounts_to_sync = {
        '1.1.01.01': 'moto_demo_data.account_puc_110101',
        '1.1.01.03': 'moto_demo_data.account_puc_110103',
        '1.1.02.01': 'moto_demo_data.account_puc_110201',
        '1.1.02.02': 'moto_demo_data.account_puc_110202',
        '2.1.03.03': 'moto_demo_data.account_puc_210303',
    }
    _sync_records(env, 'account.account', 'code', accounts_to_sync)

def _sync_records(env, model_name, field_name, mapping):
    """Auxiliar para crear ir.model.data si el registro ya existe"""
    IMD = env['ir.model.data']
    for value, xml_id in mapping.items():
        module, name = xml_id.split('.')
        # Verificar si ya existe el registro por el campo único
        record = env[model_name].search([(field_name, '=', value)], limit=1)
        if record:
            # Verificar si ya tiene XML_ID
            existing_imd = IMD.search([
                ('model', '=', model_name),
                ('res_id', '=', record.id),
                ('module', '=', module),
                ('name', '=', name)
            ])
            if not existing_imd:
                # Crear la vinculación para que Odoo lo considere suyo
                IMD.create({
                    'module': module,
                    'name': name,
                    'model': model_name,
                    'res_id': record.id,
                    'noupdate': True,
                })
