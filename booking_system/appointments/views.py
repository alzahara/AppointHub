from django.shortcuts import render, get_object_or_404, redirect
from .models import Service, ScheduleSlot, Appointment
from .forms import RegisterForm, BookingForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login,logout
from django.db import transaction
from django.core.mail import send_mail
from django.utils import timezone
from datetime import timedelta
import razorpay
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseBadRequest
from .models import Payment
from .forms import OrderForm
def home(request):
    services = Service.objects.all()[:6]
    return render(request, 'appointments/home.html', {'services': services})

def service_list(request):
    services = Service.objects.all()
    return render(request, 'appointments/service_list.html', {'services': services})


def service_detail(request, pk):
    service = get_object_or_404(Service, pk=pk)
    # show only future available slots for this service
    max_booking_date = timezone.now() + timedelta(days=14)

    slots = ScheduleSlot.objects.filter(
        service=service,
        start__gte=timezone.now(),
        start__lte=max_booking_date,
        available=True
    ).order_by('start')

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.info(request, "Please log in to book a slot.")
            return redirect('login')

        form = BookingForm(request.POST)
        # Filter slot queryset for this service
        form.fields['slot'].queryset = slots

        if form.is_valid():
            with transaction.atomic():
                slot = form.cleaned_data['slot']
                # lock the slot row
                slot_for_update = ScheduleSlot.objects.select_for_update().get(pk=slot.pk)
                if not slot_for_update.available:
                    messages.error(request, "Sorry, this slot was just taken.")
                    return redirect('service_detail', pk=service.pk)

                appointment = Appointment.objects.create(
                    user=request.user,
                    service=service,
                    slot=slot_for_update,
                    notes=form.cleaned_data.get('notes', ''),
                )
                slot_for_update.available = False
                slot_for_update.save()

                messages.info(request, "Appointment created. Please choose payment method.")
                return redirect('make_payment', appointment_id=appointment.id)
    else:
        form = BookingForm()
        form.fields['slot'].queryset = slots  # filter queryset for GET too

    return render(request, 'appointments/service_detail.html', {'service': service, 'slots': slots, 'form': form})


def booking_confirm(request, appointment_id):
    appt = get_object_or_404(Appointment, pk=appointment_id, user=request.user)
    return render(request, 'appointments/booking_confirm.html', {'appointment': appt})

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()   # User is created
            messages.success(request, "Registration successful. Please log in.")
            return redirect('login')   # Or redirect('login') if you prefer
    else:
        form = RegisterForm()
    return render(request, 'appointments/register.html', {'form': form})


def LoginView(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()   # Get the authenticated user
            login(request, user)     # Log the user in
            messages.success(request, f"Welcome, {user.username}!")
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'appointments/login.html', {'form': form})

def LogoutView(request):
    logout(request)  # Logs out the user
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')  # Redirect to home page after logout

@login_required
def my_appointments(request):
    appts = request.user.appointments.all()
    return render(request, 'appointments/my_appointments.html', {'appts': appts})
@login_required
def make_payment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id, user=request.user)
    payment, created = Payment.objects.get_or_create(
        appointment=appointment,
        defaults={'amount': appointment.service.price}
    )

    if request.method == 'POST':
        form = OrderForm(request.POST, instance=payment)
        if form.is_valid():
            form.save()

            if payment.method == 'online':
                # Razorpay order creation
                client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                amount = int(payment.amount * 100)
                order_data = {"amount": amount, "currency": "INR", "payment_capture": "1"}
                order = client.order.create(data=order_data)
                payment.razorpay_order_id = order['id']
                payment.save()

                return render(request, 'appointments/payment.html', {
                    'appointment': appointment,
                    'order_id': payment.razorpay_order_id,
                    'amount': int(payment.amount * 100),
                    'key_id': settings.RAZORPAY_KEY_ID,
                })
            else:
                # Offline (cash) payment
                payment.status = 'pending'
                payment.save()
                appointment.status = 'CONFIRMED'
                appointment.save()
                messages.info(request, "Appointment booked. Pay in person at your visit.")
                return redirect('booking_confirm', appointment_id=appointment.id)
    else:
        form = OrderForm(instance=payment)

    return render(request, 'appointments/order_form.html', {
        'appointment': appointment,
        'form': form
    })


@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        data = request.POST
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            params_dict = {
                'razorpay_order_id': data['razorpay_order_id'],
                'razorpay_payment_id': data['razorpay_payment_id'],
                'razorpay_signature': data['razorpay_signature']
            }
            client.utility.verify_payment_signature(params_dict)

            payment = Payment.objects.get(razorpay_order_id=data['razorpay_order_id'])
            payment.razorpay_payment_id = data['razorpay_payment_id']
            payment.razorpay_signature = data['razorpay_signature']
            payment.status = 'paid'
            payment.paid = True
            payment.save()

            appointment = payment.appointment
            appointment.status = 'CONFIRMED'
            appointment.save()

            messages.success(request, "Payment successful! Appointment confirmed.")
            return redirect('booking_confirm', appointment_id=appointment.id)
        except Exception:
            return HttpResponseBadRequest("Payment verification failed.")
    return HttpResponseBadRequest("Invalid request.")
