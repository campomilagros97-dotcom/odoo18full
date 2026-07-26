/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { onMounted } from "@odoo/owl";

patch(ProductScreen.prototype, {
    setup() {
        super.setup(...arguments);
        onMounted(() => {
            // Fuerza la busqueda periodica de la barra de busqueda nativa del POS para mantener el input enfocado
            this.focusInterval = setInterval(() => {
                // Previene secuestrar el foco si el usuario esta deliberadamente escribiendo en un popup, modal o backend
                const isPopupOpen = document.querySelector('.popup, .modal');
                if (isPopupOpen) return;

                const searchInput = document.querySelector('.barcode-focus-input, .pos-search-bar input, .product-screen .search-box input');
                if (searchInput && document.activeElement !== searchInput) {
                    searchInput.focus();
                }
            }, 1000); // 1 vez cada segundo
        });
    },

    destroy() {
        if (this.focusInterval) {
            clearInterval(this.focusInterval);
        }
        super.destroy(...arguments);
    }
});
