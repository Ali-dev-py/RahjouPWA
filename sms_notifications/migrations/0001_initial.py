from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.CreateModel(
        name='SMSNotification',
        fields=[('id', models.BigAutoField(primary_key=True, serialize=False)),
                ('event_key', models.CharField(max_length=255, unique=True)),
                ('kind', models.CharField(max_length=20)),
                ('customer_id', models.CharField(max_length=36)),
                ('customer_name', models.CharField(max_length=200)),
                ('factor_id', models.CharField(max_length=36)),
                ('reference', models.CharField(blank=True, max_length=50)),
                ('status', models.CharField(default='sending', max_length=20)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('checked_at', models.DateTimeField(null=True)),
                ('delivered_at', models.DateTimeField(null=True))],
        options={'indexes':[models.Index(fields=['kind','status'], name='sms_kind_status_idx')]},
    )]
