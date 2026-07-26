/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { ListController } from "@web/views/list/list_controller";

patch(ListController.prototype, {
    getStaticActionMenuItems() {
        const items = super.getStaticActionMenuItems();
        items.printPdf = {
            isAvailable: () => this.isExportEnable,
            sequence: 15,
            icon: "fa fa-file-pdf-o",
            description: _t("Print to PDF"),
            callback: () => this.onPrintListPdf(),
        };
        return items;
    },
    async onPrintListPdf() {
        await this.downloadExport(this.defaultExportList, false, "pdf");
    },
});
