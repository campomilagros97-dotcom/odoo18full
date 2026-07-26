from odoo.tests.common import SavepointCase


class TestWorkshopServiceHistory(SavepointCase):
    def test_wizard_model_exists(self):
        self.assertIn("workshop.service.history.wizard", self.env)
