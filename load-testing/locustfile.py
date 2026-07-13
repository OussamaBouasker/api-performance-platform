import json
import os

from locust import HttpUser, task, between


def get_env(name, default):
    return os.environ.get(name, default)


def safe_json_loads(value):
    if not value:
        return {}
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {}


TARGET_METHOD = get_env('LOCUST_TARGET_METHOD', 'GET') or 'GET'
TARGET_PATH = get_env('LOCUST_TARGET_PATH', '/') or '/'
TARGET_HEADERS = safe_json_loads(get_env('LOCUST_HEADERS', '{}')) or {}
TARGET_BODY = safe_json_loads(get_env('LOCUST_BODY', '{}')) or {}
TARGET_QUERY_PARAMS = safe_json_loads(get_env('LOCUST_QUERY_PARAMS', '{}')) or {}
TARGET_EXPECTED_STATUS_CODE = int(get_env('LOCUST_EXPECTED_STATUS_CODE', '200') or '200')

print('LOCUST_TARGET_PATH:', TARGET_PATH)
print('LOCUST_TARGET_METHOD:', TARGET_METHOD)
print('LOCUST_HEADERS_KEYS:', list(TARGET_HEADERS.keys()))
print('HAS_AUTHORIZATION:', 'Authorization' in TARGET_HEADERS)
print('LOCUST_QUERY_PARAMS_KEYS:', list(TARGET_QUERY_PARAMS.keys()))
print('LOCUST_EXPECTED_STATUS_CODE:', TARGET_EXPECTED_STATUS_CODE)


class ApiPerformanceUser(HttpUser):
    wait_time = between(1, 2)

    @task
    def test_endpoint(self):
        method = TARGET_METHOD
        path = TARGET_PATH
        headers = TARGET_HEADERS
        body = TARGET_BODY
        params = TARGET_QUERY_PARAMS
        expected_status_code = TARGET_EXPECTED_STATUS_CODE

        with self.client.request(
            method,
            path,
            headers=headers,
            params=params if params else None,
            json=body if body else None,
            catch_response=True,
        ) as response:
            if response.status_code == expected_status_code:
                response.success()
            else:
                response.failure(f'Expected {expected_status_code}, got {response.status_code}')
