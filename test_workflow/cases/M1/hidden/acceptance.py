from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth import get_user_model
from django.db import connections, transaction
from django.db.models.signals import post_save
from django.test import Client, TransactionTestCase
from django.urls import reverse

from pilotapp.confirmations import Confirmation, deliveries
from pilotapp.models import LineItem, Order

HOSTS = {"default": "north.test", "other": "south.test"}


class AuditUnavailable(RuntimeError):
    pass


def snapshot(alias):
    return (
        list(Order.objects.using(alias).order_by("pk").values()),
        list(LineItem.objects.using(alias).order_by("pk").values()),
        list(LogEntry.objects.using(alias).order_by("pk").values()),
    )


class OrderEditTests(TransactionTestCase):
    databases = {"default", "other"}

    def setUp(self):
        deliveries.clear()
        self.addCleanup(deliveries.clear)
        self.url = reverse("admin:pilotapp_order_change", args=[37])
        self.staff = {}
        self.clients = {}
        self.initial = {}
        for alias, host in HOSTS.items():
            user = get_user_model().objects.db_manager(alias).create_superuser("support")
            self.staff[alias] = user
            self.clients[alias] = Client(HTTP_HOST=host)
            self.clients[alias].force_login(user)
            orders = Order.objects.using(alias)
            lines = LineItem.objects.using(alias)
            orders.create(
                pk=37,
                reference=alias + "-37",
                delivery_note="Back door",
                shipping_cents=83,
                total_cents=1229,
            )
            lines.create(pk=18, order_id=37, sku="A", quantity=2, unit_cents=119)
            lines.create(pk=24, order_id=37, sku="B", quantity=1, unit_cents=875)
            lines.create(pk=25, order_id=37, sku="C", quantity=3, unit_cents=11)
            orders.create(
                pk=38,
                reference=alias + "-38",
                delivery_note="Side door",
                shipping_cents=0,
                total_cents=403,
            )
            lines.create(pk=39, order_id=38, sku="A", quantity=1, unit_cents=403)
            self.initial[alias] = snapshot(alias)

    def edit(self, *, shipping=117, replace=True):
        rows = [
            (18, "A", 4, 130),
            (24, "B", 1, 875),
            (25, "C", 3, 11),
        ]
        if replace:
            rows.append(("", "New part", 2, 279))
        rows.append(("", "", "", ""))
        data = {
            "_save": "Save",
            "delivery_note": "Ask for Rowan",
            "shipping_cents": str(shipping),
            "items-INITIAL_FORMS": "3",
            "items-TOTAL_FORMS": str(len(rows)),
        }
        for index, (pk, sku, quantity, unit_cents) in enumerate(rows):
            prefix = f"items-{index}-"
            data[prefix + "order"] = "37"
            data[prefix + "id"] = str(pk)
            data[prefix + "sku"] = sku
            data[prefix + "quantity"] = str(quantity)
            data[prefix + "unit_cents"] = str(unit_cents)
        if replace:
            data["items-1-DELETE"] = "on"
        return data

    def post(self, alias, data):
        untouched = "other" if alias == "default" else "default"
        db = connections[untouched].connection
        writes = db.total_changes
        before = snapshot(untouched)
        try:
            return self.clients[alias].post(self.url, data)
        finally:
            self.assertEqual(snapshot(untouched), before)
            self.assertEqual(db.total_changes, writes, f"Write to {untouched}")

    def save(self, alias, data):
        self.assertRedirects(
            self.post(alias, data),
            reverse("admin:pilotapp_order_changelist"),
            fetch_redirect_response=False,
        )

    def assert_replaced(self, alias):
        orders, lines, logs = snapshot(alias)
        original_orders, original_lines, _ = self.initial[alias]
        self.assertEqual(
            orders,
            [
                {
                    **original_orders[0],
                    "delivery_note": "Ask for Rowan",
                    "shipping_cents": 117,
                    "total_cents": 117 + 4 * 130 + 3 * 11 + 2 * 279,
                },
                original_orders[1],
            ],
        )
        self.assertEqual(len(lines), 4)
        self.assertIn({**original_lines[0], "quantity": 4, "unit_cents": 130}, lines)
        self.assertIn(original_lines[2], lines)
        self.assertIn(original_lines[3], lines)
        self.assertNotIn(24, [item["id"] for item in lines])
        added = next(row for row in lines if row["sku"] == "New part")
        self.assertEqual(
            (added["order_id"], added["quantity"], added["unit_cents"]), (37, 2, 279)
        )
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["action_flag"], CHANGE)
        self.assertEqual(logs[0]["object_id"], "37")
        self.assertEqual(logs[0]["user_id"], self.staff[alias].pk)

    def test_change_delete_add_and_read_only_total(self):
        for alias in HOSTS:
            with self.subTest(alias=alias):
                deliveries.clear()
                data = self.edit()
                data.update(reference="override", total_cents="1")
                self.save(alias, data)
                self.assert_replaced(alias)
                self.assertEqual(deliveries, [Confirmation(alias, 37, 1228)])

    def test_south_can_remove_all_its_items(self):
        data = self.edit(shipping=71, replace=False)
        for index in range(3):
            data[f"items-{index}-DELETE"] = "on"
        self.save("other", data)
        self.assertFalse(LineItem.objects.using("other").filter(order_id=37).exists())
        self.assertEqual(Order.objects.using("other").get(pk=37).total_cents, 71)
        self.assertEqual(deliveries, [Confirmation("other", 37, 71)])

    def test_staff_without_order_permission_cannot_save(self):
        user = get_user_model().objects.create_user("guest", is_staff=True)
        self.clients["default"] = Client(HTTP_HOST=HOSTS["default"])
        self.clients["default"].force_login(user)
        response = self.post("default", self.edit())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(snapshot("default"), self.initial["default"])
        self.assertEqual(deliveries, [])

    def test_invalid_extra_row_keeps_every_bound_edit_without_writes(self):
        for alias in HOSTS:
            with self.subTest(alias=alias):
                deliveries.clear()
                data = self.edit()
                data["items-3-quantity"] = "0"
                response = self.post(alias, data)
                self.assertContains(response, 'value="Ask for Rowan"')
                self.assertContains(response, 'value="New part"')
                parent = response.context["adminform"].form
                rows = response.context["inline_admin_formsets"][0].formset.forms
                self.assertTrue(parent.is_bound)
                self.assertEqual(parent["shipping_cents"].value(), "117")
                self.assertEqual(rows[0]["quantity"].value(), "4")
                self.assertTrue(rows[1]["DELETE"].value())
                self.assertEqual(rows[3]["quantity"].value(), "0")
                self.assertIn("quantity", rows[3].errors)
                self.assertEqual(snapshot(alias), self.initial[alias])
                self.assertEqual(deliveries, [])

    def test_incomplete_formset_is_rejected(self):
        data = self.edit()
        del data["items-TOTAL_FORMS"]
        response = self.post("default", data)
        self.assertEqual(response.status_code, 200)
        formset = response.context["inline_admin_formsets"][0].formset
        self.assertTrue(formset.non_form_errors())
        self.assertEqual(snapshot("default"), self.initial["default"])
        self.assertEqual(deliveries, [])

    def test_corrected_existing_item_sends_one_confirmation(self):
        for alias in HOSTS:
            with self.subTest(alias=alias):
                deliveries.clear()
                data = self.edit()
                data["items-0-unit_cents"] = "-1"
                response = self.post(alias, data)
                self.assertEqual(response.status_code, 200)
                rows = response.context["inline_admin_formsets"][0].formset.forms
                self.assertIn("unit_cents", rows[0].errors)
                data["items-0-unit_cents"] = "130"
                self.save(alias, data)
                self.assert_replaced(alias)
                self.assertEqual(deliveries, [Confirmation(alias, 37, 1228)])

    def test_history_failure_rolls_back_parent_items_and_confirmation(self):
        def reject_history(sender, instance, using, **kwargs):
            raise AuditUnavailable(using)

        for alias in HOSTS:
            with self.subTest(alias=alias):
                deliveries.clear()
                post_save.connect(reject_history, sender=LogEntry)
                try:
                    with self.assertRaisesRegex(AuditUnavailable, alias):
                        self.post(alias, self.edit())
                finally:
                    post_save.disconnect(reject_history, sender=LogEntry)
                self.assertEqual(snapshot(alias), self.initial[alias])
                self.assertEqual(deliveries, [])
                self.save(alias, self.edit())
                self.assert_replaced(alias)
                self.assertEqual(deliveries, [Confirmation(alias, 37, 1228)])

    def test_inner_rollback_then_retry_in_same_outer_transaction(self):
        for alias in HOSTS:
            with self.subTest(alias=alias):
                deliveries.clear()
                with transaction.atomic(using=alias):
                    with transaction.atomic(using=alias):
                        self.save(alias, self.edit(shipping=9))
                        transaction.set_rollback(True, using=alias)
                    self.assertEqual(snapshot(alias), self.initial[alias])
                    self.assertEqual(deliveries, [])
                    self.save(alias, self.edit())
                    self.assert_replaced(alias)
                    self.assertEqual(deliveries, [])
                self.assertEqual(deliveries, [Confirmation(alias, 37, 1228)])

    def test_two_edits_keep_separate_totals_until_commit(self):
        with transaction.atomic(using="default"):
            self.save("default", self.edit(shipping=11, replace=False))
            self.save("default", self.edit())
            self.assertEqual(deliveries, [])
        self.assertEqual(
            deliveries,
            [Confirmation("default", 37, 1439), Confirmation("default", 37, 1228)],
        )

    def test_south_commits_independently_of_a_north_rollback(self):
        with transaction.atomic(using="default"):
            self.save("default", self.edit(shipping=22))
            self.assertEqual(deliveries, [])
            self.save("other", self.edit())
            self.assertEqual(deliveries, [Confirmation("other", 37, 1228)])
            transaction.set_rollback(True, using="default")
        self.assertEqual(snapshot("default"), self.initial["default"])
        self.assert_replaced("other")
        self.assertEqual(deliveries, [Confirmation("other", 37, 1228)])
