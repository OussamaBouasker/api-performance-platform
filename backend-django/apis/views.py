from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Api, ApiAuthConfig, Endpoint
from .permissions import IsAdminOrOwner, IsAdminOrOwnerAuthConfig, IsAdminOrOwnerEndpoint
from .serializers import ApiAuthConfigSerializer, ApiSerializer, EndpointSerializer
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

    @action(detail=True, methods=['get', 'post'], url_path='endpoints')
    def endpoints(self, request, pk=None):
        api = self.get_object()
        self.check_object_permissions(request, api)

        if request.method == 'GET':
            endpoints = api.endpoints.all()
            serializer = EndpointSerializer(endpoints, many=True)
            return Response(serializer.data)

        serializer = EndpointSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(api=api)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post', 'put', 'patch', 'delete'], url_path='auth-config')
    def auth_config(self, request, pk=None):
        api = self.get_object()
        self.check_object_permissions(request, api)

        try:
            auth_config = api.auth_config
        except ApiAuthConfig.DoesNotExist:
            auth_config = None

        if request.method == 'GET':
            if auth_config is None:
                return Response(None)
            serializer = ApiAuthConfigSerializer(auth_config)
            return Response(serializer.data)

        if request.method == 'DELETE':
            if auth_config is None:
                return Response(status=status.HTTP_204_NO_CONTENT)
            auth_config.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        if request.method == 'POST':
            if auth_config is not None:
                return Response({'detail': 'AuthConfig already exists.'}, status=status.HTTP_400_BAD_REQUEST)
            serializer = ApiAuthConfigSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(api=api)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        if auth_config is None:
            return Response({'detail': 'AuthConfig does not exist.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = ApiAuthConfigSerializer(auth_config, data=request.data, partial=(request.method == 'PATCH'))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class EndpointViewSet(viewsets.ModelViewSet):
    serializer_class = EndpointSerializer
    permission_classes = [IsAuthenticated, IsAdminOrOwnerEndpoint]
    queryset = Endpoint.objects.all()

    def get_queryset(self):
        if self.request.user.role == self.request.user.Role.ADMIN:
            return Endpoint.objects.all()
        return Endpoint.objects.filter(api__user=self.request.user)

    def perform_create(self, serializer):
        api = serializer.validated_data.get('api')
        if api.user != self.request.user and self.request.user.role != self.request.user.Role.ADMIN:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied('You can only create endpoints for your own APIs.')
        serializer.save()
