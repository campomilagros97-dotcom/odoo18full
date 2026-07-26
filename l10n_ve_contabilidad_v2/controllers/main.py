# -*- coding: utf-8 -*-
import datetime
import logging
from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

class LocalFiscalController(http.Controller):

    @http.route('/fiscal_local', type='json', auth='public', methods=['POST'], cors='*')
    def procesar_impresion_local(self, **kwargs):
        """
        Ruta nativa de Odoo 18 que reemplaza por completo al puerto 5000 de Flask.
        Recibe el paquete JSON y dispara la tiquera comercial o fiscal.
        """
        # Odoo absorbe los datos directo en los argumentos o mediante jsonrequest
        data = request.jsonrequest or {}
        
        cliente = data.get('cliente', {})
        lineas = data.get('lineas', [])
        datos_empresa = data.get('empresa', {})
        es_divisa = data.get('es_divisa', False)
        nro_factura = data.get('nro_factura_real', '00000001')
        nombre_caja = data.get('caja_real', '01')
        
        conexion_fiscal = data.get('conexion_fiscal') or {}
        tipo_conexion = conexion_fiscal.get('tipo', '')
        marca_fiscal = data.get('marca_impresora_fiscal', '')

        # Sincronización de respaldo para las variables planas
        if not tipo_conexion:
            tipo_conexion = data.get('tipo_conexion') or data.get('conexion_fiscal_tipo', '')
        if not marca_fiscal:
            marca_fiscal = data.get('marca_impresora_fiscal') or data.get('marca_impresora', '')

        # Flexibilidad si la trama viene de Ajustes sin productos
        if not tipo_conexion and not marca_fiscal and not lineas:
            tipo_conexion = 'SERIAL'
            marca_fiscal = 'THE_FACTORY'

        # 1. Validación de simulación: si es Modo Prueba, Odoo frena el flujo con código de error
        if str(tipo_conexion).upper() == 'PRUEBA' or str(marca_fiscal).upper() == 'PRUEBA':
            return {"status": "error", "message": "Dispositivo en Modo Prueba o Desconectado."}

        # 2. Motores de Impresión Térmica de 80mm integrados de fondo
        if data.get('usa_termica') or data.get('usa_fiscal') or not lineas:
            cfg_tiquera = data.get('conexion_termica') or {}
            nombre_imp = cfg_tiquera.get('nombre_windows') or data.get('puerto_usb_termica', 'POS-80')
            
            if lineas:
                try:
                    import win32print
                    
                    ESC_INIT = "\x1b\x40"       
                    ESC_CENTER = "\x1b\x61\x01" 
                    ESC_LEFT = "\x1b\x61\x00"   
                    ESC_BOLD_ON = "\x1b\x45\x01"  
                    ESC_BOLD_OFF = "\x1b\x45\x00" 
                    ESC_CUT = "\x1bm"           
                    
                    ahora = datetime.datetime.now()
                    fecha_str = ahora.strftime("%d-%m-%Y")
                    hora_str = ahora.strftime("%H:%M")
                    
                    base_neto = float(data.get('monto_base_neto', 0.0))
                    iva_16 = float(data.get('monto_iva_16', 0.0))
                    igtf_3 = float(data.get('monto_igtf_3', 0.0))
                    total_pagar = float(data.get('monto_total_pagar', 0.0))
                    
                    # Estructuración de la tira de papel de 80mm
                    ticket = ESC_INIT + ESC_CENTER + ESC_BOLD_ON
                    ticket += f"{datos_empresa.get('nombre', 'JA SYSTMAS F.P').upper()}\n"
                    ticket += f"RIF: {datos_empresa.get('rif', 'V-116851527').upper()}\n"
                    ticket += ESC_BOLD_OFF
                    ticket += f"{datos_empresa.get('direccion', 'DIRECCIÓN DE LA TIENDA').upper()}\n"
                    ticket += "----------------------------------------\n" 
                    
                    ticket += ESC_LEFT
                    ticket += f"RAZON SOCIAL: {cliente.get('nombre', 'CONSUMIDOR FINAL').upper()}\n"
                    ticket += f"RIF/C.I.:     {cliente.get('rif', 'V000000000').upper()}\n"
                    ticket += "DIRECCION:    BARCELONA\n"
                    ticket += f"Id. Unico: 30561             CAJA: {nombre_caja.upper()}\n\n"
                    
                    ticket += ESC_CENTER + ESC_BOLD_ON + "FACTURA (COPIA NO FISCAL)\n" + ESC_BOLD_OFF
                    ticket += ESC_LEFT
                    ticket += f"FACTURA: {nro_factura.replace('Order ', '')}\n"
                    ticket += f"FECHA: {fecha_str}             HORA: {hora_str}\n"
                    ticket += "----------------------------------------\n"
                    
                    for l in lineas:
                        prod_nombre = l.get('producto', 'Artículo').upper()
                        if "IGTF" in prod_nombre or "RECARGO" in prod_nombre:
                            continue
                        cantidad = float(l.get('cantidad', 1))
                        precio_unitario = float(l.get('precio', 0))
                        linea_total = cantidad * precio_unitario
                        tasa_letra = "(G)" if iva_16 > 0 else "(E)"
                        if cantidad > 1:
                            ticket += f"{int(cantidad)}x Bs {precio_unitario:,.2f}\n"
                        ticket += f"{prod_nombre[:24]} {tasa_letra}".ljust(25) + f"Bs {linea_total:,.2f}".rjust(15) + "\n"
                    
                    ticket += "----------------------------------------\n"
                    ticket += f"Subtotal".ljust(25) + f"Bs {base_neto:,.2f}".rjust(15) + "\n"
                    ticket += "========================================\n"
                    ticket += f"EXENTO".ljust(25) + f"Bs 0.00".rjust(15) + "\n"
                    ticket += f"IVA 16%".ljust(25) + f"Bs {iva_16:,.2f}".rjust(15) + "\n"
                    ticket += f"Subtotal Sin IGTF".ljust(25) + f"Bs {base_neto + iva_16:,.2f}".rjust(15) + "\n"
                    if es_divisa and igtf_3 > 0:
                        ticket += f"IGTF 3%".ljust(25) + f"Bs {igtf_3:,.2f}".rjust(15) + "\n"
                    ticket += "----------------------------------------\n"
                    ticket += ESC_BOLD_ON + f"Total a Pagar".ljust(25) + f"Bs {total_pagar:,.2f}".rjust(15) + "\n" + ESC_BOLD_OFF
                    
                    metodo_pago = "ZELLE / DIVISAS" if es_divisa else "EFECTIVO / BOLIVARES"
                    ticket += f"{metodo_pago}".ljust(25) + f"Bs {total_pagar:,.2f}".rjust(15) + "\n"
                    ticket += f"# Factu. del Sistema  : {nro_factura.replace('Order ', '')} CAJA :{nombre_caja.upper()}\n"
                    ticket += ESC_CENTER + "\n*** COPIA DE CONTINGENCIA NO FISCAL ***\nGracias por su preferencia.\n\n\n\n\n" + ESC_CUT  
                    
                    # Guardamos la auditoría en la carpeta local de Odoo
                    with open("C:\\ProxyFiscal\\ultimo_ticket_impreso.txt", "w", encoding="utf-8") as f:
                        f.write(ticket.replace(ESC_INIT, "").replace(ESC_CENTER, "").replace(ESC_LEFT, "").replace(ESC_BOLD_ON, "").replace(ESC_BOLD_OFF, "").replace(ESC_CUT, ""))
                    
                    # Spooler de Windows directo desde Odoo
                    hPrinter = win32print.OpenPrinter(nombre_imp)
                    try:
                        win32print.StartDocPrinter(hPrinter, 1, ("Factura Odoo 18", None, "RAW"))
                        win32print.StartPagePrinter(hPrinter)
                        win32print.WritePrinter(hPrinter, ticket.encode('iso-8859-1'))
                        win32print.EndPagePrinter(hPrinter)
                        win32print.EndDocPrinter(hPrinter)
                    finally:
                        win32print.ClosePrinter(hPrinter)
                except Exception as e:
                    _logger.error("Error al mandar la orden al spooler de Windows: %s", str(e))

        # Retornamos el serial de éxito directo al panel de Odoo
        return {
            "status": "success",
            "invoice_number": nro_factura,
            "serial_maquina": "AGM1100542"
        }
