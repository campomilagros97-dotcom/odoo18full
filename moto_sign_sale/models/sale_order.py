from odoo import fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    sign_request_id = fields.Many2one('moto.sign.request', string="Firma del Cliente", copy=False)
    signature_image = fields.Binary(related='sign_request_id.signature', string="Firma")

    def action_request_signature(self):
        self.ensure_one()
        if self.sign_request_id:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'moto.sign.request',
                'res_id': self.sign_request_id.id,
                'view_mode': 'form',
                'target': 'new',
            }

        sign_req = self.env['moto.sign.request'].create({
            'partner_id': self.partner_id.id,
            'signer_name': self.partner_id.name,
            'res_model': 'sale.order',
            'res_id': self.id,
            'document_description': _(
                "Yo, %s, acepto la cotización %s por un monto de %s %s. "
                "Autorizo la ejecución del servicio descrito.",
                self.partner_id.name, self.name,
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
        }
