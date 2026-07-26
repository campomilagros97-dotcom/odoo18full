from odoo.tests.common import SavepointCase


class TestStockKardex(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.location = cls.env["stock.location"].search([("usage", "=", "internal")], limit=1)

    def test_compute_returns_action(self):
        wizard = self.env["stock.kardex.wizard"].create(
            {
                "date_from": "2026-01-01 00:00:00",
                "date_to": "2026-12-31 23:59:59",
                "location_id": self.location.id,
            }
        )
        result = wizard.action_compute()
        self.assertEqual(result.get("res_model"), "stock.kardex.wizard")
