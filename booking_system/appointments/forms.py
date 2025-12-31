from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Appointment, ScheduleSlot
from .models import Payment

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

class BookingForm(forms.ModelForm):
    slot = forms.ModelChoiceField(
        queryset=ScheduleSlot.objects.none(),  # start empty
        empty_label=None,
        widget=forms.RadioSelect
    )

    class Meta:
        model = Appointment
        fields = ('notes',)

class OrderForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['method']  # only allow choosing payment method
        widgets = {
            'method': forms.RadioSelect(choices=Payment.PAYMENT_METHODS)
        }