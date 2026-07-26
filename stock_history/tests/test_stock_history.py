from odoo.tests.common import SavepointCase


class TestStockHistory(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.location = cls.env["stock.location"].search([("usage", "=", "internal")], limit=1)

    def test_compute_returns_action(self):
        wizard = self.env["stock.history.wizard"].create(
            {
                "as_of_date": "2026-01-01",
                "location_id": self.location.id,
            }
        )
        result = wizard.action_compute()
        self.assertEqual(result.get("res_model"), "stock.history.wizard")
