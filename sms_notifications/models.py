from django.db import models


class SMSNotification(models.Model):
    id = models.BigAutoField(primary_key=True)
    # Store operational metadata only, never API keys or message bodies.
    event_key = models.CharField(max_length=255, unique=True)
    kind = models.CharField(max_length=20)
    customer_id = models.CharField(max_length=36)
    customer_name = models.CharField(max_length=200)
    factor_id = models.CharField(max_length=36)
    reference = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, default='sending')
    created_at = models.DateTimeField(auto_now_add=True)
    checked_at = models.DateTimeField(null=True)
    delivered_at = models.DateTimeField(null=True)

    class Meta:
        indexes = [models.Index(fields=['kind', 'status'], name='sms_kind_status_idx')]
