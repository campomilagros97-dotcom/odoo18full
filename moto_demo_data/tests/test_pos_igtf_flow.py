# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged
from odoo import fields

@tagged('post_install', '-at_install')
class TestPosIgtfFlow(TransactionCase):

    def setUp(self):
        super(TestPosIgtfFlow, self).setUp()
        self.PosOrder = self.env['pos.order']
        self.partner = self.env.ref('moto_demo_data.partner_demo_2')
        self.product = self.env.ref('moto_demo_data.product_tire_pirelli_angel')
        
        # Crear Config de PoS si no existe
        self.pos_config = self.env['pos.config'].search([], limit=1)
        if not self.pos_config:
            self.pos_config = self.env['pos.config'].create({'name': 'Test Shop'})
        
        # Diarios y Métodos de Pago
        self.method_ves = self.env.ref('moto_demo_data.pos_method_cash_vef')
        self.method_usd = self.env.ref('moto_demo_data.pos_method_cash_usd')
        
        # Asegurar que el método USD use el diario correcto con IGTF
        self.method_usd.journal_id.write({'apply_igtf': True})

    def test_01_pos_ves_payment_no_igtf(self):
        """ Venta en VES no debe generar IGTF """
        self.pos_config.write({
            'currency_id': self.env.ref('base.VES').id,
            'payment_method_ids': [(6, 0, [self.method_ves.id])]
        })
        
        order_data = {
            'amount_total': self.product.list_price,
            'amount_paid': self.product.list_price,
            'amount_return': 0,
            'amount_tax': 0,
            'lines': [(0, 0, {
                'product_id': self.product.id,
                'price_unit': self.product.list_price,
                'qty': 1,
                'price_subtotal': self.product.list_price,
                'price_subtotal_incl': self.product.list_price,
                'full_product_name': self.product.name,
            })],
            'payment_ids': [(0, 0, {
                'name': fields.Datetime.now(),
                'payment_method_id': self.method_ves.id,
                'amount': self.product.list_price,
                'payment_date': fields.Datetime.now(),
            })],
            'name': "ORD/001",
            'partner_id': self.partner.id,
            'session_id': self.pos_config.current_session_id.id or self.env['pos.session'].create({'config_id': self.pos_config.id, 'user_id': self.env.user.id}).id,
        }
        
        order_id = self.env['pos.order']._process_order(order_data, False)
        order = self.PosOrder.browse(order_id)
        
        igtf_line = order.lines.filtered(lambda l: l.product_id.default_code == 'IGTF-CHARGE')
        self.assertFalse(igtf_line, "No debería haber cargo IGTF para pagos en VES")

    def test_02_pos_usd_payment_trigger_igtf(self):
        """ Venta en USD debe generar cargo IGTF 3% """
        self.pos_config.write({
            'currency_id': self.env.ref('base.USD').id,
            'payment_method_ids': [(6, 0, [self.method_usd.id])]
        })
        
        amount = 100.0 # 100 USD
        order_data = {
            'amount_total': amount,
            'amount_paid': amount,
            'amount_return': 0,
            'amount_tax': 0,
            'lines': [(0, 0, {
                'product_id': self.product.id,
                'price_unit': amount,
                'qty': 1,
                'price_subtotal': amount,
                'price_subtotal_incl': amount,
                'full_product_name': self.product.name,
            })],
            'payment_ids': [(0, 0, {
                'name': fields.Datetime.now(),
                'payment_method_id': self.method_usd.id,
                'amount': amount,
                'payment_date': fields.Datetime.now(),
            })],
            'name': "ORD/002",
            'partner_id': self.partner.id,
            'session_id': self.pos_config.current_session_id.id or self.env['pos.session'].create({'config_id': self.pos_config.id, 'user_id': self.env.user.id}).id,
        }
        
        order_id = self.env['pos.order']._process_order(order_data, False)
        order = self.PosOrder.browse(order_id)
        
        # Invalidar cache para asegurar que vemos la línea creada por el hook
        order.invalidate_recordset(['lines'])
        igtf_line = order.lines.filtered(lambda l: l.product_id.default_code == 'IGTF-CHARGE')
        self.assertTrue(igtf_line, "Debería haberse creado una línea de cargo IGTF")
        self.assertAlmostEqual(igtf_line.price_unit, amount * 0.03, places=2, msg="El monto del IGTF debe ser el 3% del pago en divisas")
