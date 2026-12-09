from django.urls import path
from django.views.generic import TemplateView
from . import views

urlpatterns = [
    path('', views.delivery_hub, name='delivery_hub'),
    path('guidelines/', TemplateView.as_view(template_name='delivery/guidelines.html'), name='community_guidelines'),
    path('orders/', views.my_orders, name='my_orders'),
    path('orders/<int:hire_id>/location/toggle/', views.hire_location_toggle, name='hire_location_toggle'),
    path('orders/<int:hire_id>/location/ping/', views.hire_location_ping, name='hire_location_ping'),
    path('orders/<int:hire_id>/location/poll/', views.hire_location_poll, name='hire_location_poll'),
    path('orders/<int:hire_id>/client-location/toggle/', views.hire_client_location_toggle, name='hire_client_location_toggle'),
    path('orders/<int:hire_id>/client-location/ping/', views.hire_client_location_ping, name='hire_client_location_ping'),
    path('orders/<int:hire_id>/client-location/poll/', views.hire_client_location_poll, name='hire_client_location_poll'),
    path('orders/<int:hire_id>/', views.hire_tracking, name='hire_tracking'),
    path('workers/<int:user_id>/', views.worker_profile, name='worker_profile'),
    path('clients/<int:user_id>/', views.client_profile, name='client_profile'),
    path('people-near/', views.people_near, name='people_near'),
    path('skill-calls/', views.skill_call_board, name='skill_call_board'),
    path('location/', views.save_location, name='save_location'),
    path('<str:tracking_number>/', views.delivery_detail, name='delivery_detail'),
]
