from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CampagneTest
from .permissions import IsAdminOrOwnerCampaign
from .serializers import CampagneTestSerializer
from .services import get_campaign_statistics, get_user_campaign_queryset

from .models import ResultatTest
from .permissions import IsAdminOrOwnerResult
from .serializers import ResultatTestSerializer
from .services import get_user_result_queryset, get_result_statistics


class CampagneTestViewSet(viewsets.ModelViewSet):
	serializer_class = CampagneTestSerializer
	permission_classes = [IsAuthenticated, IsAdminOrOwnerCampaign]
	queryset = CampagneTest.objects.all()

	def get_queryset(self):
		return get_user_campaign_queryset(self.request.user)

	def perform_create(self, serializer):
		# ensure API belongs to user (serializer also checks)
		serializer.save(user=self.request.user)

	@action(detail=False, methods=['get'], url_path='statistics')
	def statistics(self, request):
		stats = get_campaign_statistics(request.user)
		return Response(stats, status=status.HTTP_200_OK)

	@action(detail=True, methods=['get'], url_path='results')
	def results(self, request, pk=None):
		campaign = self.get_object()
		# object permissions will ensure only owner/admin can access
		self.check_object_permissions(request, campaign)
		results = campaign.results.all()
		serializer = ResultatTestSerializer(results, many=True)
		return Response(serializer.data)


class ResultatTestViewSet(viewsets.ModelViewSet):
	serializer_class = ResultatTestSerializer
	permission_classes = [IsAuthenticated, IsAdminOrOwnerResult]
	queryset = ResultatTest.objects.all()

	def get_queryset(self):
		return get_user_result_queryset(self.request.user)

	def perform_create(self, serializer):
		# ensure campaign belongs to user unless admin
		campaign = serializer.validated_data.get('campaign')
		if campaign.user != self.request.user and self.request.user.role != self.request.user.Role.ADMIN:
			from rest_framework.exceptions import PermissionDenied

			raise PermissionDenied('You can only create results for your own campaigns.')
		serializer.save()

	@action(detail=False, methods=['get'], url_path='statistics')
	def statistics(self, request):
		stats = get_result_statistics(request.user)
		return Response(stats, status=status.HTTP_200_OK)
