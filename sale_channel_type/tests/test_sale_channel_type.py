from odoo.tests.common import SavepointCase


class TestSaleChannelType(SavepointCase):
    def test_sale_type_field_exists(self):
        self.assertIn("sale_type", self.env["sale.order"]._fields)
        self.assertIn("sale_type", self.env["stock.move"]._fields)

    def test_profitability_wizard_has_both_channels(self):
        wizard = self.env["sale.channel.profitability.wizard"].create(
            {
                "date_from": "2026-01-01",
                "date_to": "2026-12-31",
            }
        )
        wizard.action_compute()
        channels = set(wizard.line_ids.mapped("sale_type"))
        self.assertEqual(channels, {"store", "workshop"})
