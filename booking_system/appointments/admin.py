from django.contrib import admin
from .models import Service, ScheduleSlot, Appointment
from .models import Payment
@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'duration_minutes', 'price')

@admin.register(ScheduleSlot)
class ScheduleSlotAdmin(admin.ModelAdmin):
    list_display = ('service', 'start', 'end', 'available')
    list_filter = ('service', 'available')
    ordering = ('start',)

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'service', 'slot', 'status', 'created_at')
    list_filter = ('status', 'service')
    search_fields = ('user__username', 'service__name')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('appointment', 'method', 'status', 'amount', 'paid', 'created_at')
    list_filter = ('method', 'status', 'paid')