from django.apps import apps
from django.db import IntegrityError, connections, transaction
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.state import ProjectState
from django.test import TransactionTestCase

from pilotapp.models import Item, Stock

APP = "pilotapp"
LEGACY = "0001_initial"
EXPAND = "0002_expand"
BRIDGE = "0003_bridge"
LATEST = "0004_cutover"
RELEASES = [LEGACY, EXPAND, BRIDGE, LATEST]

# Rows have sparse primary keys. The last element is the expected business key.
ORIGINAL = [
    (3, "west", "Café", False, " K-01 "),
    (11, "west", "First edition", True, " K-01 "),
    (12, "west", "Second edition", True, " K-01 "),
    (31, "east", "Tea", False, " K-01 "),
    (47, "west", "Tea", False, " k-01 "),
    (68, "east", "Label", False, "東京'21"),
]
INVENTORY = [(4, 3, "A", 17), (19, 3, "B", 0), (35, 11, "C", 8), (90, 68, "A", 2)]


class StoppedAfterCommit(Exception):
    pass


def snapshot(alias):
    # Catch writes even when an overlapping primary key gets the same value.
    with connections[alias].cursor() as cursor:
        cursor.execute("PRAGMA schema_version")
        schema = cursor.fetchone()
        cursor.execute("SELECT total_changes()")
        changes = cursor.fetchone()
        cursor.execute("SELECT * FROM django_migrations ORDER BY id")
        return schema, changes, cursor.fetchall()


def restore(alias):
    # A failed assertion may leave a partially copied catalog. Reset its data
    # before restoring the latest schema for Django's normal test teardown.
    db = connections[alias]
    with db.cursor() as cursor:
        tables = db.introspection.table_names(cursor)
        for table in ("pilotapp_stock", "pilotapp_item"):
            if table in tables:
                cursor.execute("DELETE FROM " + db.ops.quote_name(table))
    MigrationExecutor(db).migrate([(APP, LATEST)])


class CatalogRolloutTests(TransactionTestCase):
    databases = {"default", "other"}

    def setUp(self):
        for alias in self.databases:
            self.assertEqual(connections[alias].vendor, "sqlite")
            self.addCleanup(restore, alias)

    def move(self, alias, target, *, stop_after=None):
        peer = "other" if alias == "default" else "default"
        untouched = snapshot(peer)
        db = connections[alias]

        def progress(event, migration=None, fake=False):
            if event == "apply_success" and migration.name == stop_after:
                self.assertFalse(fake)
                self.assertFalse(db.in_atomic_block)
                raise StoppedAfterCommit

        try:
            executor = MigrationExecutor(db, progress_callback=progress)
            if stop_after:
                with self.assertRaises(StoppedAfterCommit):
                    executor.migrate([(APP, target)])
            else:
                executor.migrate([(APP, target)])
        finally:
            self.assertEqual(snapshot(peer), untouched, f"Migration wrote to {peer}")

        # Discard the old executor. A new operator has only the committed state.
        version = stop_after or target
        loader = MigrationExecutor(db).loader
        loader.check_consistent_history(db)
        self.assertEqual(loader.graph.leaf_nodes(APP), [(APP, LATEST)])
        expected = RELEASES[: RELEASES.index(version) + 1] if version else []
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT name FROM django_migrations WHERE app=%s ORDER BY id", [APP]
            )
            self.assertEqual([row[0] for row in cursor.fetchall()], expected)
            if version is None:
                tables = db.introspection.table_names(cursor)
                self.assertNotIn("pilotapp_item", tables)
                self.assertNotIn("pilotapp_stock", tables)
                return
            columns = db.introspection.get_table_description(cursor, "pilotapp_item")
            cursor.execute("PRAGMA foreign_key_list(pilotapp_stock)")
            self.assertIn(("pilotapp_item", "item_id", "id"), [r[2:5] for r in cursor])
        db.check_constraints()
        registry = loader.project_state([(APP, version)]).apps
        model = registry.get_model(APP, "Item")
        fields = {"id", "title", "archived", "store"}
        if version != LATEST:
            fields.add("code")
        if version != LEGACY:
            fields.add("sku")
        self.assertEqual({c.name for c in columns}, fields)
        self.assertEqual({f.name for f in model._meta.local_fields}, fields)
        for column in columns:
            if column.name in {"sku", "code"}:
                optional = version == EXPAND and column.name == "sku"
                self.assertEqual(column.null_ok, optional)
                self.assertEqual(model._meta.get_field(column.name).null, optional)
        return model.objects.using(alias)

    def seed(self, alias):
        items = self.move(alias, LEGACY)
        for pk, store, title, archived, identifier in ORIGINAL:
            items.create(
                pk=pk, store=store, title=title, archived=archived, code=identifier
            )
        for pk, item_id, location, units in INVENTORY:
            Stock.objects.using(alias).create(
                pk=pk, item_id=item_id, bin=location, units=units
            )
        return items

    def assert_catalog(self, items, identifiers, expected, stock):
        for name in identifiers:
            rows = items.order_by("pk").values_list(
                "id", "store", "title", "archived", name
            )
            self.assertEqual(list(rows), expected, name)
        rows = Stock.objects.using(items.db).order_by("pk").values_list(
            "id", "item_id", "bin", "units"
        )
        self.assertEqual(list(rows), stock)

    def assert_writers(self, items, *names):
        def create(store, key, archived=False):
            return items.create(
                store=store,
                title="Refill",
                archived=archived,
                **dict.fromkeys(names, key),
            )

        # Discard the probe rows between releases. Each invalid statement gets
        # a separate savepoint so later checks still use a valid transaction.
        alias = items.db
        with transaction.atomic(using=alias):
            create("north", "B-2")
            create("south", "B-2")
            retired = create("north", "B-2", archived=True)
            create("north", "B-2", archived=True)
            second = create("north", "B-3")
            with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                create("north", "B-2")
            with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                items.filter(pk=retired.pk).update(archived=False)
            with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                items.filter(pk=second.pk).update(**dict.fromkeys(names, "B-2"))
            with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                create("north", None)
            if len(names) == 2:
                with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                    items.create(store="north", title="Conflict", code="B-5", sku="B-6")
                with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                    items.filter(pk=second.pk).update(sku="B-4")
            transaction.set_rollback(True, using=alias)

    def test_clean_install_and_repeat(self):
        self.move("default", None)
        items = self.move("default", LATEST)
        self.assert_catalog(items, ["sku"], [], [])
        self.assert_writers(items, "sku")
        before = snapshot("default")
        self.move("default", LATEST)
        self.assertEqual(snapshot("default"), before)

    def test_model_and_migration_agree(self):
        loader = MigrationExecutor(connections["default"]).loader
        changes = MigrationAutodetector(
            loader.project_state(), ProjectState.from_apps(apps)
        ).changes(graph=loader.graph)
        self.assertNotIn(APP, changes)

    def test_populated_legacy_upgrade(self):
        legacy = self.seed("default")
        self.assert_writers(legacy, "code")
        current = self.move("default", LATEST)
        self.assert_catalog(current, ["sku"], ORIGINAL, INVENTORY)
        self.assert_writers(current, "sku")

    def test_bridge_contract_after_partial_copy(self):
        partial = self.move("default", EXPAND)
        partial.create(pk=4, store="main", title="Tea", code="B", sku="A")
        partial.create(pk=9, store="main", title="Cup", code="A")
        bridge = self.move("default", BRIDGE)
        self.assert_writers(bridge, "code", "sku")
        expected = [(4, "main", "Tea", False, "B"), (9, "main", "Cup", False, "A")]
        self.assert_catalog(bridge, ["code", "sku"], expected, [])

    def test_interrupted_upgrade_with_live_writes_on_other(self):
        peer = self.move("default", EXPAND)
        peer.create(pk=31, store="east", title="Independent", code="mine", sku="local")
        legacy = self.seed("other")
        partial = self.move("other", LATEST, stop_after=EXPAND)
        self.assert_writers(partial, "code")
        partial.filter(pk__in=[3, 11]).update(sku=" K-01 ")
        legacy.filter(pk=3).update(code="P-009")
        legacy.create(pk=88, store="west", title="Runner", code="late")
        expected = [
            (3, "west", "Café", False, "P-009"),
            *ORIGINAL[1:],
            (88, "west", "Runner", False, "late"),
        ]
        self.assert_catalog(partial, ["code"], expected, INVENTORY)
        bridge = self.move("other", LATEST, stop_after=BRIDGE)
        self.assert_catalog(bridge, ["code", "sku"], expected, INVENTORY)
        self.assert_writers(bridge, "code", "sku")
        bridge.create(pk=91, store="west", title="Cup", code="C9", sku="C9")
        expected.append((91, "west", "Cup", False, "C9"))
        current = self.move("other", LATEST)
        self.assert_catalog(current, ["sku"], expected, INVENTORY)
        self.assert_writers(current, "sku")
        before = snapshot("other")
        current = self.move("other", LATEST)
        self.assertEqual(snapshot("other"), before)
        self.assert_catalog(current, ["sku"], expected, INVENTORY)
        rollback = self.move("other", LEGACY)
        self.assert_catalog(rollback, ["code"], expected, INVENTORY)
        self.assert_writers(rollback, "code")
        self.assertEqual(peer.values_list("code", "sku").get(), ("mine", "local"))

    def test_reverse_live_cutover_and_reapply(self):
        Item.objects.create(pk=8, store="outlet", title="Tray", sku="old")
        Item.objects.filter(pk=8).update(sku="new")
        Item.objects.create(pk=15, store="outlet", title="Post-launch", sku="Z")
        Stock.objects.create(pk=30, item_id=15, bin="D", units=3)
        expected = [
            (8, "outlet", "Tray", False, "new"),
            (15, "outlet", "Post-launch", False, "Z"),
        ]
        stock = [(30, 15, "D", 3)]
        bridge = self.move("default", BRIDGE)
        self.assert_catalog(bridge, ["code", "sku"], expected, stock)
        self.assert_writers(bridge, "code", "sku")
        bridge.filter(pk=8).update(code="edition", sku="edition")
        expected[0] = (8, "outlet", "Tray", False, "edition")
        partial = self.move("default", EXPAND)
        self.assert_catalog(partial, ["code"], expected, stock)
        self.assert_writers(partial, "code")
        partial.filter(pk=15).update(code="Z2")
        expected[1] = (15, "outlet", "Post-launch", False, "Z2")
        legacy = self.move("default", LEGACY)
        self.assert_catalog(legacy, ["code"], expected, stock)
        self.assert_writers(legacy, "code")
        current = self.move("default", LATEST)
        self.assert_catalog(current, ["sku"], expected, stock)
        self.assert_writers(current, "sku")
