from django.db import migrations, models


def finish_copy(apps, schema_editor):
    Item = apps.get_model("pilotapp", "Item")
    catalog = Item.objects.using(schema_editor.connection.alias)
    items = list(catalog.filter(sku__isnull=True))
    for item in items:
        item.sku = item.code
    Item.objects.bulk_update(items, ["sku"], batch_size=250)


class Migration(migrations.Migration):
    dependencies = [("pilotapp", "0002_expand")]
    operations = [
        migrations.RunPython(finish_copy, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="item",
            name="sku",
            field=models.CharField(max_length=48),
        ),
    ]
