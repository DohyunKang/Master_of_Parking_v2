from django.contrib import admin
from .models import ParkingSpace, ParkingHistory, CurrentFrame

admin.site.register(ParkingSpace)
admin.site.register(ParkingHistory)
admin.site.register(CurrentFrame)
