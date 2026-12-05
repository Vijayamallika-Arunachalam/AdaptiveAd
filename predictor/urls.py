
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('history/', views.prediction_history, name='history'),
    path('analytics/', views.analytics, name='analytics'),
    path('export/', views.export_predictions, name='export'),
]
