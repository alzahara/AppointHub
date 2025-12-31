from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Service(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    image = models.ImageField(upload_to='images/', blank=True, null=True)

    def __str__(self):
        return self.name

class ScheduleSlot(models.Model):
    """
    Represents an available slot instance (a datetime and a service it applies to).
    Admin creates slots for dates/times.
    """
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='slots')
    start = models.DateTimeField()
    end = models.DateTimeField()
    available = models.BooleanField(default=True)

    class Meta:
        unique_together = ('service', 'start')

    def __str__(self):
        return f"{self.service.name} | {self.start.isoformat()}"

class Appointment(models.Model):
    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    slot = models.ForeignKey(ScheduleSlot, on_delete=models.CASCADE)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='CONFIRMED')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.service.name} @ {self.slot.start}"

    class Meta:
        ordering = ['-created_at']
class Payment(models.Model):
    PAYMENT_METHODS = [
        ('online', 'Online (Razorpay)'),
        ('offline', 'Offline / Cash'),
    ]
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='payment')
    method = models.CharField(max_length=10, choices=PAYMENT_METHODS, default='online')
    status = models.CharField(max_length=10, choices=PAYMENT_STATUS, default='pending')

    # Razorpay fields (used only for online)
    razorpay_order_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=100, blank=True, null=True)

    amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment for {self.appointment.service.name} ({self.method} - {self.status})"


