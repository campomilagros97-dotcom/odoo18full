from odoo import fields, models, _


class AccountMove(models.Model):
    _inherit = 'account.move'

    sign_request_id = fields.Many2one('moto.sign.request', string="Firma del Cliente", copy=False)
    signature_image = fields.Binary(related='sign_request_id.signature', string="Firma")

    def action_request_signature(self):
        self.ensure_one()
        
        # Verificar si la configuración permite el botón (se validará vía XML invisible)
        
        if self.sign_request_id:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'moto.sign.request',
                'res_id': self.sign_request_id.id,
                'view_mode': 'form',
                'target': 'new',
                'context': {'default_locked_partner': True}
            }

        sign_req = self.env['moto.sign.request'].create({
            'partner_id': self.partner_id.id,
            'signer_name': self.partner_id.name,
            'signer_ci': self.partner_id.vat,
            'res_model': 'account.move',
            'res_id': self.id,
            'document_description': _(
                "Yo, %s (ID: %s), acepto la factura %s por un monto de %s %s. "
                "Confirmo la recepción conforme del servicio o producto.",
                self.partner_id.name, self.partner_id.vat or 'N/A', self.name,
                f"{self.amount_total:,.2f}", self.currency_id.symbol,
            ),
        })
        self.sign_request_id = sign_req.id

        return {
            'name': _('Recabar Firma'),
            'type': 'ir.actions.act_window',
            'res_model': 'moto.sign.request',
            'res_id': sign_req.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_locked_partner': True}
        }
