from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('services/', views.service_list, name='service_list'),
    path('services/<int:pk>/', views.service_detail, name='service_detail'),
    path('booking/confirm/<int:appointment_id>/', views.booking_confirm, name='booking_confirm'),
    path('register/', views.register_view, name='register'),
    path('login/', views.LoginView, name='login'),
    path('logout/', views.LogoutView, name='logout'),
    path('my-appointments/', views.my_appointments, name='my_appointments'),
    path('order/<int:appointment_id>/', views.make_payment, name='make_payment'),
    path('payment/success/', views.payment_success, name='payment_success'),

]