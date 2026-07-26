/** @odoo-module */

import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    async validateOrder(isFormValidated) {
        const config = this.pos.config;

        if (!config.is_fiscal_printer && !config.is_thermal_printer) {
            return super.validateOrder(...arguments);
        }

        const order = this.pos.get_order();
        if (!order) return super.validateOrder(...arguments);

        const compañia = this.pos.company || {};
        
        // --- 📊 EXTRACCIÓN SEGURO DESDE LAS LÍNEAS DE PRODUCTOS ---
        let precioBaseNetoReal = 0;
        const orderLines = order.get_orderlines() || [];

        orderLines.forEach(line => {
            const cant = line.get_quantity() || 0;
            const price = line.get_unit_price() || 0;
            precioBaseNetoReal += (cant * price);
        });

        const totalImpuestosOdoo = precioBaseNetoReal * 0.16;
        const totalConIvaOdoo = precioBaseNetoReal + totalImpuestosOdoo;

        // DETECCIÓN DE MONEDA EXTRANJERA
        let pagoEnDivisas = false;
        const lineasPago = order.payment_ids || [];
        
        lineasPago.forEach(payment => {
            const metodo = payment.payment_method_id;
            const nombreMetodo = metodo ? (metodo.name || "").toUpperCase() : "";
            if (nombreMetodo.includes("ZELLE") || nombreMetodo.includes("DOLAR") || nombreMetodo.includes("USD") || nombreMetodo.includes("DIVISA")) {
                pagoEnDivisas = true;
            }
        });

        const montoIgtf3Real = pagoEnDivisas ? (precioBaseNetoReal * 0.03) : 0; 
        const totalFinalAPagar = totalConIvaOdoo + montoIgtf3Real;

        const numeroFacturaOdoo = order.name || "00000001";

        // 👇 CAPTURA DINÁMICA DE LA CAJA REAL DE ODOO 18 👇
        // Extrae el nombre de la sesión activa que configuraste en tu Punto de Venta
        const nombreCajaOdoo = config.name || "01";

        const payloadUniversal = {
            usa_fiscal: config.is_fiscal_printer || false,
            marca_impresora_fiscal: config.marca_impresora || 'PRUEBA',
            conexion_fiscal: { tipo: config.tipo_conexion || 'PRUEBA', puerto_serial: config.puerto_serial || 'COM1', ip_red: config.ip_red || '192.168.1.100' },
            usa_termica: config.is_thermal_printer || false,
            conexion_termica: { tipo: config.tipo_conexion_termica || 'USB', nombre_windows: config.puerto_usb_termica || 'POS-80', ip_red: config.ip_red_termica || '192.168.1.200' },
            
            empresa: {
                nombre: compañia.name || "JA SYSTMAS F.P",
                rif: compañia.vat || "V-116851527",
                direccion: compañia.street || "DIRECCIÓN DE LA TIENDA"
            },
            cliente: {
                nombre: order.get_partner() ? order.get_partner().name : "CONSUMIDOR FINAL",
                rif: order.get_partner() ? order.get_partner().vat : "V000000000",
            },
            
            // 👇 NUEVAS VARIABLES DINÁMICAS ENVIADAS A PYTHON 👇
            nro_factura_real: numeroFacturaOdoo,
            caja_real: nombreCajaOdoo,

            monto_base_neto: precioBaseNetoReal, 
            monto_iva_16: totalImpuestosOdoo,    
            monto_igtf_3: montoIgtf3Real,            
            monto_total_pagar: totalFinalAPagar, 
            es_divisa: pagoEnDivisas,
            
            lineas: orderLines.map(line => ({
                producto: line.get_product() ? (line.get_product().display_name || "Artículo") : "Artículo",
                precio: line.get_unit_price() || 0,
                cantidad: line.get_quantity() || 0,
            }))
        };

        try {
            const urlDestino = config.fiscal_proxy_url ? config.fiscal_proxy_url.trim() : "http://localhost:5000/fiscal";
            await fetch(urlDestino, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payloadUniversal)
            });
            return super.validateOrder(...arguments);
        } catch (error) {
            return super.validateOrder(...arguments);
        }
    }
});
