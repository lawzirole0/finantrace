from django.urls import path

from . import views

urlpatterns = [
    path('incoming/', views.incoming_calls, name='call_incoming'),
    path('start/<int:callee_id>/', views.start_call, name='call_start'),
    path('<int:call_id>/poll/', views.call_poll, name='call_poll'),
    path('<int:call_id>/offer/', views.set_offer, name='call_offer'),
    path('<int:call_id>/answer/', views.set_answer, name='call_answer'),
    path('<int:call_id>/ice/', views.post_ice, name='call_ice'),
    path('<int:call_id>/end/', views.end_call, name='call_end'),
]