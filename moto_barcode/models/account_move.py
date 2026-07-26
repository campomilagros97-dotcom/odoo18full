from odoo import api, fields, models

class AccountMove(models.Model):
    _inherit = 'account.move'

    scan_barcode = fields.Char(string="Escanear Producto")

    @api.onchange('scan_barcode')
    def _onchange_scan_barcode(self):
        if not self.scan_barcode or self.state != 'draft' or self.move_type not in ('out_invoice', 'out_receipt', 'in_invoice', 'in_receipt'):
            self.scan_barcode = False
            return

        domain = [
            '|', '|',
            ('barcode', '=', self.scan_barcode),
            ('default_code', '=', self.scan_barcode),
            ('name', 'ilike', self.scan_barcode)
        ]
        product = self.env['product.product'].search(domain, limit=1)
        
        if product:
            existing_line = self.invoice_line_ids.filtered(lambda l: l.product_id.id == product.id and not l.display_type)
            if existing_line:
                existing_line.quantity += 1
            else:
                new_line_vals = {
                    'move_id': self._origin.id if self._origin else self.id,
                    'product_id': product.id,
                    'quantity': 1,
                }
                # En Odoo 18, el sistema reactivo se encarga de los campos calculados
                self.invoice_line_ids += self.env['account.move.line'].new(new_line_vals)
        
        self.scan_barcode = False
