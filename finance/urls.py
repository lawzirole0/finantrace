from django.urls import path
from . import views
urlpatterns = [
    path('', views.finance_overview_view, name='finance'),
    path('api/tax/', views.tax_api, name='tax_api'),
    path('tax-calculator/', views.tax_calculator_view, name='tax_calculator'),
]
