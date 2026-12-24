from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pilotapp", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="item",
            name="sku",
            field=models.CharField(max_length=48, null=True),
        ),
    ]
