from odoo.tests.common import SavepointCase


class TestInventoryTurnover(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.location = cls.env["stock.location"].search([("usage", "=", "internal")], limit=1)

    def test_compute_returns_action(self):
        wizard = self.env["inventory.turnover.wizard"].create(
            {
                "date_from": "2026-01-01",
                "date_to": "2026-12-31",
                "location_id": self.location.id,
                "top_n": 5,
                "low_turnover_threshold": 1.0,
            }
        )
        result = wizard.action_compute()
        self.assertEqual(result.get("res_model"), "inventory.turnover.wizard")
