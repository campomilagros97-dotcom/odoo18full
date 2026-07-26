from odoo.exceptions import UserError
from odoo.tests.common import SavepointCase


class TestWorkshopPartsConsumption(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.partner = cls.env["res.partner"].create({"name": "Parts Client"})
        cls.vehicle = cls.env["workshop.vehicle"].create(
            {
                "plate": "PART-001",
                "internal_code": "WS-PART-001",
                "partner_id": cls.partner.id,
                "brand": "Yamaha",
                "model": "FZ",
                "year": 2024,
            }
        )
        cls.order = cls.env["workshop.service.order"].create({"vehicle_id": cls.vehicle.id})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Filtro de aceite",
                "detailed_type": "product",
                "is_storable": True,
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
        cls.order.workshop_warehouse_id = cls.workshop_warehouse
        cls.order.store_warehouse_id = cls.store_warehouse

    def test_consume_creates_done_stock_move(self):
        source_location = self.order.workshop_warehouse_id.lot_stock_id
        consume_location = self.company.workshop_consume_location_id
        self.env["stock.quant"]._update_available_quantity(self.product, source_location, 3.0)
        line = self.env["workshop.parts.consumption.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "quantity": 2.0,
                "source_location_id": source_location.id,
                "consume_location_id": consume_location.id,
            }
        )
        line.action_consume()
        self.assertEqual(line.state, "done")
        self.assertTrue(line.stock_move_id)
        self.assertEqual(line.stock_move_id.state, "done")
        self.assertEqual(line.stock_move_id.location_id, source_location)
        self.assertEqual(line.stock_move_id.location_dest_id, consume_location)

    def test_consume_raises_when_stock_is_insufficient(self):
        source_location = self.order.workshop_warehouse_id.lot_stock_id
        line = self.env["workshop.parts.consumption.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "quantity": 999.0,
                "source_location_id": source_location.id,
                "consume_location_id": self.company.workshop_consume_location_id.id,
            }
        )
        with self.assertRaises(UserError):
            line.action_consume()

    def test_create_internal_transfer_from_order(self):
        source_location = self.order.store_warehouse_id.lot_stock_id
        destination_location = self.order.workshop_warehouse_id.lot_stock_id
        self.env["stock.quant"]._update_available_quantity(self.product, source_location, 5.0)
        self.env["workshop.parts.consumption.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "quantity": 3.0,
                "source_location_id": destination_location.id,
                "consume_location_id": self.company.workshop_consume_location_id.id,
            }
        )
        action = self.order.action_create_internal_transfer()
        picking = self.env["stock.picking"].browse(action["res_id"])
        self.assertEqual(picking.workshop_service_order_id, self.order)
        picking.action_confirm()
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.button_validate()
        qty_in_workshop = self.env["stock.quant"]._get_available_quantity(
            self.product, destination_location
        )
        self.assertGreaterEqual(qty_in_workshop, 3.0)
