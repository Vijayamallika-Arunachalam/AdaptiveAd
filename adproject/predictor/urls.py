
from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path("", views.home, name="home"),
    path("history/", views.history, name="history"),
    path("analytics/", views.analytics, name="analytics"),

    # API endpoints
    path("api/metrics", views.metrics, name="metrics"),
    path("api/predict", views.predict, name="predict"),
    path("api/feedback", views.feedback, name="feedback"),
    path("api/drift-demo", views.drift_demo, name="drift_demo"),
]
