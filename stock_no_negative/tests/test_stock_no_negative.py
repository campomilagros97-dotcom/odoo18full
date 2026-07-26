from odoo.tests.common import SavepointCase


class TestStockNoNegative(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.StockMove = cls.env["stock.move"]

    def test_negative_check_method_exists(self):
        self.assertTrue(hasattr(self.StockMove, "_stock_no_negative_check"))
