/** @odoo-module **/

import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    
    async addNewPaymentLine(paymentMethod) {
        const result = await super.addNewPaymentLine(...arguments);
        this.recalculateIGTF();
        return result;
    },

    deletePaymentLine(line) {
        const result = super.deletePaymentLine(...arguments);
        this.recalculateIGTF();
        return result;
    },

    updateSelectedPaymentline(amount = false) {
        const result = super.updateSelectedPaymentline(...arguments);
        this.recalculateIGTF();
        return result;
    },

    recalculateIGTF() {
        const order = this.currentOrder;
        if (!order) return;

        let aplicarIgtf = false;
        const paymentLines = order.payment_ids || [];
        
        // 1. Escaneamos si el cajero seleccionó al menos un método que use divisa
        for (let line of paymentLines) {
            if (line.payment_method_id && line.payment_method_id.apply_igtf) {
                aplicarIgtf = true;
                break;
            }
        }

        let igtfTotal = 0;
        if (aplicarIgtf) {
            // 2. CAMBIO DEFENSIVO: Jalamos el subtotal neto real de los productos (Siempre da 10.000,00 o 20.000,00)
            // Esto ignora por completo el monto bruto digitado por el cajero y evita que el IVA contamine la operación
            const subtotalNetoProductos = order.get_total_without_tax() || 0;
            
            // Multiplicamos el 3% estricto sobre la base pura de la mercancía (10.000 * 0.03 = 300,00)
            igtfTotal = subtotalNetoProductos * 0.03;
        }

        // Forzamos el guardado del valor limpio en la orden
        order.igtf_amount = igtfTotal;
    }
});
