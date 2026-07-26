from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError


INTERVAL_MAP = {
    'monthly': relativedelta(months=1),
    'quarterly': relativedelta(months=3),
    'yearly': relativedelta(years=1),
}


class MotoSubscription(models.Model):
    _name = 'moto.subscription'
    _description = 'Suscripción de Cliente SaaS'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'next_invoice_date asc'

    name = fields.Char(
        string="Referencia", required=True, copy=False, readonly=True,
        index=True, default=lambda self: _('Nuevo'),
    )
    partner_id = fields.Many2one(
        'res.partner', string="Cliente (Taller)", required=True, tracking=True,
    )
    plan_id = fields.Many2one(
        'moto.subscription.plan', string="Plan", required=True, tracking=True,
    )
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('active', 'Activa'),
        ('past_due', 'Vencida'),
        ('blocked', 'Bloqueada'),
        ('cancelled', 'Cancelada'),
    ], string="Estado", default='draft', tracking=True)

    start_date = fields.Date(string="Fecha de Inicio", default=fields.Date.context_today)
    next_invoice_date = fields.Date(string="Próxima Factura", tracking=True)
    grace_days = fields.Integer(
        string="Días de Gracia", default=15,
        help="Días después del vencimiento antes de bloquear al cliente.",
    )

    # Relación con facturas emitidas
    invoice_ids = fields.One2many('account.move', 'subscription_id', string="Facturas Generadas")
    invoice_count = fields.Integer(compute='_compute_invoice_count')

    # Campos del plan (copiados para historial)
    amount = fields.Float(related='plan_id.amount', string="Monto", store=True)
    currency_id = fields.Many2one(related='plan_id.currency_id', store=True)
    interval = fields.Selection(related='plan_id.interval', store=True)

    notes = fields.Text(string="Notas Internas")

    @api.depends('invoice_ids')
    def _compute_invoice_count(self):
        for rec in self:
            rec.invoice_count = len(rec.invoice_ids)

    # ──────────────────────────────────────────────
    # Acciones de estado
    # ──────────────────────────────────────────────
    def action_activate(self):
        for rec in self:
            if rec.name == _('Nuevo'):
                rec.name = self.env['ir.sequence'].next_by_code('moto.subscription') or _('Nuevo')
            if not rec.next_invoice_date:
                rec.next_invoice_date = rec.start_date or fields.Date.context_today(self)
            rec.state = 'active'

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reactivate(self):
        self.write({'state': 'active'})

    def action_block(self):
        self.write({'state': 'blocked'})

    # ──────────────────────────────────────────────
    # Generación automática de facturas (Cron)
    # ──────────────────────────────────────────────
    @api.model
    def _cron_generate_invoices(self):
        """Llamado diariamente por el planificador. Factura suscripciones cuya
        fecha de próxima factura ya pasó."""
        today = fields.Date.context_today(self)

        subs = self.search([
            ('state', '=', 'active'),
            ('next_invoice_date', '<=', today),
        ])
        for sub in subs:
            sub._generate_invoice()

    def _generate_invoice(self):
        self.ensure_one()
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'invoice_date': self.next_invoice_date,
            'subscription_id': self.id,
            'invoice_line_ids': [(0, 0, {
                'name': f"Suscripción {self.plan_id.name} — {self.name}",
                'quantity': 1,
                'price_unit': self.amount,
            })],
        })
        # Avanzar la próxima fecha
        delta = INTERVAL_MAP.get(self.interval, relativedelta(months=1))
        self.next_invoice_date = self.next_invoice_date + delta
        self.message_post(body=_(
            "Factura <b>%s</b> generada automáticamente por <b>%s %s</b>.",
            invoice.name, self.amount, self.currency_id.symbol,
        ))
        return invoice

    # ──────────────────────────────────────────────
    # Kill Switch — Bloqueo de morosos (Cron)
    # ──────────────────────────────────────────────
    @api.model
    def _cron_check_overdue(self):
        """Llamado diariamente. Marca como 'past_due' y luego bloquea
        suscripciones cuyas facturas no han sido pagadas."""
        today = fields.Date.context_today(self)

        active_subs = self.search([('state', 'in', ['active', 'past_due'])])
        for sub in active_subs:
            unpaid = sub.invoice_ids.filtered(
                lambda inv: inv.state == 'posted' and inv.payment_state != 'paid'
                            and inv.invoice_date_due and inv.invoice_date_due < today
            )
            if not unpaid:
                # Si todas están pagadas y estaba vencida, reactivar
                if sub.state == 'past_due':
                    sub.state = 'active'
                continue

            oldest_due = min(unpaid.mapped('invoice_date_due'))
            days_overdue = (today - oldest_due).days

            if days_overdue > sub.grace_days:
                sub.state = 'blocked'
                sub.message_post(body=_(
                    "⛔ Suscripción BLOQUEADA. Factura vencida hace %d días (gracia: %d días).",
                    days_overdue, sub.grace_days,
                ))
            elif sub.state != 'past_due':
                sub.state = 'past_due'
                sub.message_post(body=_(
                    "⚠️ Suscripción marcada como VENCIDA. %d día(s) sin pago.",
                    days_overdue,
                ))

    # ──────────────────────────────────────────────
    # Smart Buttons
    # ──────────────────────────────────────────────
    def action_view_invoices(self):
        self.ensure_one()
        return {
            'name': _('Facturas de Suscripción'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('subscription_id', '=', self.id)],
        }
