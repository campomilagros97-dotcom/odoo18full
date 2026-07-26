# -*- coding: utf-8 -*-
from odoo import fields, models, api
import requests  # Librería para que Odoo mande mensajes por la red local

class PosConfig(models.Model):
    _inherit = 'pos.config'

    # ==========================================
    # --- 1. CONFIGURACIÓN MÁQUINA FISCAL SENIAT ---
    # ==========================================
    is_fiscal_printer = fields.Boolean(string="Usa Impresora Fiscal", default=False)
    
    # 👇 MODIFICADO: Campo dinámico computado para red local (Elimina el localhost fijo)
    fiscal_proxy_url = fields.Char(
        string="URL del Proxy Fiscal", 
        compute='_compute_fiscal_proxy_url', 
        store=True, 
        readonly=False
    )
    
    @api.depends('is_fiscal_printer')
    def _compute_fiscal_proxy_url(self):
        """
        Calcula de forma automática la IP de la PC cliente que opera el Punto de Venta
        para enviar las peticiones a través de la red local de forma correcta.
        """
        for config in self:
            try:
                req = config.env.request
                if req and req.httprequest:
                    client_ip = req.httprequest.remote_addr
                    # Si detecta que estás en la misma máquina de desarrollo usa localhost
                    if client_ip in ('127.0.0.1', 'localhost', '::1'):
                        config.fiscal_proxy_url = "http://localhost:5000/fiscal"
                    else:
                        # Si estás en producción, inyecta la IP real de la PC del Punto de Venta
                        config.fiscal_proxy_url = f"http://{client_ip}:5000/fiscal"
                else:
                    config.fiscal_proxy_url = "http://localhost:5000/fiscal"
            except Exception:
                config.fiscal_proxy_url = "http://localhost:5000/fiscal"
    
    marca_impresora = fields.Selection([
        ('PRUEBA', 'Modo Simulación / Sin Impresora'),
        ('THE_FACTORY', 'The Factory HKA / Bixolon / Bematech'),
        ('ACLAS_PNP', 'PNP / Aclas / Elepos'),
        ('VMAX', 'Vmax / FasDoc'),
    ], string="Marca de la Máquina Fiscal", default='PRUEBA')
    
    tipo_conexion = fields.Selection([
        ('SERIAL', 'Puerto Serial / USB Emulado (COM)'),
        ('RED', 'Red Local (Ethernet / IP)'),
        ('PRUEBA', 'Modo Prueba (Consola)')
    ], string="Tipo de Conexión Física", default='PRUEBA')
    
    puerto_serial = fields.Char(string="Puerto Serial", default="COM1")
    ip_red = fields.Char(string="IP de la Impresora", default="192.168.1.100")

    # Campo donde se guarda el Serial capturado del hardware
    fiscal_serial = fields.Char(string="Serial de la Máquina Fiscal", default="No Detectado", readonly=True)

    # ==========================================
    # --- 2. CONFIGURACIÓN TIQUERA TÉRMICA NO FISCAL ---
    # ==========================================
    is_thermal_printer = fields.Boolean(string="Usa Tiquera Térmica Normal", default=False)
    
    tipo_conexion_termica = fields.Selection([
        ('USB', 'USB Local (Windows Spooler)'),
        ('RED', 'Red / Ethernet IP (Directo ESC/POS)')
    ], string="Conexión Tiquera", default='USB')
    
    puerto_usb_termica = fields.Char(string="Nombre Impresora Windows (Ej: POS-80)", default="POS-80")
    ip_red_termica = fields.Char(string="IP Tiquera", default="192.168.1.200")

    # ==========================================
    # --- 3. FUNCIÓN DE DETECCIÓN REAL EN EL CEREBRO ---
    # ==========================================
    def action_detect_fiscal_serial(self):
        """
        Esta función se conecta con tu script de Python local (puerto 5000),
        jala el número de serial que devuelve la máquina y lo guarda en la base de datos.
        """
        self.ensure_one()
        # 👇 MODIFICADO: Prioriza la URL calculada en red para evitar buscar dentro de Linux
        url = self.fiscal_proxy_url or "http://localhost:5000/fiscal"
        try:
            # Enviamos una petición de prueba al proxy de la caja
            response = requests.post(url, json={"usa_fiscal": True}, timeout=3)
            if response.status_code == 200:
                result = response.json()
                # Leemos la variable 'serial_maquina' que manda tu proxy_fiscal_universal.py
                self.fiscal_serial = result.get("serial_maquina", "N/A")
            else:
                self.fiscal_serial = "Error de Servidor Local"
        except Exception:
            self.fiscal_serial = "Proxy Desconectado (Prende la Consola)"


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Relaciones visuales del bloque fiscal
    is_fiscal_printer = fields.Boolean(related='pos_config_id.is_fiscal_printer', readonly=False)
    fiscal_proxy_url = fields.Char(related='pos_config_id.fiscal_proxy_url', readonly=False)
    marca_impresora = fields.Selection(related='pos_config_id.marca_impresora', readonly=False)
    tipo_conexion = fields.Selection(related='pos_config_id.tipo_conexion', readonly=False)
    puerto_serial = fields.Char(related='pos_config_id.puerto_serial', readonly=False)
    ip_red = fields.Char(related='pos_config_id.ip_red', readonly=False)
    fiscal_serial = fields.Char(related='pos_config_id.fiscal_serial', readonly=True)
    
    # Relaciones visuales de la tiquera térmica ordinaria
    is_thermal_printer = fields.Boolean(related='pos_config_id.is_thermal_printer', readonly=False)
    tipo_conexion_termica = fields.Selection(related='pos_config_id.tipo_conexion_termica', readonly=False)
    puerto_usb_termica = fields.Char(related='pos_config_id.puerto_usb_termica', readonly=False)
    ip_red_termica = fields.Char(related='pos_config_id.ip_red_termica', readonly=False)

    # ==========================================
    # --- 4. DISPARADOR DEL BOTÓN AZUL DE LA PANTALLA ---
    # ==========================================
    def action_detect_fiscal_serial_settings(self):
        """Este método es el que llama el botón XML cuando haces clic en la pantalla"""
        self.ensure_one()
        if self.pos_config_id:
            # Le ordena al cerebro ejecutar la función número 3 de arriba
            self.pos_config_id.action_detect_fiscal_serial()
