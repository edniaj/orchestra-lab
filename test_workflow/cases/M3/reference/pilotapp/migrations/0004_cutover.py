from django.db import migrations, models


def restore_codes(apps, schema_editor):
    Item = apps.get_model("pilotapp", "Item")
    catalog = Item.objects.using(schema_editor.connection.alias)
    catalog.update(code=models.F("sku"))


class Migration(migrations.Migration):
    dependencies = [("pilotapp", "0003_bridge")]
    operations = [
        migrations.RemoveConstraint(model_name="item", name="catalog_same_identifier"),
        migrations.RemoveConstraint(model_name="item", name="catalog_active_code"),
        # On rollback, restore codes before enforcing the bridge contract.
        migrations.AlterField(
            model_name="item",
            name="code",
            field=models.CharField(max_length=48, null=True),
        ),
        migrations.RunPython(migrations.RunPython.noop, restore_codes),
        migrations.RemoveField(model_name="item", name="code"),
        migrations.AddConstraint(
            model_name="item",
            constraint=models.UniqueConstraint(
                fields=["store", "sku"],
                condition=models.Q(archived=False),
                name="catalog_active_sku",
            ),
        ),
    ]
