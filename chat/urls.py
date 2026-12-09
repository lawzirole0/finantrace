from django.urls import path
from . import views

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('<int:user_id>/poll/', views.chat_poll, name='chat_poll'),
    path('<int:user_id>/', views.chat_room, name='chat_room'),
]
