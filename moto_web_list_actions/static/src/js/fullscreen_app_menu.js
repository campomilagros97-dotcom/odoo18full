/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Component, onMounted, onWillUnmount, useState } from "@odoo/owl";
import { rpc } from "@web/core/network/rpc";

export class FullscreenAppMenu extends Component {
    static template = "moto_web_list_actions.FullscreenAppMenu";

    setup() {
        this.menuService = useService("menu");
        this.state = useState({
            enabled: false,
            open: false,
            query: "",
            apps: [],
        });
        this.handleEsc = (ev) => {
            if (ev.key === "Escape" && this.state.open) {
                this.closeMenu();
            }
        };
        onMounted(async () => {
            try {
                const result = await rpc(
                    "/moto_web_list_actions/fullscreen_app_menu_enabled",
                    {}
                );
                this.state.enabled = !!(result && result.enabled);
            } catch (error) {
                this.state.enabled = false;
                console.warn("Fullscreen app menu config fetch failed", error);
            }
            const allApps = this.menuService.getApps ? this.menuService.getApps() : [];
            this.state.apps = Array.isArray(allApps) ? allApps : [];
            document.addEventListener("keydown", this.handleEsc);
        });
        onWillUnmount(() => {
            document.removeEventListener("keydown", this.handleEsc);
        });
    }

    get apps() {
        const query = (this.state.query || "").trim().toLowerCase();
        if (!query) {
            return this.state.apps;
        }
        return this.state.apps.filter((app) =>
            (app.name || "").toLowerCase().includes(query)
        );
    }

    toggleMenu() {
        this.state.open = !this.state.open;
        if (!this.state.open) {
            this.state.query = "";
        }
    }

    closeMenu() {
        this.state.open = false;
        this.state.query = "";
    }

    openApp(app) {
        if (this.menuService.selectMenu) {
            this.menuService.selectMenu(app);
        }
        this.closeMenu();
    }

    onSearchInput(ev) {
        this.state.query = ev.target.value || "";
    }

    getAppIconUrl(app) {
        const webIconData = (app && app.webIconData) || "";
        if (webIconData) {
            if (webIconData.startsWith("data:image")) {
                return webIconData;
            }
            return `data:image/png;base64,${webIconData}`;
        }
        const webIcon = (app && app.webIcon) || "";
        if (webIcon) {
            return webIcon;
        }
        return "";
    }

    hasAppIcon(app) {
        return !!this.getAppIconUrl(app);
    }

    appIconStyle(app) {
        const iconUrl = this.getAppIconUrl(app);
        if (iconUrl) {
            return `background-image:url(${iconUrl})`;
        }
        return "";
    }
}

export const fullscreenAppMenuSystrayItem = {
    Component: FullscreenAppMenu,
};

registry
    .category("systray")
    .add("moto_web_list_actions.FullscreenAppMenu", fullscreenAppMenuSystrayItem, {
        sequence: 5,
    });
