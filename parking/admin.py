from django.contrib import admin
from .models import User, ParkingArea, ParkingSlot, Booking

admin.site.register(User)
admin.site.register(ParkingArea)
admin.site.register(ParkingSlot)
admin.site.register(Booking)
