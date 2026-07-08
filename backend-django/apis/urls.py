from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ApiViewSet, EndpointViewSet

router = DefaultRouter()
router.register(r'', ApiViewSet, basename='api')
router.register(r'endpoints', EndpointViewSet, basename='endpoint')

urlpatterns = [
    path('', include(router.urls)),
]
