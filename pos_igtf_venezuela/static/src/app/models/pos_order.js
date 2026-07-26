/** @odoo-module **/

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    get_igtf_amount() {
        let total = 0;
        const paymentLines = this.payment_ids || [];
        for (const line of paymentLines) {
            if (line.payment_method_id && line.payment_method_id.apply_igtf) {
                total += line.amount * 0.03;
            }
        }
        return total;
    },

    get_igtf_tax_name() {
        const igtfTaxId = this.config.igtf_tax_id;
        if (!igtfTaxId) return "IGTF 3%";
        const taxes = this.models['account.tax'].getAll();
        const igtfTax = taxes.find(t => t.id === igtfTaxId);
        return igtfTax ? (igtfTax.description || igtfTax.name) : "IGTF 3%";
    },

    get_total_with_tax() {
        return super.get_total_with_tax() + this.get_igtf_amount();
    },

    get_tax_details() {
        const details = super.get_tax_details();
        const igtfAmount = this.get_igtf_amount();
        if (igtfAmount > 0) {
            const taxName = this.get_igtf_tax_name();
            
            // ADAPTACIÓN DE PRECISIÓN: Apuntamos estrictamente al modelo real de tu custom_multicurrency
            // Se usa el operador ?. y una busqueda en caliente por los parametros del sistema
            const configs = this.models['custom_multicurrency.tasa']?.getAll() || this.models['tasa.taller']?.getAll() || [];
            const rate = configs.length > 0 ? (configs[0].tasa_bcv || configs[0].rate || 1) : 1;
            
            details.push({
                name: taxName + " (" + (igtfAmount / rate).toFixed(2) + " USD)",
                amount: igtfAmount,
                tax: null,
            });
        }
        return details;
    }
});
