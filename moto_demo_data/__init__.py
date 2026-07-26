from odoo import api, SUPERUSER_ID
from . import wizard
import logging

_logger = logging.getLogger(__name__)

def pre_init_hook(cr_or_env):
    """
    Motor de inicializacion de datos maestros (Venezuela).
    Maneja la inicializacion imperativa de monedas base.
    """
    if hasattr(cr_or_env, 'cr'):
        env = cr_or_env
    else:
        env = api.Environment(cr_or_env, SUPERUSER_ID, {})
    
    _logger.info("Iniciando Pre-Init Hook: Sincronizacion de monedas...")

    # 1. Vincular Monedas
    for code, xid in [('USD', 'base.USD'), ('VES', 'base.VES')]:
        currency = env['res.currency'].with_context(active_test=False).search([('name', '=', code)], limit=1)
        if currency:
            _sync_single_record(env, 'res.currency', currency.id, xid)
            if not currency.active: currency.write({'active': True})

def _sync_single_record(env, model_name, res_id, xml_id):
    IMD = env['ir.model.data']
    module, name = xml_id.split('.')
    existing = IMD.search([('model', '=', model_name), ('res_id', '=', res_id), ('module', '=', module), ('name', '=', name)])
    if not existing:
        IMD.create({'module': module, 'name': name, 'model': model_name, 'res_id': res_id, 'noupdate': True})

def uninstall_hook(env):
    # Lógica de limpieza...
    pass

def post_init_hook(cr_or_env):
    """
    Configura la moneda VES y los impuestos venezolanos por defecto en la compañía
    solo si no se ha configurado antes.
    """
    if hasattr(cr_or_env, 'cr'):
        env = cr_or_env
    else:
        from odoo import api, SUPERUSER_ID
        env = api.Environment(cr_or_env, SUPERUSER_ID, {})

    _logger.info("Iniciando Post-Init Hook: Configuración de Moneda e Impuestos base...")

    company = env.company
    ves_currency = env.ref('base.VES', raise_if_not_found=False)
    tax_sale = env.ref('moto_demo_data.tax_iva_16_sale', raise_if_not_found=False)
    tax_purchase = env.ref('moto_demo_data.tax_iva_16_purchase', raise_if_not_found=False)

    # Verificamos si ya está hecho para no sobreescribir si el usuario lo cambió
    if ves_currency and company.currency_id.id != ves_currency.id:
        # Nota: cambiar la moneda base de una compañía que ya tiene asientos contables
        # arrojará error en Odoo. Por eso esto se hace al inicio en entornos limpios.
        try:
            company.write({'currency_id': ves_currency.id})
            _logger.info("Compañía configurada con moneda VES.")
        except Exception as e:
            _logger.warning("No se pudo cambiar la moneda de la compañía (quizás ya hay asientos): %s", e)

    if tax_sale and company.account_sale_tax_id.id != tax_sale.id:
        company.write({'account_sale_tax_id': tax_sale.id})
        _logger.info("Impuesto de venta por defecto configurado a IVA 16%%.")

    if tax_purchase and company.account_purchase_tax_id.id != tax_purchase.id:
        company.write({'account_purchase_tax_id': tax_purchase.id})
        _logger.info("Impuesto de compra por defecto configurado a IVA 16%%.")

    # 1. Configuración de Cuentas por Defecto para Diferencia en Cambio y Transferencias
    acc_diff_pos = env.ref('moto_demo_data.account_puc_420102', raise_if_not_found=False)
    acc_diff_neg = env.ref('moto_demo_data.account_puc_620102', raise_if_not_found=False)
    acc_transfer = env.ref('moto_demo_data.account_puc_110203', raise_if_not_found=False) # Usando Bancos Internacionales como puente por defecto si no hay otra
    
    company_vals = {}
    if acc_diff_pos and not company.income_currency_exchange_account_id:
        company_vals['income_currency_exchange_account_id'] = acc_diff_pos.id
    if acc_diff_neg and not company.expense_currency_exchange_account_id:
        company_vals['expense_currency_exchange_account_id'] = acc_diff_neg.id
    if acc_transfer and not company.transfer_account_id:
        company_vals['transfer_account_id'] = acc_transfer.id

    if company_vals:
        company.write(company_vals)
        _logger.info("Cuentas de diferencia en cambio y transferencia configuradas en la compañía.")

    # 2. Configuración de Cuentas de Ingreso y Gasto en Categorías de Producto
    acc_income = env.ref('moto_demo_data.account_puc_410101', raise_if_not_found=False)
    acc_expense = env.ref('moto_demo_data.account_puc_510101', raise_if_not_found=False)
    categories = env['product.category'].search([])
    
    updated_categs = 0
    for categ in categories:
        categ_vals = {}
        if acc_income and not categ.property_account_income_categ_id:
            categ_vals['property_account_income_categ_id'] = acc_income.id
        if acc_expense and not categ.property_account_expense_categ_id:
            categ_vals['property_account_expense_categ_id'] = acc_expense.id
        if categ_vals:
            categ.write(categ_vals)
            updated_categs += 1
            
    if updated_categs:
        _logger.info("Se configuraron cuentas de Ingreso y Gasto por defecto en %s categorías de producto.", updated_categs)

    # 3. Configuración Global de Cuentas por Cobrar y por Pagar (ir.default)
    acc_receivable = env.ref('moto_demo_data.account_puc_110301', raise_if_not_found=False)
    acc_payable = env.ref('moto_demo_data.account_puc_210101', raise_if_not_found=False)
    
    if acc_receivable:
        current_rec = env['ir.default']._get('res.partner', 'property_account_receivable_id', company_id=company.id)
        if not current_rec:
            env['ir.default'].set('res.partner', 'property_account_receivable_id', acc_receivable.id, company_id=company.id)
            _logger.info("Propiedad global de Cuenta por Cobrar configurada.")

    if acc_payable:
        current_pay = env['ir.default']._get('res.partner', 'property_account_payable_id', company_id=company.id)
        if not current_pay:
            env['ir.default'].set('res.partner', 'property_account_payable_id', acc_payable.id, company_id=company.id)
            _logger.info("Propiedad global de Cuenta por Pagar configurada.")

