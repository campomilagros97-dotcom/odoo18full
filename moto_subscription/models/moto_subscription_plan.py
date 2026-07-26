from odoo import fields, models


class MotoSubscriptionPlan(models.Model):
    _name = 'moto.subscription.plan'
    _description = 'Plan de Suscripción SaaS'

    name = fields.Char(string="Nombre del Plan", required=True)
    description = fields.Text(string="Descripción")
    amount = fields.Float(string="Precio", required=True, digits=(16, 2))
    currency_id = fields.Many2one(
        'res.currency', string="Moneda",
        default=lambda self: self.env.company.currency_id,
    )
    interval = fields.Selection([
        ('monthly', 'Mensual'),
        ('quarterly', 'Trimestral'),
        ('yearly', 'Anual'),
    ], string="Periodicidad", default='monthly', required=True)
    active = fields.Boolean(default=True)

    # Límites del plan (opcionales, para Kill Switch futuro)
    max_invoices = fields.Integer(
        string="Máx. Facturas por Mes",
        help="0 = Ilimitado. Si el taller supera este límite, mostrará aviso.",
    )
    max_users = fields.Integer(
        string="Máx. Usuarios",
        help="0 = Ilimitado.",
    )
