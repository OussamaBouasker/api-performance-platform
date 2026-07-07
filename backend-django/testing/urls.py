from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CampagneTestViewSet, ResultatTestViewSet

router = DefaultRouter()
router.register(r'campaigns', CampagneTestViewSet, basename='campaigns')
router.register(r'results', ResultatTestViewSet, basename='results')

urlpatterns = [
    path('', include(router.urls)),
]
