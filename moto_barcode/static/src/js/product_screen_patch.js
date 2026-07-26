/** @odoo-module **/

import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { CameraScannerPopup } from "@moto_barcode/js/camera_scanner";
import { patch } from "@web/core/utils/patch";
import { onMounted, useState } from "@odoo/owl";

patch(ProductScreen.prototype, {
    setup() {
        super.setup();
        this.cameraState = useState({ isVisible: false });
    },

    openCameraScanner() {
        this.cameraState.isVisible = !this.cameraState.isVisible;
    }
});
