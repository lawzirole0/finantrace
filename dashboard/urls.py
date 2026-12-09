from django.urls import path
from . import views
urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/read-all/', views.mark_all_read, name='notifications_read_all'),
    path('notifications/<int:pk>/read/', views.mark_read, name='notification_read'),
    path('checkin/', views.daily_checkin_view, name='daily_checkin'),
]
