# -*- coding: utf-8 -*-
from odoo import models, fields, api

# =========================================================================
# 1. CORE DE FACTURACIÓN Y CONTABILIDAD INTERACTIVA
# =========================================================================
class AccountMove(models.Model):
    _inherit = 'account.move'

    tipo_tasa_aplicada = fields.Selection([
        ('bcv', 'Tasa Oficial BCV'),
        ('binance', 'Tasa P2P Binance')
    ], string="Tasa de Cambio", default='bcv', required=True)

    total_eq_usd = fields.Float(string="Total USD", compute="_compute_equivalencias", store=True)
    total_eq_usdt = fields.Float(string="Total USDT", compute="_compute_equivalencias", store=True)

    @api.depends('amount_total', 'tipo_tasa_aplicada')
    def _compute_equivalencias(self):
        for move in self:
            param_bcv = move.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = move.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            total_ves = move.amount_total or 0.0
            move.total_eq_usd = total_ves / tasa_bcv
            move.total_eq_usdt = total_ves / tasa_binance

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'
    
    # Agregamos store=True, readonly=False y la función inverse
    precio_equivalente_linea = fields.Float(
        string="Precio USD", 
        compute="_compute_precio_linea", 
        inverse="_inverse_precio_linea",
        store=True,
        readonly=False
    )

    @api.depends('price_unit', 'move_id.tipo_tasa_aplicada')
    def _compute_precio_linea(self):
        for line in self:
            param_bcv = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            precio_ves = line.price_unit or 0.0
            
            if line.move_id and line.move_id.tipo_tasa_aplicada == 'binance':
                line.precio_equivalente_linea = precio_ves / tasa_binance
            else:
                line.precio_equivalente_linea = precio_ves / tasa_bcv

    # 🔥 NUEVA FUNCIÓN INVERSE: Se ejecuta cuando tú escribes a mano en el campo "Precio USD"
    def _inverse_precio_linea(self):
        for line in self:
            param_bcv = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            
            # Si modificas los dólares a mano, recalculamos el precio unitario base en Bolívares
            if line.move_id and line.move_id.tipo_tasa_aplicada == 'binance':
                line.price_unit = line.precio_equivalente_linea * tasa_binance
            else:
                line.price_unit = line.precio_equivalente_linea * tasa_bcv



# =========================================================================
# 2. CORE DE VENTAS / PRESUPUESTOS INTERACTIVOS (COLUMNA FIJADA)
# =========================================================================
class SaleOrder(models.Model):
    _inherit = 'sale.order'

    tipo_tasa_aplicada = fields.Selection([
        ('bcv', 'Tasa Oficial BCV'),
        ('binance', 'Tasa P2P Binance')
    ], string="Tasa de Cambio", default='bcv', required=True)

    total_eq_usd = fields.Float(string="Total USD", compute="_compute_sale_eq", store=True)
    total_eq_usdt = fields.Float(string="Total USDT", compute="_compute_sale_eq", store=True)

    @api.depends('amount_total', 'tipo_tasa_aplicada')
    def _compute_sale_eq(self):
        for order in self:
            param_bcv = order.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = order.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            total_ves = order.amount_total or 0.0
            order.total_eq_usd = total_ves / tasa_bcv
            order.total_eq_usdt = total_ves / tasa_binance


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'
    precio_equivalente_linea = fields.Float(string="Precio USD", compute="_compute_sale_line_eq")

    @api.depends('price_unit', 'order_id.tipo_tasa_aplicada')
    def _compute_sale_line_eq(self):
        for line in self:
            param_bcv = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            precio_ves = line.price_unit or 0.0
            if line.order_id and line.order_id.tipo_tasa_aplicada == 'binance':
                line.precio_equivalente_linea = precio_ves / tasa_binance
            else:
                line.precio_equivalente_linea = precio_ves / tasa_bcv


# =========================================================================
# 3. CORE DE COMPRAS INTERACTIVAS
# =========================================================================
class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    tipo_tasa_aplicada = fields.Selection([
        ('bcv', 'Tasa Oficial BCV'),
        ('binance', 'Tasa P2P Binance')
    ], string="Tasa de Cambio", default='bcv', required=True)

    total_eq_usd = fields.Float(string="Total USD", compute="_compute_pur_eq", store=True)
    total_eq_usdt = fields.Float(string="Total USDT", compute="_compute_pur_eq", store=True)
    @api.depends('amount_total', 'tipo_tasa_aplicada')
    def _compute_pur_eq(self):
        for order in self:
            param_bcv = order.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = order.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            total_ves = order.amount_total or 0.0
            order.total_eq_usd = total_ves / tasa_bcv
            order.total_eq_usdt = total_ves / tasa_binance


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'
    
    precio_usd_editable = fields.Float(
        string="Precio USD", 
        compute="_compute_pur_line_eq", 
        inverse="_inverse_pur_line_eq", 
        store=True
    )

    @api.depends('price_unit', 'order_id.tipo_tasa_aplicada')
    def _compute_pur_line_eq(self):
        for line in self:
            param_bcv = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            precio_ves = line.price_unit or 0.0
            if line.order_id and line.order_id.tipo_tasa_aplicada == 'binance':
                line.precio_usd_editable = precio_ves / tasa_binance
            else:
                line.precio_usd_editable = precio_ves / tasa_bcv

    def _inverse_pur_line_eq(self):
        for line in self:
            param_bcv = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = line.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            
            if line.order_id and line.order_id.tipo_tasa_aplicada == 'binance':
                line.price_unit = round(line.precio_usd_editable * tasa_binance, 2)
            else:
                line.price_unit = round(line.precio_usd_editable * tasa_bcv, 2)

    @api.onchange('precio_usd_editable')
    def _onchange_precio_usd_editable(self):
        if self.precio_usd_editable:
            param_bcv = self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv')
            param_binance = self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance')
            tasa_bcv = float(param_bcv) if param_bcv and float(param_bcv) > 0 else 45.00
            tasa_binance = float(param_binance) if param_binance and float(param_binance) > 0 else 45.50
            
            if self.order_id and self.order_id.tipo_tasa_aplicada == 'binance':
                self.price_unit = round(self.precio_usd_editable * tasa_binance, 2)
            else:
                self.price_unit = round(self.precio_usd_editable * tasa_bcv, 2)

# =========================================================================
# 4. INVENTARIO UNIFICADO: REFERENCIAS BI-TASA EN LA FICHA (BLINDADO)
# =========================================================================
class ProductTemplate(models.Model):
    _inherit = 'product.template'

    costo_bcv_usd = fields.Float(string="Costo USD (BCV)", compute="_compute_costo_bcv", inverse="_inverse_costo_bcv", store=True)
    costo_p2p_usdt = fields.Float(string="Costo USDT (P2P)", compute="_compute_costo_p2p", inverse="_inverse_costo_p2p", store=True)
    precio_bcv_usd = fields.Float(string="Precio USD (BCV)", compute="_compute_precio_bcv", inverse="_inverse_precio_bcv", store=True)
    precio_p2p_usdt = fields.Float(string="Precio USDT (P2P)", compute="_compute_precio_p2p", inverse="_inverse_precio_p2p", store=True)

    # -------------------------------------------------------------------------
    # COMPUTES (Cálculos automáticos base)
    # -------------------------------------------------------------------------
    @api.depends('standard_price')
    def _compute_costo_bcv(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            v = product.standard_price or 0.0
            product.costo_bcv_usd = round(v / tasa, 2) if tasa > 0 else 0.0

    @api.depends('standard_price')
    def _compute_costo_p2p(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            v = product.standard_price or 0.0
            product.costo_p2p_usdt = round(v / tasa, 2) if tasa > 0 else 0.0

    @api.depends('list_price')
    def _compute_precio_bcv(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            v = product.list_price or 0.0
            product.precio_bcv_usd = round(v / tasa, 2) if tasa > 0 else 0.0

    @api.depends('list_price')
    def _compute_precio_p2p(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            v = product.list_price or 0.0
            product.precio_p2p_usdt = round(v / tasa, 2) if tasa > 0 else 0.0
    # -------------------------------------------------------------------------
    # INVERSES (Para guardar correctamente en Base de Datos)
    # -------------------------------------------------------------------------
    def _inverse_costo_bcv(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            if tasa > 0:
                product.standard_price = round(product.costo_bcv_usd * tasa, 2)

    def _inverse_costo_p2p(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            if tasa > 0:
                product.standard_price = round(product.costo_p2p_usdt * tasa, 2)

    def _inverse_precio_bcv(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            if tasa > 0:
                product.list_price = round(product.precio_bcv_usd * tasa, 2)

    def _inverse_precio_p2p(self):
        for product in self:
            tasa = float(product.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            if tasa > 0:
                product.list_price = round(product.precio_p2p_usdt * tasa, 2)

    # -------------------------------------------------------------------------
    # ONCHANGES (Para actualización reactiva e INMEDIATA en pantalla)
    # -------------------------------------------------------------------------
    @api.onchange('precio_bcv_usd')
    def _onchange_precio_bcv_usd(self):
        if self.precio_bcv_usd:
            tasa_bcv = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            tasa_p2p = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            self.list_price = round(self.precio_bcv_usd * tasa_bcv, 2)
            if tasa_p2p > 0:
                self.precio_p2p_usdt = round(self.list_price / tasa_p2p, 2)

    @api.onchange('precio_p2p_usdt')
    def _onchange_precio_p2p_usdt(self):
        if self.precio_p2p_usdt:
            tasa_bcv = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            tasa_p2p = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            self.list_price = round(self.precio_p2p_usdt * tasa_p2p, 2)
            if tasa_bcv > 0:
                self.precio_bcv_usd = round(self.list_price / tasa_bcv, 2)

    @api.onchange('costo_bcv_usd')
    def _onchange_costo_bcv_usd(self):
        if self.costo_bcv_usd:
            tasa_bcv = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            tasa_p2p = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            self.standard_price = round(self.costo_bcv_usd * tasa_bcv, 2)
            if tasa_p2p > 0:
                self.costo_p2p_usdt = round(self.standard_price / tasa_p2p, 2)

    @api.onchange('costo_p2p_usdt')
    def _onchange_costo_p2p_usdt(self):
        if self.costo_p2p_usdt:
            tasa_bcv = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_bcv', 45.00))
            tasa_p2p = float(self.env['ir.config_parameter'].sudo().get_param('custom_multicurrency.tasa_binance', 45.50))
            self.standard_price = round(self.costo_p2p_usdt * tasa_p2p, 2)
            if tasa_bcv > 0:
                self.costo_bcv_usd = round(self.standard_price / tasa_bcv, 2)


# =========================================================================
# 5. PUNTO DE VENTA: ENVÍO DE PRECIOS DUALES EN CALIENTE A LA PANTALLA
# =========================================================================
class PosSession(models.Model):
    _inherit = 'pos.session'

    def _loader_params_product_product(self):
        """ Ordena a Odoo 18 cargar tus campos en dólares en la pantalla táctil """
        result = super(PosSession, self)._loader_params_product_product()
        if 'search_params' in result and 'fields' in result['search_params']:
            result['search_params']['fields'].extend(['precio_bcv_usd', 'costo_p2p_usdt'])
        return result
