from odoo import fields, models, _


class WorkshopServiceOrder(models.Model):
    _inherit = 'workshop.service.order'

    sign_request_id = fields.Many2one('moto.sign.request', string="Firma de Entrega", copy=False)
    signature_image = fields.Binary(related='sign_request_id.signature', string="Firma")

    def action_request_delivery_signature(self):
        self.ensure_one()
        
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
            'res_model': 'workshop.service.order',
            'res_id': self.id,
            'document_description': _(
                "Yo, %s, confirmo la recepción de mi vehículo en conformidad. "
                "Certifico que el servicio contratado en la orden %s ha sido completado.",
                self.partner_id.name, self.name
            ),
        })
        self.sign_request_id = sign_req.id

        return {
            'name': _('Firma de Entrega'),
            'type': 'ir.actions.act_window',
            'res_model': 'moto.sign.request',
            'res_id': sign_req.id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_locked_partner': True}
        }
