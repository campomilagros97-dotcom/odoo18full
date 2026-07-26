from odoo import api, fields, models

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear, forzamos que el barcode sea igual al default_code (SKU)"""
        for vals in vals_list:
            if vals.get('default_code') and not vals.get('barcode'):
                vals['barcode'] = vals['default_code']
        return super(ProductTemplate, self).create(vals_list)

    def write(self, vals):
        """Al actualizar el SKU, actualizamos automáticamente el código de barras"""
        if 'default_code' in vals:
            vals['barcode'] = vals['default_code']
        return super(ProductTemplate, self).write(vals)
