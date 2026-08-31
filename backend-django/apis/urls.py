from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ApiViewSet, EndpointViewSet,api_performance_timeline,api_performance_specific_timeline

router = DefaultRouter()
router.register(r'', ApiViewSet, basename='api')
router.register(r'endpoints', EndpointViewSet, basename='endpoint')

urlpatterns = [
    path('', include(router.urls)),
path('metrics/timeline/', api_performance_timeline, name='api-timeline'),

path('metrics/api/<int:api_id>/', api_performance_specific_timeline, name='api-specific-timeline'),
]
