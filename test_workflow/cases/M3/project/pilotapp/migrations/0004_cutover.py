from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pilotapp", "0003_bridge")]
    operations = [
        migrations.RemoveConstraint(model_name="item", name="catalog_active_code"),
        migrations.RemoveField(model_name="item", name="code"),
        migrations.AddConstraint(
            model_name="item",
            constraint=models.UniqueConstraint(
                fields=["store", "sku"],
                name="catalog_active_sku",
            ),
        ),
    ]
