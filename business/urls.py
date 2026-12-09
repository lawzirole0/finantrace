from django.urls import path
from . import views

urlpatterns = [
    path('', views.hub_view, name='business_hub'),
    path('directory/', views.directory_view, name='business_directory'),
    path('my/', views.my_business_view, name='my_business'),
    path('<int:listing_id>/', views.business_detail_view, name='business_detail'),
    path('connect/<int:user_id>/', views.toggle_connect_view, name='toggle_connect'),
]
