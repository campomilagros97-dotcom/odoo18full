from odoo import api, fields, models

class PriceConsultWizard(models.TransientModel):
    _name = 'moto.price.consult.wizard'
    _description = 'Consultor Rápido de Precios'

    search_query = fields.Char(string="Escanear o Buscar", required=True)
    product_id = fields.Many2one('product.template', string="Producto", readonly=True)
    barcode = fields.Char(related="product_id.barcode", string="Código de Barras")
    default_code = fields.Char(related="product_id.default_code", string="Código Interno")
    reference_price = fields.Float(related="product_id.reference_price", string="Precio en Divisa", readonly=True)
    multicurrency_display = fields.Char(related="product_id.multicurrency_display", string="Precio Equivalente")
    
    @api.onchange('search_query')
    def _onchange_search_query(self):
        if self.search_query:
            domain = [
                '|', '|',
                ('barcode', '=', self.search_query),
                ('default_code', '=', self.search_query),
                ('name', 'ilike', self.search_query)
            ]
            product = self.env['product.template'].search(domain, limit=1)
            if product:
                self.product_id = product.id
                self.search_query = False
            else:
                self.product_id = False
                
    def action_close(self):
        return {'type': 'ir.actions.act_window_close'}
