from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Item",
            fields=[
                (
                    "id",
                    models.AutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("store", models.CharField(max_length=24)),
                ("title", models.CharField(max_length=120)),
                ("archived", models.BooleanField(default=False)),
                ("code", models.CharField(max_length=48)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["store", "code"],
                        condition=models.Q(archived=False),
                        name="catalog_active_code",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="Stock",
            fields=[
                (
                    "id",
                    models.AutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("bin", models.CharField(max_length=16)),
                ("units", models.IntegerField()),
                (
                    "item",
                    models.ForeignKey(on_delete=models.PROTECT, to="pilotapp.item"),
                ),
            ],
        ),
    ]
