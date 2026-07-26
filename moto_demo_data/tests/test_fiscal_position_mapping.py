from odoo.tests import common, tagged
from odoo import fields

@tagged('post_install', '-at_install', 'fiscal_position')
class TestFiscalPositionMapping(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestFiscalPositionMapping, cls).setUpClass()
        # Asegurar que la compañía esté en Venezuela para que Odoo permita sus impuestos
        cls.env.company.write({
            'country_id': cls.env.ref('base.ve').id,
            'account_fiscal_country_id': cls.env.ref('base.ve').id,
        })
        # Referencias a maestros cargados por CSV
        cls.partner_exento = cls.env.ref('moto_demo_data.partner_demo_3')
        cls.partner_ordinario = cls.env.ref('moto_demo_data.partner_demo_2')
        cls.tax_16 = cls.env.ref('moto_demo_data.tax_iva_16_sale')
        cls.tax_exempt = cls.env.ref('moto_demo_data.tax_iva_exempt_sale')
        cls.product = cls.env.ref('moto_demo_data.product_oil_motul')

    def test_auto_tax_mapping_exempt(self):
        """Verificar que un cliente exento cambia automáticamente el IVA 16% del producto a Exento."""
        
        # 1. Crear Factura para cliente exento
        # En Odoo 18, al crear con producto, los impuestos se sacan del producto
        # y se mapean por la posición fiscal del partner.
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_exento.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product.id,
                'price_unit': 100.0,
                'quantity': 1.0,
            })],
        })

        # Disparamos el recálculo manual para asegurar que la posición fiscal se leyó del partner
        invoice._onchange_partner_id()
        
        # El producto 'product_oil_motul' tiene tax_16. 
        # partner_exento tiene fiscal_position_exento que lo mapea a tax_exempt.
        for line in invoice.invoice_line_ids:
            # En Odoo 18, si pasas el producto en el create y no pasas impuestos,
            # el create llama internamente al cómputo de impuestos.
            self.assertIn(self.tax_exempt.id, line.tax_ids.ids, 
                          f"Se esperaba impuesto {self.tax_exempt.name} pero se encontró {line.tax_ids.mapped('name')}")
            self.assertNotIn(self.tax_16.id, line.tax_ids.ids, 
                             "El impuesto IVA 16% debería haber sido removido/mapeado")

    def test_tax_no_mapping_ordinario(self):
        """Verificar que un cliente ordinario conserva el IVA 16% del producto."""
        
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_ordinario.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product.id,
                'price_unit': 100.0,
                'quantity': 1.0,
            })],
        })
        invoice._onchange_partner_id()

        for line in invoice.invoice_line_ids:
            self.assertIn(self.tax_16.id, line.tax_ids.ids)
            self.assertEqual(invoice.amount_tax, 16.0, "El impuesto para ordinario debe ser el 16%")
