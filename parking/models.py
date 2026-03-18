from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    ROLE_CHOICES = (
        ('super_admin', 'Super Admin'),
        ('parking_admin', 'Parking Admin'),
        ('user', 'User'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    phone = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

class ParkingArea(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    total_slots = models.PositiveIntegerField(default=0)
    admin = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'role': 'parking_admin'}, related_name='managed_area')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def available_slots_count(self):
        return self.slots.filter(status='available').count()

class ParkingSlot(models.Model):
    STATUS_CHOICES = (
        ('available', 'Available'),
        ('occupied', 'Occupied'),
        ('reserved', 'Reserved'),
    )
    parking_area = models.ForeignKey(ParkingArea, on_delete=models.CASCADE, related_name='slots')
    slot_number = models.CharField(max_length=10)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')

    class Meta:
        unique_together = ('parking_area', 'slot_number')

    def __str__(self):
        return f"{self.parking_area.name} - {self.slot_number}"

class Booking(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    parking_slot = models.ForeignKey(ParkingSlot, on_delete=models.CASCADE, related_name='bookings')
    entry_time = models.DateTimeField(null=True, blank=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    booking_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    def __str__(self):
        return f"{self.user.username} - {self.parking_slot}"

    @property
    def detailed_status(self):
        if self.status == 'completed':
            return 'Completed'
        if self.status == 'cancelled':
            return 'Cancelled'
        if self.entry_time:
            return 'Parked'
        return 'Waiting'

    @property
    def duration(self):
        if self.entry_time and self.exit_time:
            diff = self.exit_time - self.entry_time
            return f"{diff.total_seconds() // 3600:.0f}h { (diff.total_seconds() % 3600) // 60:.0f}m"
        elif self.entry_time:
            diff = timezone.now() - self.entry_time
            return f"{diff.total_seconds() // 3600:.0f}h { (diff.total_seconds() % 3600) // 60:.0f}m (Active)"
        return "N/A"
