from django.urls import path
from . import views
urlpatterns = [
    path('', views.idea_feed_view, name='ideas'),
    path('<int:idea_id>/', views.idea_detail_view, name='idea_detail'),
    path('notepad/', views.notepad_view, name='idea_notepad'),
    path('notepad/<int:idea_id>/', views.notepad_detail_view, name='idea_notepad_detail'),
]
