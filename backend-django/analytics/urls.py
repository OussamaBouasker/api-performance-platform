from django.urls import path

from .views import (
    AIDatasetView,
    AIExportCSVView,
    AIFeaturesView,
    AdminAIDatasetView,
    AdminDashboardApisView,
    AdminDashboardSummaryView,
    AdminDashboardUsersView,
    DashboardCampaignDetailView,
    DashboardChartsView,
    DashboardHistoryView,
    DashboardSummaryView,
)

urlpatterns = [
    path('dashboard/summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
    path('dashboard/history/', DashboardHistoryView.as_view(), name='dashboard-history'),
    path('dashboard/charts/', DashboardChartsView.as_view(), name='dashboard-charts'),
    path('dashboard/campaign/<int:campaign_id>/', DashboardCampaignDetailView.as_view(), name='dashboard-campaign-detail'),
    path('ai/dataset/', AIDatasetView.as_view(), name='ai-dataset'),
    path('ai/features/', AIFeaturesView.as_view(), name='ai-features'),
    path('ai/export-csv/', AIExportCSVView.as_view(), name='ai-export-csv'),
    path('admin/dashboard/summary/', AdminDashboardSummaryView.as_view(), name='admin-dashboard-summary'),
    path('admin/dashboard/users/', AdminDashboardUsersView.as_view(), name='admin-dashboard-users'),
    path('admin/dashboard/apis/', AdminDashboardApisView.as_view(), name='admin-dashboard-apis'),
    path('admin/ai/dataset/', AdminAIDatasetView.as_view(), name='admin-ai-dataset'),
]
