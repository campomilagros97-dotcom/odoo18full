/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, useRef, onMounted } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class SignaturePadField extends Component {
    static template = "moto_sign.SignaturePadField";
    static props = { ...standardFieldProps };

    setup() {
        this.canvasRef = useRef("canvas");
        this.state = useState({ isEmpty: true });
        this.isDrawing = false;

        onMounted(() => {
            const canvas = this.canvasRef.el;
            if (!canvas) return;

            canvas.width = canvas.offsetWidth;
            canvas.height = 200;

            const ctx = canvas.getContext("2d");
            ctx.strokeStyle = "#1a1a2e";
            ctx.lineWidth = 2.5;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";

            // Fill white background
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, canvas.width, canvas.height);

            // Draw baseline guide
            ctx.beginPath();
            ctx.strokeStyle = "#e0e0e0";
            ctx.lineWidth = 1;
            ctx.moveTo(20, 160);
            ctx.lineTo(canvas.width - 20, 160);
            ctx.stroke();

            // Reset drawing style
            ctx.strokeStyle = "#1a1a2e";
            ctx.lineWidth = 2.5;

            // Mouse events
            canvas.addEventListener("mousedown", (e) => this.startDraw(e));
            canvas.addEventListener("mousemove", (e) => this.draw(e));
            canvas.addEventListener("mouseup", () => this.stopDraw());
            canvas.addEventListener("mouseleave", () => this.stopDraw());

            // Touch events (tablet/phone)
            canvas.addEventListener("touchstart", (e) => {
                e.preventDefault();
                this.startDraw(e.touches[0]);
            });
            canvas.addEventListener("touchmove", (e) => {
                e.preventDefault();
                this.draw(e.touches[0]);
            });
            canvas.addEventListener("touchend", () => this.stopDraw());
        });
    }

    getPos(e) {
        const canvas = this.canvasRef.el;
        const rect = canvas.getBoundingClientRect();
        return {
            x: e.clientX - rect.left,
            y: e.clientY - rect.top,
        };
    }

    startDraw(e) {
        this.isDrawing = true;
        const pos = this.getPos(e);
        const ctx = this.canvasRef.el.getContext("2d");
        ctx.beginPath();
        ctx.moveTo(pos.x, pos.y);
    }

    draw(e) {
        if (!this.isDrawing) return;
        const pos = this.getPos(e);
        const ctx = this.canvasRef.el.getContext("2d");
        ctx.lineTo(pos.x, pos.y);
        ctx.stroke();
        this.state.isEmpty = false;
    }

    stopDraw() {
        this.isDrawing = false;
    }

    clearCanvas() {
        const canvas = this.canvasRef.el;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        // Redraw baseline
        ctx.beginPath();
        ctx.strokeStyle = "#e0e0e0";
        ctx.lineWidth = 1;
        ctx.moveTo(20, 160);
        ctx.lineTo(canvas.width - 20, 160);
        ctx.stroke();

        ctx.strokeStyle = "#1a1a2e";
        ctx.lineWidth = 2.5;
        this.state.isEmpty = true;
    }

    saveSignature() {
        if (this.state.isEmpty) return;
        const canvas = this.canvasRef.el;
        const dataURL = canvas.toDataURL("image/png");
        // Strip the "data:image/png;base64," prefix
        const base64 = dataURL.split(",")[1];
        
        if (!this.props.readonly && this.props.record && this.props.record.update) {
            this.props.record.update({ [this.props.name]: base64 });
        }
    }
}

export const signaturePadField = {
    component: SignaturePadField,
    supportedTypes: ["binary"],
};

registry.category("fields").add("signature_pad", signaturePadField);
