from django.urls import path
from .views import AnalyzeView, AnalysisListView, AnalysisDetailView

urlpatterns = [
    path("analyze/", AnalyzeView.as_view(), name="analyze"),
    path("analyses/", AnalysisListView.as_view(), name="analyses-list"),
    path("analyses/<int:pk>/", AnalysisDetailView.as_view(), name="analyses-detail"),
]
