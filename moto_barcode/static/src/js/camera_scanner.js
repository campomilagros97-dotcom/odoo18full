/** @odoo-module **/

import { Component, useState, onMounted, useRef, useEffect } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";

export class CameraScannerPopup extends Component {
    static template = "moto_barcode.CameraScannerPopup";
    
    setup() {
        this.pos = useService("pos");
        this.notification = useService("notification");
        this.videoRef = useRef("videoCanvas");
        this.state = useState({
            top: 100,
            left: 100,
            isDragging: false,
        });

        // Lógica de Draggable
        this.pos_x = 0;
        this.pos_y = 0;

        // Reaccionar a cambios en la visibilidad (prop isActive)
        onMounted(() => {
            if (this.props.isActive) {
                this.startCamera();
            }
        });

        // useEffect para manejar el ciclo de vida de la cámara basado en props
        useEffect(
            (isActive) => {
                if (isActive) {
                    this.startCamera();
                } else {
                    this.stopCamera();
                }
            },
            () => [this.props.isActive]
        );
    }

    async startCamera() {
        try {
            // Asegurarse de que el elemento existe antes de asignar
            if (!this.videoRef.el) return;
            const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
            this.videoRef.el.srcObject = stream;
            this.videoStream = stream;
        } catch (err) {
            this.notification.add("Error al acceder a la cámara: " + err, { type: "danger" });
            if (this.props.onClose) this.props.onClose();
        }
    }

    stopCamera() {
        if (this.videoStream) {
            this.videoStream.getTracks().forEach(track => track.stop());
            this.videoStream = null;
        }
    }

    // Handlers para mover la ventana
    onMouseDown(ev) {
        this.state.isDragging = true;
        this.pos_x = ev.clientX - this.state.left;
        this.pos_y = ev.clientY - this.state.top;
        
        const onMouseMove = (moveEv) => {
            if (this.state.isDragging) {
                this.state.left = moveEv.clientX - this.pos_x;
                this.state.top = moveEv.clientY - this.pos_y;
            }
        };

        const onMouseUp = () => {
            this.state.isDragging = false;
            window.removeEventListener("mousemove", onMouseMove);
            window.removeEventListener("mouseup", onMouseUp);
        };

        window.addEventListener("mousemove", onMouseMove);
        window.addEventListener("mouseup", onMouseUp);
    }
}

// Inyectamos el componente en el POS (opcionalmente)
// registry.category("pos_screens").add("CameraScanner", CameraScannerPopup);
