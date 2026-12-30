from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('sms_notifications', '0001_initial')]
    operations = [migrations.DeleteModel(name='SMSNotification')]
