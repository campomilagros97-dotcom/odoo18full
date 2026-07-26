/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onMounted, onWillUnmount, useRef } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class FocusedBarcodeField extends Component {
    static template = "moto_barcode.FocusedBarcodeField";
    static props = { ...standardFieldProps };

    setup() {
        this.inputRef = useRef("input");
        this.state = useState({ isScannerActive: true });

        const checkFocus = () => {
            if (this.state.isScannerActive && this.inputRef.el) {
                if (document.activeElement !== this.inputRef.el) {
                    this.inputRef.el.focus();
                }
            }
        };

        onMounted(() => {
            // Revisa el foco 3 veces por segundo
            this.focusInterval = setInterval(checkFocus, 300);
        });

        onWillUnmount(() => {
            if (this.focusInterval) {
                clearInterval(this.focusInterval);
            }
        });
    }

    toggleScanner() {
        this.state.isScannerActive = !this.state.isScannerActive;
        if (this.state.isScannerActive && this.inputRef.el) {
            this.inputRef.el.focus();
        }
    }
    
    onChange(ev) {
        if (!this.props.readonly && this.props.record && this.props.record.update) {
            this.props.record.update({ [this.props.name]: ev.target.value });
        }
    }
}

export const focusedBarcodeField = {
    component: FocusedBarcodeField,
    supportedTypes: ["char"],
};

registry.category("fields").add("focused_barcode", focusedBarcodeField);
