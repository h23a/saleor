from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("order", "0221_remove_digital_orderevents")]

    operations = [
        migrations.CreateModel(
            name="OrderMutationOperation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("operation", models.CharField(max_length=64)),
                ("idempotency_key", models.CharField(max_length=255)),
                ("payload_hash", models.CharField(max_length=64)),
                ("result_ids", models.JSONField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="mutation_operations", to="order.order")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("order", "operation", "idempotency_key"), name="unique_order_mutation_operation")
                ],
            },
        )
    ]
