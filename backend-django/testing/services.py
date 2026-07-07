from django.db.models import Count, Q

from .models import CampagneTest
from .models import ResultatTest


def get_user_campaign_queryset(user):
    if user.role == user.Role.ADMIN:
        return CampagneTest.objects.all()
    return CampagneTest.objects.filter(user=user)


def get_campaign_statistics(user):
    queryset = get_user_campaign_queryset(user)
    stats = queryset.aggregate(
        total_campaigns=Count('id'),
        pending=Count('id', filter=Q(status=CampagneTest.Status.PENDING)),
        running=Count('id', filter=Q(status=CampagneTest.Status.RUNNING)),
        completed=Count('id', filter=Q(status=CampagneTest.Status.COMPLETED)),
        failed=Count('id', filter=Q(status=CampagneTest.Status.FAILED)),
        cancelled=Count('id', filter=Q(status=CampagneTest.Status.CANCELLED)),
    )
    return {
        'total_campaigns': stats['total_campaigns'] or 0,
        'pending': stats['pending'] or 0,
        'running': stats['running'] or 0,
        'completed': stats['completed'] or 0,
        'failed': stats['failed'] or 0,
        'cancelled': stats['cancelled'] or 0,
    }


def get_user_result_queryset(user):
    if user.role == user.Role.ADMIN:
        return ResultatTest.objects.all()
    return ResultatTest.objects.filter(campaign__user=user)


def get_result_statistics(user):
    from django.db.models import Avg, Sum

    queryset = get_user_result_queryset(user)
    stats = queryset.aggregate(
        total_results=Count('id'),
        average_success_rate=Avg('success_rate'),
        average_error_rate=Avg('error_rate'),
        average_response_time=Avg('average_response_time'),
        average_throughput=Avg('throughput'),
        total_requests=Sum('total_requests'),
        total_failed_requests=Sum('failed_requests'),
    )
    return {
        'total_results': stats['total_results'] or 0,
        'average_success_rate': float(stats['average_success_rate'] or 0),
        'average_error_rate': float(stats['average_error_rate'] or 0),
        'average_response_time': float(stats['average_response_time'] or 0),
        'average_throughput': float(stats['average_throughput'] or 0),
        'total_requests': int(stats['total_requests'] or 0),
        'total_failed_requests': int(stats['total_failed_requests'] or 0),
    }
