import csv
from io import StringIO

from django.db.models import Avg, Count, Max, Q, Sum
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apis.models import Api, Endpoint
from testing.models import CampagneTest, ResultatTest
from users.models import CustomUser
from users.permissions import IsAdmin


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user)

        total_tests = queryset.count()
        successful_tests = queryset.filter(success_rate__gte=95, error_rate__lte=5).count()
        failed_tests = queryset.exclude(success_rate__gte=95, error_rate__lte=5).count()
        stats = queryset.aggregate(
            average_success_rate=Avg('success_rate'),
            average_error_rate=Avg('error_rate'),
            average_response_time=Avg('average_response_time'),
            total_requests=Sum('total_requests'),
            total_failed_requests=Sum('failed_requests'),
            latest_test_date=Max('created_at'),
        )

        return Response(
            {
                'total_tests': total_tests,
                'successful_tests': successful_tests,
                'failed_tests': failed_tests,
                'average_success_rate': float(stats['average_success_rate'] or 0),
                'average_error_rate': float(stats['average_error_rate'] or 0),
                'average_response_time': float(stats['average_response_time'] or 0),
                'total_requests': int(stats['total_requests'] or 0),
                'total_failed_requests': int(stats['total_failed_requests'] or 0),
                'latest_test_date': stats['latest_test_date'],
            },
            status=status.HTTP_200_OK,
        )


class DashboardHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user).select_related('campaign').order_by('-created_at')

        data = []
        for result in queryset:
            data.append(
                {
                    'id': result.id,
                    'campaign_id': result.campaign_id,
                    'campaign_name': result.campaign.name,
                    'success_rate': result.success_rate,
                    'error_rate': result.error_rate,
                    'avg_response_time': result.average_response_time,
                    'min_response_time': result.min_response_time,
                    'max_response_time': result.max_response_time,
                    'requests_per_second': result.throughput,
                    'total_requests': result.total_requests,
                    'failed_requests': result.failed_requests,
                    'created_at': result.created_at,
                }
            )

        return Response(data, status=status.HTTP_200_OK)


class DashboardChartsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user).select_related('campaign').order_by('created_at')

        return Response(
            {
                'labels': [result.created_at.strftime('%Y-%m-%d %H:%M:%S') for result in queryset],
                'response_times': [result.average_response_time for result in queryset],
                'success_rates': [result.success_rate for result in queryset],
                'error_rates': [result.error_rate for result in queryset],
                'requests_per_second': [result.throughput for result in queryset],
                'total_requests': [result.total_requests for result in queryset],
                'failed_requests': [result.failed_requests for result in queryset],
            },
            status=status.HTTP_200_OK,
        )


class DashboardCampaignDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, campaign_id):
        campaign = CampagneTest.objects.filter(id=campaign_id, user=request.user).first()
        if campaign is None:
            return Response({'detail': 'Campaign not found or access denied.'}, status=status.HTTP_403_FORBIDDEN)

        results = ResultatTest.objects.filter(campaign=campaign).order_by('-created_at')
        data = []
        for result in results:
            data.append(
                {
                    'id': result.id,
                    'campaign_id': result.campaign_id,
                    'campaign_name': result.campaign.name,
                    'success_rate': result.success_rate,
                    'error_rate': result.error_rate,
                    'avg_response_time': result.average_response_time,
                    'min_response_time': result.min_response_time,
                    'max_response_time': result.max_response_time,
                    'requests_per_second': result.throughput,
                    'total_requests': result.total_requests,
                    'failed_requests': result.failed_requests,
                    'created_at': result.created_at,
                }
            )

        return Response(data, status=status.HTTP_200_OK)


class AIDatasetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user).select_related(
            'campaign', 'campaign__endpoint', 'campaign__api'
        )

        data = []
        for result in queryset:
            campaign = result.campaign
            endpoint = campaign.endpoint
            data.append(
                {
                    'result_id': result.id,
                    'campaign_id': campaign.id,
                    'campaign_name': campaign.name,
                    'api_name': campaign.api.name if campaign.api else None,
                    'endpoint_path': endpoint.path if endpoint else None,
                    'endpoint_method': endpoint.method if endpoint else None,
                    'test_type': campaign.test_type,
                    'number_of_users': campaign.number_of_users,
                    'spawn_rate': campaign.spawn_rate,
                    'duration': campaign.duration,
                    'success_rate': result.success_rate,
                    'error_rate': result.error_rate,
                    'avg_response_time': result.average_response_time,
                    'min_response_time': result.min_response_time,
                    'max_response_time': result.max_response_time,
                    'requests_per_second': result.throughput,
                    'total_requests': result.total_requests,
                    'failed_requests': result.failed_requests,
                    'created_at': result.created_at,
                }
            )

        return Response(data, status=status.HTTP_200_OK)


class AIFeaturesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user)

        data = [
            {
                'success_rate': result.success_rate,
                'error_rate': result.error_rate,
                'avg_response_time': result.average_response_time,
                'min_response_time': result.min_response_time,
                'max_response_time': result.max_response_time,
                'requests_per_second': result.throughput,
                'total_requests': result.total_requests,
                'failed_requests': result.failed_requests,
                'number_of_users': result.campaign.number_of_users,
                'spawn_rate': result.campaign.spawn_rate,
                'duration': result.campaign.duration,
            }
            for result in queryset
        ]

        return Response(data, status=status.HTTP_200_OK)


class AIExportCSVView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ResultatTest.objects.filter(campaign__user=request.user).select_related(
            'campaign', 'campaign__endpoint', 'campaign__api'
        )

        headers = [
            'result_id',
            'campaign_id',
            'campaign_name',
            'api_name',
            'endpoint_path',
            'endpoint_method',
            'test_type',
            'number_of_users',
            'spawn_rate',
            'duration',
            'success_rate',
            'error_rate',
            'avg_response_time',
            'min_response_time',
            'max_response_time',
            'requests_per_second',
            'total_requests',
            'failed_requests',
            'created_at',
        ]

        csv_file = StringIO()
        writer = csv.writer(csv_file)
        writer.writerow(headers)

        for result in queryset:
            campaign = result.campaign
            endpoint = campaign.endpoint
            writer.writerow(
                [
                    result.id,
                    campaign.id,
                    campaign.name,
                    campaign.api.name if campaign.api else None,
                    endpoint.path if endpoint else None,
                    endpoint.method if endpoint else None,
                    campaign.test_type,
                    campaign.number_of_users,
                    campaign.spawn_rate,
                    campaign.duration,
                    result.success_rate,
                    result.error_rate,
                    result.average_response_time,
                    result.min_response_time,
                    result.max_response_time,
                    result.throughput,
                    result.total_requests,
                    result.failed_requests,
                    result.created_at,
                ]
            )

        response = HttpResponse(csv_file.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="ai_dataset.csv"'
        return response


class AdminAIDatasetView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        queryset = ResultatTest.objects.all().select_related('campaign', 'campaign__endpoint', 'campaign__api')

        data = []
        for result in queryset:
            campaign = result.campaign
            endpoint = campaign.endpoint
            data.append(
                {
                    'result_id': result.id,
                    'campaign_id': campaign.id,
                    'campaign_name': campaign.name,
                    'api_name': campaign.api.name if campaign.api else None,
                    'endpoint_path': endpoint.path if endpoint else None,
                    'endpoint_method': endpoint.method if endpoint else None,
                    'test_type': campaign.test_type,
                    'number_of_users': campaign.number_of_users,
                    'spawn_rate': campaign.spawn_rate,
                    'duration': campaign.duration,
                    'success_rate': result.success_rate,
                    'error_rate': result.error_rate,
                    'avg_response_time': result.average_response_time,
                    'min_response_time': result.min_response_time,
                    'max_response_time': result.max_response_time,
                    'requests_per_second': result.throughput,
                    'total_requests': result.total_requests,
                    'failed_requests': result.failed_requests,
                    'created_at': result.created_at,
                }
            )

        return Response(data, status=status.HTTP_200_OK)


class AdminDashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        queryset = ResultatTest.objects.all()
        stats = {
            'total_users': CustomUser.objects.count(),
            'total_apis': Api.objects.count(),
            'total_endpoints': Endpoint.objects.count(),
            'total_campaigns': CampagneTest.objects.count(),
            'total_tests': queryset.count(),
            'successful_tests': queryset.filter(success_rate__gte=95, error_rate__lte=5).count(),
            'failed_tests': queryset.exclude(success_rate__gte=95, error_rate__lte=5).count(),
        }

        test_stats = queryset.aggregate(
            average_success_rate=Avg('success_rate'),
            average_error_rate=Avg('error_rate'),
            average_response_time=Avg('average_response_time'),
            total_requests=Sum('total_requests'),
            total_failed_requests=Sum('failed_requests'),
        )

        stats.update(
            {
                'average_success_rate': float(test_stats['average_success_rate'] or 0),
                'average_error_rate': float(test_stats['average_error_rate'] or 0),
                'average_response_time': float(test_stats['average_response_time'] or 0),
                'total_requests': int(test_stats['total_requests'] or 0),
                'total_failed_requests': int(test_stats['total_failed_requests'] or 0),
            }
        )

        return Response(stats, status=status.HTTP_200_OK)


class AdminDashboardUsersView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        users = CustomUser.objects.annotate(
            total_campaigns=Count('test_campaigns', distinct=True),
            total_tests=Count('test_campaigns__results', distinct=True),
            average_success_rate=Avg('test_campaigns__results__success_rate'),
            average_response_time=Avg('test_campaigns__results__average_response_time'),
        ).order_by('-total_campaigns', '-total_tests')

        data = []
        for user in users:
            data.append(
                {
                    'user_id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'total_campaigns': user.total_campaigns or 0,
                    'total_tests': user.total_tests or 0,
                    'average_success_rate': float(user.average_success_rate or 0),
                    'average_response_time': float(user.average_response_time or 0),
                }
            )

        return Response(data, status=status.HTTP_200_OK)


class AdminDashboardApisView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        apis = Api.objects.annotate(
            total_endpoints=Count('endpoints', distinct=True),
            total_campaigns=Count('test_campaigns', distinct=True),
            total_tests=Count('test_campaigns__results', distinct=True),
            average_success_rate=Avg('test_campaigns__results__success_rate'),
            average_response_time=Avg('test_campaigns__results__average_response_time'),
        ).order_by('-total_campaigns', '-total_tests')

        data = []
        for api in apis:
            data.append(
                {
                    'api_id': api.id,
                    'api_name': api.name,
                    'owner': api.user.email if api.user else None,
                    'total_endpoints': api.total_endpoints or 0,
                    'total_campaigns': api.total_campaigns or 0,
                    'total_tests': api.total_tests or 0,
                    'average_success_rate': float(api.average_success_rate or 0),
                    'average_response_time': float(api.average_response_time or 0),
                }
            )

        return Response(data, status=status.HTTP_200_OK)
