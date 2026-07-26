/** @odoo-module **/

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async _processData(pos_data) {
        // 1. Le permitimos al framework core de Odoo 18 procesar los modelos base
        await super._processData(...arguments);
        
        // 2. EXTRAEMOS LA TASAS EN VIVO DE TU MODULO REAL: custom_multicurrency
        // Mapeamos los campos reales de José Acosta para que la memoria del POS los asimile
        const tasaModel = pos_data["custom_multicurrency.tasa"] || pos_data["tasa.taller"] || [];
        if (tasaModel.length > 0) {
            this.custom_tasa_bcv = tasaModel[0].tasa_bcv || tasaModel[0].rate || 1.0;
            this.custom_tasa_binance = tasaModel[0].tasa_binance || tasaModel[0].rate || 1.0;
        } else {
            // Respaldos fisicos si el panel viene vacio en frio
            this.custom_tasa_bcv = 50.12;
            this.custom_tasa_binance = 51.50;
        }
    }
});
