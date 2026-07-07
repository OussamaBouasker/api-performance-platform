from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Api
from .permissions import IsAdminOrOwner
from .serializers import ApiSerializer
from .services import get_api_statistics, get_user_api_queryset


class ApiViewSet(viewsets.ModelViewSet):
    serializer_class = ApiSerializer
    permission_classes = [IsAuthenticated, IsAdminOrOwner]
    queryset = Api.objects.all()

    def get_queryset(self):
        return get_user_api_queryset(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], url_path='statistics')
    def statistics(self, request):
        stats = get_api_statistics(request.user)
        return Response(stats)
