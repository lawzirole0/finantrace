from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('x7k2-admin/', admin.site.urls),
    path('', include('landing.urls')),
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('reconciliation/', include('reconciliation.urls')),
    path('finance/', include('finance.urls')),
    path('ideas/', include('ideas.urls')),
    path('payments/', include('payments.urls')),
    path('wallet/', include('wallet.urls')),
    path('settings/', include('settings_app.urls')),
    path('connections/', include('connections.urls')),
    path('chat/', include('chat.urls')),
    path('calls/', include('calls.urls')),
    path('business/', include('business.urls')),
    path('delivery/', include('delivery.urls')),
]
