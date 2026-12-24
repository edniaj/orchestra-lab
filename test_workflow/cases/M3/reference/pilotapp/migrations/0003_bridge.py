from django.db import migrations, models


def refresh_copy(apps, schema_editor):
    Item = apps.get_model("pilotapp", "Item")
    catalog = Item.objects.using(schema_editor.connection.alias)
    # A legacy client could edit code even after the initial copy.
    catalog.update(sku=models.F("code"))


class Migration(migrations.Migration):
    dependencies = [("pilotapp", "0002_expand")]
    operations = [
        migrations.RunPython(refresh_copy, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="item",
            name="sku",
            field=models.CharField(max_length=48),
        ),
        migrations.AddConstraint(
            model_name="item",
            constraint=models.CheckConstraint(
                condition=models.Q(sku=models.F("code")),
                name="catalog_same_identifier",
            ),
        ),
    ]
