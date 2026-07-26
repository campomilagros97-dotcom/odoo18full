from odoo.tests.common import SavepointCase


class TestWorkshopLabor(SavepointCase):
    def test_models_exist(self):
        self.assertIn("workshop.labor.line", self.env)
        self.assertIn("workshop.profitability.wizard", self.env)
