from django.db.models import Count, Q

from .models import Api


def get_user_api_queryset(user):
    if user.role == user.Role.ADMIN:
        return Api.objects.all()
    return Api.objects.filter(user=user)


def get_api_statistics(user):
    queryset = get_user_api_queryset(user)
    stats = queryset.aggregate(
        total_apis=Count('id'),
        active=Count('id', filter=Q(status=Api.Status.ACTIVE)),
        inactive=Count('id', filter=Q(status=Api.Status.INACTIVE)),
        testing=Count('id', filter=Q(status=Api.Status.TESTING)),
    )
    return {
        'total_apis': stats['total_apis'] or 0,
        'active': stats['active'] or 0,
        'inactive': stats['inactive'] or 0,
        'testing': stats['testing'] or 0,
    }
