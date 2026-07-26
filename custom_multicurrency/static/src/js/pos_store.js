/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    setup() {
        super.setup(...arguments);
        
        // Mantiene la actualización reactiva en la pantalla del cajero cada 800ms
        setInterval(() => {
            this.inyectar_tasas_venezuela_final();
        }, 800);
    },

    // 🔥 NUEVO INTERCEPTOR SEGURO PARA EL TECLADO NUMÉRICO EN DÓLARES 🔥
    // Interceptamos el método nativo que procesa la entrada de datos en el carrito
    async add_product(product, options) {
        // Recuperamos tu tasa de cambio real o usamos la de respaldo si no ha cargado
        const tasa = this.config?.tasa_bcv_real || 50.12;

        // Si el cajero introduce un precio personalizado a través de las opciones del POS, lo convertimos
        if (options && options.price !== undefined) {
            options.price = options.price * tasa;
        }

        return super.add_product(product, options);
    },

    inyectar_tasas_venezuela_final() {
        // Buscamos el contenedor del total exacto
        const contenedorTotal = document.querySelector('.order-summary .total, .order-summary, .product-screen .total');
        if (!contenedorTotal) return;

        // LEEMOS LOS DATOS REALES EXTRAÍDOS POR EL MÉTODO DE ODOO 18
        const bcv = this.config?.tasa_bcv_real || 50.12;
        const binance = this.config?.tasa_binance_real || 51.50;
        
        const currentOrder = this.get_order();
        const totalVES = currentOrder ? currentOrder.get_total_with_tax() : 0.0;

        // Aplicamos tu misma matemática exacta: total_ves / tasa
        const total_eq_usd = bcv > 0 ? (totalVES / bcv).toFixed(2) : "0.00";
        const total_eq_usdt = binance > 0 ? (totalVES / binance).toFixed(2) : "0.00";

        // Si el recuadro ya existe en pantalla, actualizamos los textos vivos para evitar parpadeos
        if (document.getElementById('caja_tasas_venezuela')) {
            document.getElementById('monto_bcv_live').innerText = "$ " + total_eq_usd;
            document.getElementById('monto_binance_live').innerText = "$ " + total_eq_usdt;
            return;
        }

        // Si no existe, creamos el bloque mostrando tus equivalencias con los nombres correctos
        const cajaTasas = document.createElement('div');
        cajaTasas.id = 'caja_tasas_venezuela';
        cajaTasas.style.cssText = "padding: 6px 0px; font-size: 13px; font-family: sans-serif; color: #555; border-top: 1px dashed #ccc; margin-top: 6px; width: 100%; display: block;";
        
        cajaTasas.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px;">
                <span style="font-size: 12px; color: #666;">Total EQ USD (BCV: ${bcv.toFixed(2)}):</span>
                <span id="monto_bcv_live" style="font-weight: bold; color: #212529;">$ ${total_eq_usd}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 12px; color: #666;">Total EQ USDT (Binance: ${binance.toFixed(2)}):</span>
                <span id="monto_binance_live" style="font-weight: bold; color: #212529;">$ ${total_eq_usdt}</span>
            </div>
        `;

        contenedorTotal.insertAdjacentElement('afterend', cajaTasas);
    }
});
