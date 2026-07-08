from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CampagneTest
from .permissions import IsAdminOrOwnerCampaign
from .serializers import CampagneTestSerializer
from .services import (
    create_result_for_campaign,
    get_campaign_statistics,
    get_load_testing_paths,
    get_user_campaign_queryset,
    parse_locust_stats_csv,
    run_locust_for_campaign,
)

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

	@action(detail=True, methods=['post'], url_path='start')
	def start(self, request, pk=None):
		campaign = self.get_object()
		self.check_object_permissions(request, campaign)

		if campaign.status == CampagneTest.Status.RUNNING:
			return Response(
				{'detail': 'Campaign is already running.'},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if campaign.endpoint and campaign.endpoint.requires_auth:
			headers = campaign.endpoint.headers or {}
			if not any(key.lower() == 'authorization' for key in headers):
				auth_config = getattr(campaign.api, 'auth_config', None)
				if not auth_config or not (
					(auth_config.auth_type == auth_config.AuthType.BEARER_TOKEN and auth_config.bearer_token) or
					(auth_config.auth_type == auth_config.AuthType.API_KEY) or
					(auth_config.auth_type == auth_config.AuthType.BASIC_AUTH and auth_config.username and auth_config.password)
				):
					return Response(
						{
							'detail': 'This endpoint requires authentication but no authentication configuration was found.'
						},
						status=status.HTTP_400_BAD_REQUEST,
					)

		campaign.status = CampagneTest.Status.RUNNING
		campaign.started_at = timezone.now()
		try:
			backend_root, locustfile, csv_prefix = get_load_testing_paths(campaign)
			campaign.csv_prefix = str(csv_prefix)
			campaign.save()

			# Launch Locust and parse results
			run_locust_for_campaign(campaign, csv_prefix)
			stats = parse_locust_stats_csv(campaign, csv_prefix)
			result = create_result_for_campaign(campaign, stats)

			campaign.status = CampagneTest.Status.COMPLETED
			campaign.ended_at = timezone.now()
			campaign.save()

			return Response(
				{
					'message': 'Load test completed successfully.',
					'campaign_id': campaign.id,
					'status': campaign.status,
					'csv_prefix': campaign.csv_prefix,
					'result': ResultatTestSerializer(result).data,
				},
				status=status.HTTP_200_OK,
			)
		except Exception as exc:
			campaign.status = CampagneTest.Status.FAILED
			campaign.ended_at = timezone.now()
			campaign.save()
			return Response(
				{'detail': str(exc)},
				status=status.HTTP_500_INTERNAL_SERVER_ERROR,
			)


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
