from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CampagneTestViewSet, ResultatTestViewSet,SimulateAnomalyView,receive_ai_report
from .views import CampaignHistoryAPIView,save_ai_report_from_n8n,GlobalDashboardStatsView
router = DefaultRouter()
router.register(r'campaigns', CampagneTestViewSet, basename='campaigns')
router.register(r'results', ResultatTestViewSet, basename='results')

urlpatterns = [
    path('', include(router.urls)),
    path(
        'campaigns/<int:campaign_id>/history/',
        CampaignHistoryAPIView.as_view(),
        name='campaign-history',
    ),

    path('api/save-ai-report/', save_ai_report_from_n8n, name='save_ai_report'),
    path('simulate-anomaly/', SimulateAnomalyView.as_view(), name='simulate-anomaly'),

    path('receive-ai-report/', receive_ai_report, name='receive_ai_report'),

    path('dashboard/statistics/', GlobalDashboardStatsView.as_view(), name='global-dashboard-stats'),
]
