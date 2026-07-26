from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user


class TestWorkshopVehicleProfile(TransactionCase):
    def test_vehicle_model_exists(self):
        self.assertIn("workshop.vehicle", self.env)
        self.assertIn("plate", self.env["workshop.vehicle"]._fields)

    def test_vehicle_display_name_is_human_readable(self):
        partner = self.env["res.partner"].create({"name": "Cliente Test"})
        vehicle = self.env["workshop.vehicle"].create(
            {
                "plate": "ZZZ123",
                "internal_code": "MOTO-999",
                "partner_id": partner.id,
                "brand": "Suzuki",
                "model": "GN125",
            }
        )

        self.assertEqual(vehicle.display_name, "ZZZ123")

    def test_workshop_role_wizard_manager_can_assign_mechanic(self):
        manager = new_test_user(
            self.env,
            "ws_manager_test",
            groups="base.group_user,workshop_vehicle_profile.group_workshop_manager",
        )
        employee = new_test_user(self.env, "ws_employee_test", groups="base.group_user")
        wizard = (
            self.env["workshop.user.role.wizard"]
            .with_user(manager)
            .create(
                {
                    "user_ids": [Command.set(employee.ids)],
                    "group_mechanic": True,
                    "group_advisor": False,
                    "group_manager": False,
                }
            )
        )
        wizard.action_apply()
        self.assertTrue(
            employee.has_group("workshop_vehicle_profile.group_workshop_mechanic")
        )
        self.assertFalse(
            employee.has_group("workshop_vehicle_profile.group_workshop_advisor")
        )

    def test_workshop_role_wizard_can_combine_advisor_and_mechanic(self):
        manager = new_test_user(
            self.env,
            "ws_manager_combo",
            groups="base.group_user,workshop_vehicle_profile.group_workshop_manager",
        )
        employee = new_test_user(self.env, "ws_employee_combo", groups="base.group_user")
        self.env["workshop.user.role.wizard"].with_user(manager).create(
            {
                "user_ids": [Command.set(employee.ids)],
                "group_advisor": True,
                "group_mechanic": True,
                "group_manager": False,
            }
        ).action_apply()
        self.assertTrue(
            employee.has_group("workshop_vehicle_profile.group_workshop_advisor")
        )
        self.assertTrue(
            employee.has_group("workshop_vehicle_profile.group_workshop_mechanic")
        )

    def test_workshop_role_wizard_mechanic_cannot_open(self):
        mechanic = new_test_user(
            self.env,
            "ws_mechanic_test",
            groups="base.group_user,workshop_vehicle_profile.group_workshop_mechanic",
        )
        employee = new_test_user(self.env, "ws_employee2_test", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.env["workshop.user.role.wizard"].with_user(mechanic).create(
                {
                    "user_ids": [Command.set(employee.ids)],
                    "group_advisor": True,
                }
            )
