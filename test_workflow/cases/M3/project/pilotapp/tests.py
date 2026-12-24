from django.db import IntegrityError, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from .models import Item, Stock


class CatalogTests(TestCase):
    databases = {"default", "other"}

    def test_store_scope(self):
        for alias in self.databases:
            catalog = Item.objects.using(alias)
            item = catalog.create(store="central", sku="C-38", title="Mug")
            Stock.objects.using(alias).create(item=item, bin="A", units=5)
            catalog.create(store="outlet", sku="C-38", title="Small mug")
            with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                catalog.create(store="central", sku="C-38", title="Plate")
            self.assertEqual(item.stock_set.using(alias).get().units, 5)


class RolloutTests(TransactionTestCase):
    def migrate(self, version):
        executor = MigrationExecutor(connections["default"])
        state = executor.migrate([("pilotapp", version)])
        return state.apps.get_model("pilotapp", "Item")

    def test_edit_during_the_copy(self):
        self.addCleanup(self.migrate, "0004_cutover")
        Catalog = self.migrate("0002_expand")
        item = Catalog.objects.create(
            store="central", title="Mug", code="C-38", sku="C-38"
        )
        Catalog.objects.filter(pk=item.pk).update(code="C-39")
        self.migrate("0004_cutover")
        self.assertEqual(Item.objects.get(pk=item.pk).sku, "C-39")
