from odoo.tests.common import TransactionCase


class TestWorkshopServiceOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Moto Client"})
        cls.vehicle = cls.env["workshop.vehicle"].create(
            {
                "plate": "ABC123",
                "internal_code": "MOTO-001",
                "partner_id": cls.partner.id,
                "brand": "Yamaha",
                "model": "XTZ",
                "year": 2022,
            }
        )

    def test_service_order_has_reference(self):
        order = self.env["workshop.service.order"].create({"vehicle_id": self.vehicle.id})
        self.assertTrue(order.name.startswith("WSO/"))

    def test_service_order_vehicle_label_is_not_technical_name(self):
        order = self.env["workshop.service.order"].create({"vehicle_id": self.vehicle.id})

        self.assertNotIn("workshop.vehicle,", order.vehicle_id.display_name)
        self.assertEqual(order.vehicle_id.display_name, "ABC123")
