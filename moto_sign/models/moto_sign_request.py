from odoo import api, fields, models, _


class MotoSignRequest(models.Model):
    _name = 'moto.sign.request'
    _description = 'Solicitud de Firma Digital'
    _inherit = ['mail.thread']
    _order = 'create_date desc'

    name = fields.Char(string="Referencia", required=True, copy=False, readonly=True,
                       default=lambda self: _('Nuevo'))
    partner_id = fields.Many2one('res.partner', string="Firmante", required=True, tracking=True)
    signer_name = fields.Char(string="Nombre Completo del Firmante")
    signer_ci = fields.Char(string="Cédula / RIF")

    state = fields.Selection([
        ('pending', 'Pendiente de Firma'),
        ('signed', 'Firmado'),
        ('cancelled', 'Cancelado'),
    ], string="Estado", default='pending', tracking=True)

    signature = fields.Binary(string="Firma", attachment=True)
    signed_date = fields.Datetime(string="Fecha de Firma", readonly=True)

    # Documentos vinculados (polimórfico)
    res_model = fields.Char(string="Modelo de Origen")
    res_id = fields.Integer(string="ID de Origen")

    document_description = fields.Text(
        string="Declaración / Términos",
        default="Declaro que acepto los términos y condiciones del servicio prestado. "
                "La información aquí contenida es verídica y me comprometo "
                "al cumplimiento de las obligaciones descritas en el documento.",
    )

    notes = fields.Text(string="Observaciones")

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.signer_name = self.partner_id.name
            self.signer_ci = self.partner_id.vat

    def action_sign(self):
        """Llamado desde el widget JS cuando el cliente firma en el canvas."""
        for rec in self:
            if not rec.signature:
                continue
            rec.write({
                'state': 'signed',
                'signed_date': fields.Datetime.now(),
            })
            rec.message_post(body=_(
                "✅ Documento firmado digitalmente por <b>%s</b> (CI: %s)",
                rec.signer_name or rec.partner_id.name,
                rec.signer_ci or 'N/A',
            ))

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset(self):
        self.write({'state': 'pending', 'signature': False, 'signed_date': False})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('moto.sign.request') or _('Nuevo')
        return super().create(vals_list)
