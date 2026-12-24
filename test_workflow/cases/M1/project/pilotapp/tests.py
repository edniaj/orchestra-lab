from django.contrib.auth import get_user_model
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .confirmations import Confirmation, deliveries
from .models import LineItem, Order
from .routing import STORES


class SupportConsoleTests(TransactionTestCase):
    databases = {"default", "other"}

    def setUp(self):
        deliveries.clear()
        self.addCleanup(deliveries.clear)
        self.url = reverse("admin:pilotapp_order_change", args=[12])
        self.staff = {}
        for host, alias in STORES.items():
            user = get_user_model().objects.db_manager(alias).create_superuser("ops")
            self.staff[alias] = Client(HTTP_HOST=host)
            self.staff[alias].force_login(user)
            Order.objects.using(alias).create(
                pk=12,
                reference="SO-" + alias,
                delivery_note="Ring bell",
                shipping_cents=50,
                total_cents=400,
            )
            LineItem.objects.using(alias).create(
                pk=5, order_id=12, sku="TEA", quantity=2, unit_cents=175
            )
        self.edit = {
            "delivery_note": "Leave at desk",
            "shipping_cents": "70",
            "items-TOTAL_FORMS": "2",
            "items-INITIAL_FORMS": "1",
            "items-0-id": "5",
            "items-0-order": "12",
            "items-0-sku": "TEA",
            "items-0-quantity": "3",
            "items-0-unit_cents": "175",
            "items-1-id": "",
            "items-1-order": "12",
            "items-1-sku": "MUG",
            "items-1-quantity": "1",
            "items-1-unit_cents": "220",
            "_save": "Save",
        }

    def test_staff_see_their_own_order_and_items(self):
        for alias, client in self.staff.items():
            with self.subTest(alias=alias):
                response = client.get(self.url)
                self.assertContains(response, "SO-" + alias)
                self.assertContains(response, 'name="items-0-quantity"')
                self.assertContains(response, 'value="TEA"')
        self.assertEqual(deliveries, [])

    def test_sign_in_required(self):
        response = Client(HTTP_HOST="north.test").post(self.url, self.edit)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("admin:login")))
        self.assertEqual(Order.objects.get(pk=12).total_cents, 400)
        self.assertEqual(deliveries, [])

    def test_required_delivery_note(self):
        self.edit["delivery_note"] = ""
        response = self.staff["default"].post(self.url, self.edit)
        self.assertEqual(response.status_code, 200)
        self.assertIn("delivery_note", response.context["adminform"].form.errors)
        self.assertContains(response, 'value="MUG"')
        self.assertEqual(Order.objects.get(pk=12).delivery_note, "Ring bell")
        self.assertEqual(LineItem.objects.count(), 1)
        self.assertEqual(deliveries, [])

    def test_north_order_adds_an_item_and_changes_quantity(self):
        response = self.staff["default"].post(self.url, self.edit)
        self.assertRedirects(
            response,
            reverse("admin:pilotapp_order_changelist"),
            fetch_redirect_response=False,
        )
        order = Order.objects.get(pk=12)
        self.assertEqual(order.delivery_note, "Leave at desk")
        self.assertEqual(order.total_cents, 815)
        self.assertCountEqual(
            order.items.values_list("sku", "quantity"), [("TEA", 3), ("MUG", 1)]
        )
        self.assertEqual(deliveries, [Confirmation("default", 12, 815)])
