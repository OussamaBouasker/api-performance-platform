import csv
import subprocess
import sys
from pathlib import Path

from django.db.models import Count, Q
from django.utils import timezone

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


def get_backend_root() -> Path:
    return Path(__file__).resolve().parents[1]


def get_load_testing_paths(campaign):
    backend_root = get_backend_root()
    load_testing_root = backend_root.parent / 'load-testing'
    results_dir = load_testing_root / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    locustfile = Path('..') / 'load-testing' / 'locustfile.py'
    csv_prefix = Path('..') / 'load-testing' / 'results' / f'campaign_{campaign.id}'
    return backend_root, locustfile, csv_prefix


def get_locust_stats_path(backend_root: Path, csv_prefix: Path) -> Path:
    return backend_root / Path(str(csv_prefix) + '_stats.csv')


import json
import os


def build_request_headers(campaign):
    endpoint = getattr(campaign, 'endpoint', None)
    headers = {}

    auth_config = getattr(campaign.api, 'auth_config', None)
    if auth_config:
        if auth_config.auth_type == auth_config.AuthType.BEARER_TOKEN and auth_config.bearer_token:
            headers['Authorization'] = f'Bearer {auth_config.bearer_token}'
        elif auth_config.auth_type == auth_config.AuthType.API_KEY and auth_config.api_key_name and auth_config.api_key_value:
            if auth_config.api_key_location == auth_config.ApiKeyLocation.HEADER:
                headers[auth_config.api_key_name] = auth_config.api_key_value
        elif auth_config.auth_type == auth_config.AuthType.BASIC_AUTH and auth_config.username and auth_config.password:
            import base64

            credentials = f'{auth_config.username}:{auth_config.password}'.encode('utf-8')
            token = base64.b64encode(credentials).decode('utf-8')
            headers['Authorization'] = f'Basic {token}'

    if endpoint and endpoint.headers:
        headers.update(endpoint.headers)

    return headers


def build_request_query_params(campaign):
    auth_config = getattr(campaign.api, 'auth_config', None)
    params = {}

    if auth_config and auth_config.auth_type == auth_config.AuthType.API_KEY:
        if auth_config.api_key_location == auth_config.ApiKeyLocation.QUERY and auth_config.api_key_name and auth_config.api_key_value:
            params[auth_config.api_key_name] = auth_config.api_key_value

    return params


def build_locust_env(campaign):
    env = os.environ.copy()
    endpoint = getattr(campaign, 'endpoint', None)
    headers = build_request_headers(campaign)
    query_params = build_request_query_params(campaign)
    env.update({
        'LOCUST_TARGET_PATH': endpoint.path if endpoint else '/',
        'LOCUST_TARGET_METHOD': endpoint.method if endpoint else 'GET',
        'LOCUST_HEADERS': json.dumps(headers),
        'LOCUST_BODY': json.dumps(endpoint.body if endpoint and endpoint.body else {}),
        'LOCUST_EXPECTED_STATUS_CODE': str(endpoint.expected_status_code if endpoint else 200),
        'LOCUST_QUERY_PARAMS': json.dumps(query_params),
    })
    return env


def run_locust_for_campaign(campaign, csv_prefix: Path):
    backend_root, locustfile, _ = get_load_testing_paths(campaign)
    stats_path = get_locust_stats_path(backend_root, csv_prefix)
    command = [
        sys.executable,
        '-m',
        'locust',
        '-f',
        str(locustfile),
        '--headless',
        '-u',
        str(campaign.number_of_users),
        '-r',
        str(campaign.spawn_rate),
        '-t',
        f'{campaign.duration}s',
        '--host',
        campaign.api.base_url,
        '--csv',
        str(csv_prefix),
        '--exit-code-on-error',
        '0',
    ]
    result = subprocess.run(
        command,
        cwd=backend_root,
        env=build_locust_env(campaign),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 and not stats_path.exists():
        raise RuntimeError(
            f'Locust failed with exit code {result.returncode}. stderr: {result.stderr.strip() or result.stdout.strip()}'
        )
    return result


def parse_locust_stats_csv(campaign, csv_prefix: Path):
    backend_root, _, _ = get_load_testing_paths(campaign)
    stats_path = get_locust_stats_path(backend_root, csv_prefix)
    if not stats_path.exists():
        raise FileNotFoundError(f'Locust stats CSV not found: {stats_path}')

    def safe_int(value):
        if value is None or value == '':
            return 0
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return 0

    with stats_path.open(newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        aggregated = None
        fallback = None
        for row in reader:
            name = row.get('Name', '').strip()
            request_count = safe_int(row.get('Request Count'))
            if name.lower() == 'aggregated':
                aggregated = row
            elif fallback is None and request_count > 0:
                fallback = row

    selected = None
    if aggregated is not None:
        if safe_int(aggregated.get('Request Count')) > 0:
            selected = aggregated
        else:
            selected = fallback
    else:
        selected = fallback

    if selected is None or safe_int(selected.get('Request Count')) == 0:
        raise ValueError(
            'No requests were executed by Locust. Please check endpoint path, host, duration, and locustfile.'
        )

    def safe_float(value):
        if value is None or value == '':
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    total_requests = safe_int(selected.get('Request Count'))
    failed_requests = safe_int(selected.get('Failure Count'))
    average_response_time = safe_float(selected.get('Average Response Time'))
    min_response_time = safe_float(selected.get('Min Response Time'))
    max_response_time = safe_float(selected.get('Max Response Time'))
    throughput = safe_float(selected.get('Requests/s'))

    error_rate = (failed_requests / total_requests) * 100 if total_requests > 0 else 0.0
    success_rate = max(0.0, 100.0 - error_rate)

    return {
        'success_rate': success_rate,
        'error_rate': error_rate,
        'average_response_time': average_response_time,
        'min_response_time': min_response_time,
        'max_response_time': max_response_time,
        'throughput': throughput,
        'total_requests': total_requests,
        'failed_requests': failed_requests,
    }


def create_result_for_campaign(campaign, stats):
    return ResultatTest.objects.create(
        campaign=campaign,
        success_rate=stats['success_rate'],
        error_rate=stats['error_rate'],
        average_response_time=stats['average_response_time'],
        min_response_time=stats['min_response_time'],
        max_response_time=stats['max_response_time'],
        throughput=stats['throughput'],
        total_requests=stats['total_requests'],
        failed_requests=stats['failed_requests'],
    )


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
