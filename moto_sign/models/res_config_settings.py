from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Definimos los campos aquí en la base para evitar ParseErrors en las vistas
    # incluso si las vistas se mueven a módulos hijos.
    moto_sign_invoice_active = fields.Boolean(
        string="Firmas Digitales en Facturas",
        help="Habilita el botón de firma digital en las facturas de cliente.",
    )

    moto_sign_workshop_active = fields.Boolean(
        string="Firmas Digitales en Taller",
        help="Habilita el botón de firma digital en las órdenes de servicio de taller.",
    )

    # Campos de respaldo para evitar OwlErrors por vistas huérfanas de Moto Studio
    brand_name = fields.Char(string="Nombre de Marca (Respaldo)")
    primary_color = fields.Char(string="Color Principal (Respaldo)")
    ticket_paper_format = fields.Many2one('report.paperformat', string="Formato Ticket (Respaldo)")
    ticket_footer_text = fields.Text(string="Pie de Ticket (Respaldo)")

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        group_invoice = self.env.ref('moto_sign_account.group_moto_sign_invoice', raise_if_not_found=False)
        group_workshop = self.env.ref('moto_sign.group_moto_sign_workshop', raise_if_not_found=False)
        
        # Obtenemos el grupo base para verificar implicaciones
        base_user_group = self.env.ref('base.group_user')
        
        res.update(
            moto_sign_invoice_active=group_invoice in base_user_group.implied_ids if group_invoice else False,
            moto_sign_workshop_active=group_workshop in base_user_group.implied_ids if group_workshop else False,
        )
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        base_user_group = self.env.ref('base.group_user')
        
        group_invoice = self.env.ref('moto_sign_account.group_moto_sign_invoice', raise_if_not_found=False)
        group_workshop = self.env.ref('moto_sign.group_moto_sign_workshop', raise_if_not_found=False)
        
        if group_invoice:
            if self.moto_sign_invoice_active:
                base_user_group.write({'implied_ids': [(4, group_invoice.id)]})
            else:
                base_user_group.write({'implied_ids': [(3, group_invoice.id)]})
                
        if group_workshop:
            if self.moto_sign_workshop_active:
                base_user_group.write({'implied_ids': [(4, group_workshop.id)]})
            else:
                base_user_group.write({'implied_ids': [(3, group_workshop.id)]})
