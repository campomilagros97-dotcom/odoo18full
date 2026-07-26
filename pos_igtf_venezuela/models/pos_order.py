# -*- coding: utf-8 -*-
from odoo import models, api, fields
import logging

_logger = logging.getLogger(__name__)

class PosOrder(models.Model):
    _inherit = 'pos.order'

    igtf_amount = fields.Monetary(string="Monto IGTF (3%)", help="Total percibido por concepto de IGTF en divisas.")

    @api.model
    def _process_order(self, order, existing_order):
        """ 
        INTERCEPTOR DE ÓRDENES ODOO 18 ORIGINAL:
        Inyecta la línea de servicio del 3% en Bolívares afectando la cuenta de pasivo 
        de tu balance real de 7 dígitos antes de mandar la orden a facturación.
        """
        if isinstance(order, dict):
            igtf_total = 0
            payments = order.get('payments', [])
            for p_vals in payments:
                p_data = p_vals if len(p_vals) > 2 else {}
                pm_id = p_data.get('payment_method_id')
                if pm_id:
                    pm = self.env['pos.payment.method'].browse(pm_id)
                    if pm.journal_id.apply_igtf:
                        pay_amount = p_data.get('amount', 0)
                        igtf_line_amount = pay_amount * 0.03
                        igtf_total += igtf_line_amount
                        p_data['igtf_amount'] = igtf_line_amount

            if igtf_total > 0:
                # Busca el producto o lo autogenera apuntando estrictamente al PUC 2.1.03.03 real de tu balance
                igtf_product = self.env['product.product'].search([('name', '=', 'Cargo IGTF 3%')], limit=1)
                igtf_account = self.env.company.igtf_account_id
                if not igtf_account:
                     igtf_account = self.env['account.account'].search([
                        ('code', '=like', '2.1.03.03%'),
                        ('company_ids', 'in', [self.env.company.id])
                    ], limit=1)

                if not igtf_product:
                    igtf_product = self.env['product.product'].create({
                        'name': 'Cargo IGTF 3%',
                        'type': 'service',
                        'available_in_pos': True,
                        'taxes_id': [(6, 0, [])],
                        'property_account_income_id': igtf_account.id if igtf_account else False,
                    })
                elif igtf_account and not igtf_product.property_account_income_id:
                    igtf_product.property_account_income_id = igtf_account.id

                order['lines'].append([0, 0, {
                    'product_id': igtf_product.id,
                    'qty': 1,
                    'price_unit': igtf_total,
                    'price_subtotal': igtf_total,
                    'price_subtotal_incl': igtf_total,
                    'name': 'Cargo IGTF 3% s/ Divisas',
                }])
                
                order['amount_total'] += igtf_total
                order['igtf_amount'] = igtf_total

        return super()._process_order(order, existing_order)

    def _export_for_ui(self, orderline):
        """ 
        EXCLUSIVO ODOO 18:
        Serializa el campo del IGTF contable y se lo entrega firmado a la ticketera 
        al momento de validar la orden, disolviendo el error de "undefined".
        """
        result = super()._export_for_ui(orderline)
        result['igtf_amount'] = self.igtf_amount
        return result


class PosPayment(models.Model):
    _inherit = 'pos.payment'

    igtf_amount = fields.Monetary(string="Monto IGTF (3%)")

    def _export_for_ui(self, paymentline):
        """ Envía el desglose de los montos de pago de IGTF firmados a la UI del ticket """
        result = super()._export_for_ui(paymentline)
        result['igtf_amount'] = self.igtf_amount
        return result
