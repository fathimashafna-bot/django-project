from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("assessment/", views.assessment_create, name="assessment"),
    path("results/<int:pk>/", views.results, name="results"),
    path("analysis/", views.lifestyle_analysis, name="analysis"),
    path("history/", views.history, name="history"),
]
