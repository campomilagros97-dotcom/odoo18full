from odoo import models

class AccountMove(models.Model):
    _inherit = 'account.move'

    def _post(self, soft=True):
        """Forzar el uso de la secuencia estricta de 6 dígitos al publicar la factura."""
        for move in self:
            if move.move_type == 'out_invoice' and (not move.name or move.name == '/' or move.name.startswith('INV')):
                move.name = self.env['ir.sequence'].next_by_code('account.move.strict.invoice')
        return super()._post(soft=soft)
