from odoo import api, fields, models

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    scan_barcode = fields.Char(string="Escanear Producto")

    @api.onchange('scan_barcode')
    def _onchange_scan_barcode(self):
        if not self.scan_barcode:
            return

        domain = [
            '|', '|',
            ('barcode', '=', self.scan_barcode),
            ('default_code', '=', self.scan_barcode),
            ('name', 'ilike', self.scan_barcode)
        ]
        product = self.env['product.product'].search(domain, limit=1)
        
        if product:
            existing_line = self.order_line.filtered(lambda l: l.product_id.id == product.id and not l.display_type)
            if existing_line:
                existing_line.product_uom_qty += 1
            else:
                new_line = self.env['sale.order.line'].new({
                    'order_id': self.id,
                    'product_id': product.id,
                    'product_uom_qty': 1,
                })
                # Odoo native logic normally recalculates name/price upon assignment
                new_line.product_id_change()
                self.order_line += new_line
        
        # Clear field for next scan
        self.scan_barcode = False
