from odoo.exceptions import UserError
from odoo.tests.common import SavepointCase


class TestWorkshopServiceBilling(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.partner = cls.env["res.partner"].create({"name": "Billing Client"})
        cls.vehicle = cls.env["workshop.vehicle"].create(
            {
                "plate": "BILL-001",
                "internal_code": "WS-BILL-001",
                "partner_id": cls.partner.id,
                "brand": "Honda",
                "model": "CBR",
                "year": 2023,
            }
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Pastilla de freno",
                "detailed_type": "product",
                "is_storable": True,
                "list_price": 25.0,
                "standard_price": 10.0,
            }
        )
        cls.workshop_warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.company.id)], limit=1
        )
        cls.store_warehouse = cls.workshop_warehouse
        cls.consume_location = cls.env["stock.location"].search(
            [("usage", "in", ("inventory", "production"))], limit=1
        )
        cls.company.workshop_warehouse_id = cls.workshop_warehouse
        cls.company.store_warehouse_id = cls.store_warehouse
        cls.company.workshop_consume_location_id = cls.consume_location

    def test_new_fields_exist_on_service_order(self):
        order = self.env["workshop.service.order"].create({"vehicle_id": self.vehicle.id})
        self.assertEqual(order.billing_route, "direct_invoice")
        self.assertEqual(order.mechanic_status, "pending")
        self.assertEqual(order.payment_status, "no_invoice")

    def test_pre_delivery_validation_requires_checklist(self):
        order = self.env["workshop.service.order"].create({"vehicle_id": self.vehicle.id})
        order.action_receive()
        order.action_diagnose()
        order.action_start()
        order.action_mark_done()
        with self.assertRaises(UserError):
            order.action_validate_pre_delivery()

    def test_direct_invoice_route_bills_consumed_parts(self):
        order = self.env["workshop.service.order"].create({"vehicle_id": self.vehicle.id})
        order.workshop_warehouse_id = self.workshop_warehouse
        order.store_warehouse_id = self.store_warehouse
        source_location = order.workshop_warehouse_id.lot_stock_id
        consume_location = self.consume_location
        self.env["stock.quant"]._update_available_quantity(self.product, source_location, 2.0)
        part_line = self.env["workshop.parts.consumption.line"].create(
            {
                "order_id": order.id,
                "product_id": self.product.id,
                "quantity": 1.0,
                "source_location_id": source_location.id,
                "consume_location_id": consume_location.id,
            }
        )
        part_line.action_consume()
        order.action_receive()
        order.action_diagnose()
        order.action_start()
        order.action_mark_done()
        order.mechanic_status = "ready_for_delivery"
        order.action_validate_pre_delivery()
        action = order.action_create_billing_document()
        invoice = self.env["account.move"].browse(action["res_id"])
        self.assertEqual(invoice.move_type, "out_invoice")
        self.assertTrue(invoice.invoice_line_ids.filtered(lambda line: line.product_id == self.product))
        self.assertFalse(
            self.env["stock.move"].search_count(
                [("origin", "=", order.name), ("id", "!=", part_line.stock_move_id.id)]
            )
        )

    def test_sale_order_route_with_consumed_parts_is_blocked(self):
        order = self.env["workshop.service.order"].create(
            {"vehicle_id": self.vehicle.id, "billing_route": "sale_order"}
        )
        order.workshop_warehouse_id = self.workshop_warehouse
        order.store_warehouse_id = self.store_warehouse
        source_location = order.workshop_warehouse_id.lot_stock_id
        consume_location = self.consume_location
        self.env["stock.quant"]._update_available_quantity(self.product, source_location, 1.0)
        part_line = self.env["workshop.parts.consumption.line"].create(
            {
                "order_id": order.id,
                "product_id": self.product.id,
                "quantity": 1.0,
                "source_location_id": source_location.id,
                "consume_location_id": consume_location.id,
            }
        )
        part_line.action_consume()
        order.action_receive()
        order.action_diagnose()
        order.action_start()
        order.action_mark_done()
        order.mechanic_status = "ready_for_delivery"
        order.action_validate_pre_delivery()
        with self.assertRaises(UserError):
            order.action_create_billing_document()
