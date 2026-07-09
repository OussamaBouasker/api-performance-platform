from django.urls import path

from .views import (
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
    path('admin/dashboard/summary/', AdminDashboardSummaryView.as_view(), name='admin-dashboard-summary'),
    path('admin/dashboard/users/', AdminDashboardUsersView.as_view(), name='admin-dashboard-users'),
    path('admin/dashboard/apis/', AdminDashboardApisView.as_view(), name='admin-dashboard-apis'),
]
