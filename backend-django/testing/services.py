import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from django.conf import settings
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from .models import CampagneTest, ResultatTest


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
    load_testing_root = (backend_root.parent / 'load-testing').resolve()
    
    # Dossier dédié par campagne
    results_dir = load_testing_root / 'results' / f'campaign_{campaign.id}'
    results_dir.mkdir(parents=True, exist_ok=True)
    
    locustfile = load_testing_root / 'locustfile.py'
    
    # Identifiant unique par exécution (Timestamp)
    timestamp = int(time.time())
    csv_prefix = results_dir / f'run_{timestamp}'
    
    return backend_root, locustfile, csv_prefix


def get_locust_stats_path(csv_prefix: Path) -> Path:
    return Path(f"{csv_prefix}_stats.csv")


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
    stats_path = get_locust_stats_path(csv_prefix)
    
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
    
    env = build_locust_env(campaign)
    
    result = subprocess.run(
        command,
        cwd=backend_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    
    if not stats_path.exists():
        error_msg = result.stderr.strip() or result.stdout.strip() or "Aucun fichier CSV généré par Locust."
        raise RuntimeError(f"Locust a échoué. Détails: {error_msg}")
        
    return result


def parse_locust_stats_csv(csv_prefix: Path, *args, **kwargs):
    # Si campaign a été passé en 1er argument par un ancien appel :
    if isinstance(csv_prefix, CampagneTest):
        # Si le 2ème argument est transmis dans args
        if args:
            csv_prefix = args[0]
        else:
            raise ValueError("csv_prefix est requis pour lire les statistiques CSV.")

    stats_path = get_locust_stats_path(csv_prefix)
    if not stats_path.exists():
        raise FileNotFoundError(f'Locust stats CSV not found: {stats_path}')

    def safe_int(value):
        if value is None or value == '':
            return 0
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return 0

    def safe_float(value):
        if value is None or value == '':
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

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
    if aggregated is not None and safe_int(aggregated.get('Request Count')) > 0:
        selected = aggregated
    else:
        selected = fallback

    if selected is None or safe_int(selected.get('Request Count')) == 0:
        raise ValueError(
            'No requests were executed by Locust. Please check endpoint path, host, duration, and locustfile.'
        )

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
    """Crée une nouvelle instance de ResultatTest dans la BDD."""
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


def execute_campaign_test(campaign):
    """Fonction principale orchestrant l'exécution du test."""
    campaign.status = CampagneTest.Status.RUNNING
    campaign.started_at = timezone.now()
    campaign.save()

    try:
        # Générer un chemin unique avec horodatage pour la relance
        _, _, csv_prefix = get_load_testing_paths(campaign)

        # 1. Exécution de Locust
        run_locust_for_campaign(campaign, csv_prefix)

        # 2. Parsing du fichier CSV
        stats = parse_locust_stats_csv(csv_prefix)

        # 3. Création du nouvel enregistrement en base de données
        result = create_result_for_campaign(campaign, stats)

        campaign.status = CampagneTest.Status.COMPLETED
        campaign.ended_at = timezone.now()
        campaign.save()

        return result

    except Exception as e:
        campaign.status = CampagneTest.Status.FAILED
        campaign.ended_at = timezone.now()
        campaign.save()
        raise e


def get_result_statistics(user):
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


import subprocess
from django import db
from django.utils import timezone


def execute_campaign_test(campaign):
    """Orchestre l'exécution d'un test (supporte le relancement)."""
    # 1. Réinitialisation des dates et passage en RUNNING
    campaign.status = CampagneTest.Status.RUNNING
    campaign.started_at = timezone.now()
    campaign.ended_at = None
    
    # 2. Génération d'un sous-dossier / prefix unique basé sur le timestamp
    backend_root, locustfile, csv_prefix = get_load_testing_paths(campaign)
    campaign.csv_prefix = str(csv_prefix)
    campaign.save()

    try:
        # Lancer Locust
        run_locust_for_campaign(campaign, csv_prefix)

        # Parser le CSV généré
        stats = parse_locust_stats_csv(csv_prefix)

        # Enregistrer le nouveau résultat dans l'historique
        result = create_result_for_campaign(campaign, stats)

        campaign.status = CampagneTest.Status.COMPLETED
        campaign.ended_at = timezone.now()
        campaign.save()

        return result

    except Exception as e:
        campaign.status = CampagneTest.Status.FAILED
        campaign.ended_at = timezone.now()
        campaign.save()
        raise e


import csv
import os

def parse_locust_failure_reason(csv_prefix):
    """
    Lit le fichier <csv_prefix>_failures.csv généré par Locust
    et extrait le message d'erreur explicite.
    """
    failures_csv_path = f"{csv_prefix}_failures.csv"
    
    if not os.path.exists(failures_csv_path):
        return None

    try:
        with open(failures_csv_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                error_msg = row.get('Error') or row.get('Message')
                if error_msg:
                    # Nettoyage si entouré par CatchResponseError(...)
                    if "CatchResponseError(" in error_msg:
                        cleaned_msg = error_msg.replace("CatchResponseError('", "").replace("')", "").replace('"', '')
                        return cleaned_msg
                    return error_msg
    except Exception as e:
        print(f"Erreur lors de la lecture du fichier failures CSV: {e}")

    return None


def create_result_for_campaign(campaign, stats):
    # On extrait l'erreur du fichier _failures.csv
    failure_reason = parse_locust_failure_reason(campaign.csv_prefix)
    
    result = ResultatTest.objects.create(
        campaign=campaign,
        total_requests=stats.get('total_requests', 0),
        failed_requests=stats.get('failed_requests', 0),
        success_rate=stats.get('success_rate', 0.0),
        average_response_time=stats.get('average_response_time', 0.0),
        min_response_time=stats.get('min_response_time', 0.0),     # 👈 Ajouté ici
        max_response_time=stats.get('max_response_time', 0.0),
        throughput=stats.get('throughput', 0.0),
        error_rate=stats.get('error_rate', 0.0),
        failure_reason=failure_reason,  # 👈 Enregistré en BDD !

        ai_report=stats.get('ai_report', ''),
        ai_recommendation=stats.get('ai_recommendation', ''),
        is_anomaly=stats.get('is_anomaly', False),
        confidence_score=stats.get('confidence_score', None),
    )
    return result



# # IA dynamique : 

# import joblib
# import pandas as pd
# import os
# from django.conf import settings
# import numpy as np  # 👈 Assure-toi que cette ligne est bien présente en haut du fichier

# # 🟢 Remonte d'un niveau depuis le backend-django, puis va dans ai-service-fastapi/models
# MODEL_DIR = (settings.BASE_DIR / '..' / 'ai-service-fastapi' / 'models').resolve()

# MODEL_PATH = MODEL_DIR / 'anomaly_detector_model.pkl'
# SCALER_PATH = MODEL_DIR / 'scaler.pkl'

# try:
#     model = joblib.load(MODEL_PATH)
#     scaler = joblib.load(SCALER_PATH)
#     print("Modèle IA et Scaler chargés avec succès depuis ai-service-fastapi/models !")
# except Exception as e:
#     model = None
#     scaler = None
#     print(f"⚠️ Attention : Impossible de charger le modèle ou le scaler ({e}).")


# def get_endpoint_dynamic_baseline(path, max_history=10):
#     """Récupère la baseline dynamique basée sur les 10 derniers tests."""
#     recent_results = ResultatTest.objects.filter(
#         campaign__endpoint__path=path,  # Adapte selon la relation exacte vers ton endpoint
#         success_rate=100.0
#     ).order_by('-id')[:max_history]

#     times = [r.average_response_time for r in recent_results]
    
#     if not times:
#         return {
#             'has_history': False,
#             'mean_response_time': 300.0, 
#             'std_response_time': 50.0,
#             'count': 0
#         }
    
#     mean_time = float(np.mean(times))
#     std_time = float(np.std(times)) if len(times) > 1 and np.std(times) > 0 else (mean_time * 0.2)

#     return {
#         'has_history': True,
#         'mean_response_time': mean_time,
#         'std_response_time': std_time,
#         'count': len(times)
#     }


# def analyze_campaign_with_ai(campaign, stats):
#     """Analyse les métriques avec l'IA, gère le mode secours en cas d'incompatibilité."""
#     endpoint = getattr(campaign, 'endpoint', None)
#     path = endpoint.path if endpoint else 'default_path'
    
#     baseline = get_endpoint_dynamic_baseline(path, max_history=10)
    
#     current_avg_time = stats.get('average_response_time', 0.0)
#     historical_mean = baseline['mean_response_time']
#     deviation_ratio = current_avg_time / (historical_mean + 1e-5) 
    
#     features_data = {
#         'number_of_users': campaign.number_of_users,
#         'spawn_rate': campaign.spawn_rate,
#         'duration': campaign.duration,
#         'average_response_time': current_avg_time,
#         'throughput': stats.get('throughput', 0.0),
#         'total_requests': stats.get('total_requests', 0),
#         'load_intensity': campaign.number_of_users * campaign.spawn_rate,
#         'requests_per_ms': stats.get('total_requests', 0) / (current_avg_time + 1e-5),
#         'calculated_failure_rate': stats.get('failed_requests', 0) / (stats.get('total_requests', 1) + 1e-5),
#     }
    
#     is_anomaly = 0
#     confidence_score = 0.0

#     if model and scaler:
#         try:
#             df_input = pd.DataFrame([features_data])
#             X_scaled = scaler.transform(df_input)
#             is_anomaly = int(model.predict(X_scaled)[0])
#             if hasattr(model, "predict_proba"):
#                 probabilities = model.predict_proba(X_scaled)[0]
#                 confidence_score = float(max(probabilities) * 100)
#         except Exception as e:
#             print(f"⚠️ Avertissement IA (mode secours activé) : {e}")
#             if current_avg_time > 1000.0 or stats.get('failed_requests', 0) > 0:
#                 is_anomaly = 1
#                 confidence_score = 80.0
#     else:
#         if current_avg_time > 1000.0 or stats.get('failed_requests', 0) > 0:
#             is_anomaly = 1
#             confidence_score = 80.0

#     return {
#         "is_anomaly": is_anomaly,
#         "status": "ANOMALIE" if is_anomaly == 1 else "NORMAL",
#         "confidence_score": round(confidence_score, 2),
#         "baseline_info": baseline,
#         "deviation_ratio": round(deviation_ratio, 2)
#     }


# def create_result_for_campaign(campaign, stats):
#     """Crée le résultat en y incluant l'analyse de l'IA."""
#     failure_reason = parse_locust_failure_reason(campaign.csv_prefix)
    
#     # 🤖 Appel de l'IA avant l'enregistrement en BDD
#     ai_analysis = analyze_campaign_with_ai(campaign, stats)
    
#     result = ResultatTest.objects.create(
#         campaign=campaign,
#         total_requests=stats.get('total_requests', 0),
#         failed_requests=stats.get('failed_requests', 0),
#         success_rate=stats.get('success_rate', 0.0),
#         average_response_time=stats.get('average_response_time', 0.0),
#         min_response_time=stats.get('min_response_time', 0.0),
#         max_response_time=stats.get('max_response_time', 0.0),
#         throughput=stats.get('throughput', 0.0),
#         error_rate=stats.get('error_rate', 0.0),
#         failure_reason=failure_reason,
        
#         # Champs IA (assure-toi qu'ils existent dans ton modèle ResultatTest)
#         is_anomaly=ai_analysis['is_anomaly'],
#         confidence_score=ai_analysis['confidence_score'],
#     )
#     return result






#-----------------------------------------------------------------------------------------------------------------------------------------------------------------------
# import joblib
# import pandas as pd
# import os
# from django.conf import settings
# import numpy as np

# # 🟢 Chargement du modèle IA et du Scaler
# MODEL_DIR = (settings.BASE_DIR / '..' / 'ai-service-fastapi' / 'models').resolve()
# MODEL_PATH = MODEL_DIR / 'anomaly_detector_model.pkl'
# SCALER_PATH = MODEL_DIR / 'scaler.pkl'

# try:
#     model = joblib.load(MODEL_PATH)
#     scaler = joblib.load(SCALER_PATH)
#     print("Modèle IA et Scaler chargés avec succès depuis ai-service-fastapi/models !")
# except Exception as e:
#     model = None
#     scaler = None
#     print(f"⚠️ Attention : Impossible de charger le modèle ou le scaler ({e}).")


# def get_endpoint_dynamic_baseline(path, max_history=10):
#     """Récupère la baseline dynamique basée sur les 10 derniers tests réussis."""
#     recent_results = ResultatTest.objects.filter(
#         campaign__endpoint__path=path, 
#         success_rate=100.0
#     ).order_by('-id')[:max_history]

#     times = [r.average_response_time for r in recent_results]
    
#     if not times:
#         return {
#             'has_history': False,
#             'mean_response_time': 300.0, 
#             'std_response_time': 50.0,
#             'count': 0
#         }
    
#     mean_time = float(np.mean(times))
#     std_time = float(np.std(times)) if len(times) > 1 and np.std(times) > 0 else (mean_time * 0.2)

#     return {
#         'has_history': True,
#         'mean_response_time': mean_time,
#         'std_response_time': std_time,
#         'count': len(times)
#     }


# def analyze_campaign_with_ai(campaign, stats):
#     """
#     Analyse hybride intelligente : 
#     1. Vérification des erreurs techniques (Règle absolue)
#     2. Vérification par rapport à la baseline dynamique (S'adapte aux optimisations)
#     3. Analyse comportementale par l'IA (ou mode secours)
#     """
#     endpoint = getattr(campaign, 'endpoint', None)
#     path = endpoint.path if endpoint else 'default_path'
    
#     baseline = get_endpoint_dynamic_baseline(path, max_history=10)
    
#     current_avg_time = stats.get('average_response_time', 0.0)
#     failed_requests = stats.get('failed_requests', 0)
#     total_requests = stats.get('total_requests', 0)
    
#     historical_mean = baseline['mean_response_time']
#     historical_std = baseline['std_response_time']
    
#     deviation_ratio = current_avg_time / (historical_mean + 1e-5) 
    
#     is_anomaly = 0
#     confidence_score = 50.0

#     # NIVEAU 1 : RÈGLE ABSOLUE (Erreurs techniques)

#     if failed_requests > 0:
#         is_anomaly = 1
#         confidence_score = 100.0
        
#     # NIVEAU 2 : BASELINE DYNAMIQUE (Régression)

#     elif baseline['has_history'] and current_avg_time > (historical_mean + (1.5 * historical_std)):
#         is_anomaly = 1
#         confidence_score = 85.0

#     # NIVEAU 3 : ANALYSE PAR L'IA (Modèle .pkl)

#     else:
#         features_data = {
#             'number_of_users': campaign.number_of_users,
#             'spawn_rate': campaign.spawn_rate,
#             'duration': campaign.duration,
#             'average_response_time': current_avg_time,
#             'throughput': stats.get('throughput', 0.0),
#             'total_requests': total_requests,
#             'load_intensity': campaign.number_of_users * campaign.spawn_rate,
#             'requests_per_ms': total_requests / (current_avg_time + 1e-5),
#             'calculated_failure_rate': failed_requests / (total_requests + 1e-5),
#         }
        
#         if model and scaler:
#             try:
#                 df_input = pd.DataFrame([features_data])
#                 X_scaled = scaler.transform(df_input)
#                 is_anomaly = int(model.predict(X_scaled)[0])
#                 if hasattr(model, "predict_proba"):
#                     probabilities = model.predict_proba(X_scaled)[0]
#                     confidence_score = float(max(probabilities) * 100)
#             except Exception as e:
#                 # Mode secours si le modèle .pkl plante
#                 is_anomaly = 0
#                 confidence_score = 70.0
#         else:
#             is_anomaly = 0
#             confidence_score = 60.0

#     return {
#         "is_anomaly": is_anomaly,
#         "status": "ANOMALIE" if is_anomaly == 1 else "NORMAL",
#         "confidence_score": round(confidence_score, 2),
#         "baseline_info": baseline,
#         "deviation_ratio": round(deviation_ratio, 2)
#     }


# def create_result_for_campaign(campaign, stats):
#     """Crée l'enregistrement du résultat en y incluant l'analyse de l'IA et les raisons d'échec."""
#     failure_reason = parse_locust_failure_reason(campaign.csv_prefix)
    
#     # Appel de l'analyse hybride (IA + Règles + Baseline)
#     ai_analysis = analyze_campaign_with_ai(campaign, stats)
    
#     result = ResultatTest.objects.create(
#         campaign=campaign,
#         total_requests=stats.get('total_requests', 0),
#         failed_requests=stats.get('failed_requests', 0),
#         success_rate=stats.get('success_rate', 0.0),
#         average_response_time=stats.get('average_response_time', 0.0),
#         min_response_time=stats.get('min_response_time', 0.0),
#         max_response_time=stats.get('max_response_time', 0.0),
#         throughput=stats.get('throughput', 0.0),
#         error_rate=stats.get('error_rate', 0.0),
#         failure_reason=failure_reason,
#         is_anomaly=ai_analysis['is_anomaly'],
#         confidence_score=ai_analysis['confidence_score'],
#     )
#     return result






import joblib
import pandas as pd
import os
import requests
from django.conf import settings
import numpy as np

# 🟢 Chargement du modèle IA et du Scaler
MODEL_DIR = (settings.BASE_DIR / '..' / 'ai-service-fastapi' / 'models').resolve()
MODEL_PATH = MODEL_DIR / 'anomaly_detector_model.pkl'
SCALER_PATH = MODEL_DIR / 'scaler.pkl'

try:
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    print("Modèle IA et Scaler chargés avec succès depuis ai-service-fastapi/models !")
except Exception as e:
    model = None
    scaler = None
    print(f"⚠️ Attention : Impossible de charger le modèle ou le scaler ({e}).")


def get_endpoint_dynamic_baseline(path, max_history=10):
    """Récupère la baseline dynamique basée sur les 10 derniers tests réussis."""
    recent_results = ResultatTest.objects.filter(
        campaign__endpoint__path=path, 
        success_rate=100.0
    ).order_by('-id')[:max_history]

    times = [r.average_response_time for r in recent_results]
    
    if not times:
        return {
            'has_history': False,
            'mean_response_time': 300.0, 
            'std_response_time': 50.0,
            'count': 0
        }
    
    mean_time = float(np.mean(times))
    # Utilisation de la règle du double (mean * 2) demandée par ton encadrante
    return {
        'has_history': True,
        'mean_response_time': mean_time,
        'count': len(times)
    }


# def analyze_campaign_with_ai(campaign, stats):
#     """
#     Analyse hybride : 
#     1. Règle absolue (Erreurs techniques)
#     2. Règle du double de la moyenne (mean * 2)
#     3. Modèle ML (.pkl)
#     """
#     endpoint = getattr(campaign, 'endpoint', None)
#     path = endpoint.path if endpoint else 'default_path'
    
#     baseline = get_endpoint_dynamic_baseline(path, max_history=10)
    
#     current_avg_time = stats.get('average_response_time', 0.0)
#     failed_requests = stats.get('failed_requests', 0)
#     total_requests = stats.get('total_requests', 0)
    
#     historical_mean = baseline['mean_response_time']
    
#     is_anomaly = 0
#     confidence_score = 50.0

#     # NIVEAU 1 : RÈGLE ABSOLUE (Erreurs)
#     if failed_requests > 0:
#         is_anomaly = 1
#         confidence_score = 100.0

#     # NIVEAU 2 : RÈGLE CRITIQUE DES 3 SECONDES (SLA Inacceptable)
#     elif current_avg_time > 3000.0:
#         is_anomaly = 1
#         confidence_score = 95.0
        
#     # NIVEAU 3 : RÈGLEMENT STRICT (Le double de la moyenne historique)
#     elif baseline['has_history'] and current_avg_time > (historical_mean * 2):
#         is_anomaly = 1
#         confidence_score = 90.0

#     # NIVEAU 4 : MODÈLE PRÉDICTIF (Random Forest .pkl)
#     else:
#         features_data = {
#             'number_of_users': campaign.number_of_users,
#             'spawn_rate': campaign.spawn_rate,
#             'duration': campaign.duration,
#             'average_response_time': current_avg_time,
#             'throughput': stats.get('throughput', 0.0),
#             'total_requests': total_requests,
#             'load_intensity': campaign.number_of_users * campaign.spawn_rate,
#             'requests_per_ms': total_requests / (current_avg_time + 1e-5),
#             'calculated_failure_rate': failed_requests / (total_requests + 1e-5),
#         }
        
#         if model and scaler:
#             try:
#                 df_input = pd.DataFrame([features_data])
#                 X_scaled = scaler.transform(df_input)
#                 is_anomaly = int(model.predict(X_scaled)[0])
#                 if hasattr(model, "predict_proba"):
#                     probabilities = model.predict_proba(X_scaled)[0]
#                     confidence_score = float(max(probabilities) * 100)
#             except Exception as e:
#                 is_anomaly = 0
#                 confidence_score = 70.0

#     return {
#         "is_anomaly": is_anomaly,
#         "status": "ANOMALIE" if is_anomaly == 1 else "NORMAL",
#         "confidence_score": round(confidence_score, 2),
#         "historical_mean": historical_mean
#     }


def analyze_campaign_with_ai(campaign, stats):
    endpoint = getattr(campaign, 'endpoint', None)
    path = endpoint.path if endpoint else 'default_path'
    
    baseline = get_endpoint_dynamic_baseline(path, max_history=10)
    
    current_avg_time = stats.get('average_response_time', 0.0)
    failed_requests = stats.get('failed_requests', 0)
    total_requests = stats.get('total_requests', 0)
    
    historical_mean = baseline['mean_response_time']
    
    is_anomaly = 0
    confidence_score = 50.0

    # 1. PRÉPARATION DES FEATURES POUR LE MODÈLE ML (Utile aussi pour évaluer la probabilité)
    features_data = {
        'number_of_users': campaign.number_of_users,
        'spawn_rate': campaign.spawn_rate,
        'duration': campaign.duration,
        'average_response_time': current_avg_time,
        'throughput': stats.get('throughput', 0.0),
        'total_requests': total_requests,
        'load_intensity': campaign.number_of_users * campaign.spawn_rate,
        'requests_per_ms': total_requests / (current_avg_time + 1e-5),
        'calculated_failure_rate': failed_requests / (total_requests + 1e-5),
    }

    # Récupération de la probabilité brute du Random Forest si le modèle existe
    ml_confidence = 75.0
    if model and scaler:
        try:
            df_input = pd.DataFrame([features_data])
            X_scaled = scaler.transform(df_input)
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(X_scaled)[0]
                # max(probabilities) donne la certitude du modèle (ex: 0.92 -> 92%)
                ml_confidence = float(max(probabilities) * 100)
        except Exception:
            pass

    # NIVEAU 1 : RÈGLE ABSOLUE (Erreurs techniques)
    if failed_requests > 0:
        is_anomaly = 1
        # Plus il y a d'erreurs par rapport au total, plus la confiance tend vers 100%
        failure_ratio = failed_requests / (total_requests + 1e-5)
        confidence_score = min(90.0 + (failure_ratio * 10), 100.0)

    # NIVEAU 2 : RÈGLE CRITIQUE DES 3 SECONDES (SLA Inacceptable)
    elif current_avg_time > 3000.0:
        is_anomaly = 1
        # Score proportionnel à l'excès au-dessus de 3000ms
        excess_ratio = current_avg_time / 3000.0
        confidence_score = min(85.0 + (excess_ratio * 5), 98.0)
        
    # NIVEAU 3 : RÈGLEMENT STRICT (Le double de la moyenne historique)
    elif baseline['has_history'] and current_avg_time > (historical_mean * 2):
        is_anomaly = 1
        # Plus l'écart avec le double de la moyenne est grand, plus le score monte
        ratio = current_avg_time / (historical_mean * 2)
        confidence_score = min(80.0 + (ratio * 5), 95.0)

    # NIVEAU 4 : MODÈLE PRÉDICTIF PUR (Random Forest .pkl)
# NIVEAU 4 : MODÈLE PRÉDICTIF PUR (Random Forest .pkl)
    else:
        if model and scaler:
            try:
                ml_prediction = int(model.predict(X_scaled)[0])
                
                # 🟢 CORRECTION : Ne valider l'anomalie du modèle ML que si 
                # le temps de réponse dépasse au moins la moyenne historique (ou s'en approche)
                if ml_prediction == 1:
                    if not baseline['has_history'] or current_avg_time > historical_mean:
                        is_anomaly = 1
                        confidence_score = ml_confidence
                    else:
                        # Faux positif détecté par le ML : le temps est inférieur à la moyenne !
                        is_anomaly = 0
                        confidence_score = 50.0
                else:
                    is_anomaly = 0
                    confidence_score = ml_confidence
                    
            except Exception:
                is_anomaly = 0
                confidence_score = 60.0
        else:
            is_anomaly = 0
            confidence_score = 50.0

    return {
        "is_anomaly": is_anomaly,
        "status": "ANOMALIE" if is_anomaly == 1 else "NORMAL",
        "confidence_score": round(confidence_score, 2),
        "historical_mean": historical_mean
    }


# def send_anomaly_to_n8n(campaign, stats, ai_analysis):
#     """Envoie un JSON brut vers le Webhook n8n si une anomalie est détectée."""
#     if ai_analysis["is_anomaly"] == 1:
#         endpoint = getattr(campaign, 'endpoint', None)
#         payload = {
#             "campaign_id": campaign.id,
#             "campaign_name": campaign.name,
#             "endpoint": endpoint.path if endpoint else "N/A",
#             "timestamp": str(campaign.ended_at),
#             "is_anomaly": True,
#             "confidence_score": ai_analysis["confidence_score"],
#             "metrics": {
#                 "average_response_time": stats.get('average_response_time', 0.0),
#                 "historical_mean": ai_analysis["historical_mean"],
#                 "success_rate": stats.get('success_rate', 0.0),
#                 "throughput": stats.get('throughput', 0.0),
#                 "total_requests": stats.get('total_requests', 0),
#                 "failed_requests": stats.get('failed_requests', 0)
#             }
#         }
        
#         # Remplace par ton URL de webhook n8n réelle
#         n8n_webhook_url = "http://localhost:5678/webhook-test/e5f1e1f0-d949-4bec-acde-fe4cd16a3abc"
        
#         try:
#             requests.post(n8n_webhook_url, json=payload, timeout=5)
#             print("📤 Données d'anomalie envoyées avec succès vers le webhook n8n.")
#         except Exception as e:
#             print(f"⚠️ Échec de l'envoi du webhook n8n : {e}")
from django.contrib.auth import get_user_model # 🟢 Importe le modèle utilisateur Django
def send_anomaly_to_n8n(campaign, stats, ai_analysis, result_id): # Ajoute result_id en paramètre
    if ai_analysis["is_anomaly"] == 1:
        endpoint = getattr(campaign, 'endpoint', None)

        # 🟢 Récupération de l'e-mail via l'ID de l'utilisateur (campaign.user_id)
        User = get_user_model()
        user_email = "default@example.com"
        try:
            # Si le champ dans Campaign s'appelle user_id ou user
            user_id = getattr(campaign, 'user_id', None) or getattr(getattr(campaign, 'user', None), 'id', None)
            if user_id:
                user_obj = User.objects.get(pk=user_id)
                user_email = user_obj.email
        except Exception as e:
            print(f"⚠️ Impossible de récupérer l'email de l'utilisateur : {e}")
        
        payload = {
            "test_id": result_id, # 🟢 Indispensable pour que l'Étape 2 puisse recevoir le rapport de l'IA !
            "campaign_id": campaign.id,
            "campaign_name": campaign.name,
            "user_email": user_email, # 🟢 On l'injecte proprement ici
            "endpoint": endpoint.path if endpoint else "N/A",
            "timestamp": str(campaign.ended_at),
            "is_anomaly": True,
            "confidence_score": ai_analysis["confidence_score"],
            "metrics": {
                "average_response_time": stats.get('average_response_time', 0.0),
                "historical_mean": ai_analysis["historical_mean"],
                "success_rate": stats.get('success_rate', 0.0),
                "throughput": stats.get('throughput', 0.0),
                "total_requests": stats.get('total_requests', 0),
                "failed_requests": stats.get('failed_requests', 0)
            }
        }
        #avec adresse de production n8n
        n8n_webhook_url = "http://localhost:5678/webhook/e5f1e1f0-d949-4bec-acde-fe4cd16a3abc"
        
        try:
            requests.post(n8n_webhook_url, json=payload, timeout=30)
            print("📤 Données d'anomalie envoyées avec succès vers le webhook n8n.")
        except Exception as e:
            print(f"⚠️ Échec de l'envoi du webhook n8n : {e}")


# def create_result_for_campaign(campaign, stats):
#     """Crée le résultat en BDD, applique l'IA, et déclenche n8n si besoin."""
#     failure_reason = parse_locust_failure_reason(campaign.csv_prefix)
    
#     # 🤖 Analyse IA
#     ai_analysis = analyze_campaign_with_ai(campaign, stats)
    
#     result = ResultatTest.objects.create(
#         campaign=campaign,
#         total_requests=stats.get('total_requests', 0),
#         failed_requests=stats.get('failed_requests', 0),
#         success_rate=stats.get('success_rate', 0.0),
#         average_response_time=stats.get('average_response_time', 0.0),
#         min_response_time=stats.get('min_response_time', 0.0),
#         max_response_time=stats.get('max_response_time', 0.0),
#         throughput=stats.get('throughput', 0.0),
#         error_rate=stats.get('error_rate', 0.0),
#         failure_reason=failure_reason,
#         is_anomaly=ai_analysis['is_anomaly'],
#         confidence_score=ai_analysis['confidence_score'],
#     )
    
    # 🚀 Déclenchement automatique de n8n si c'est une anomalie
    #send_anomaly_to_n8n(campaign, stats, ai_analysis)


def create_result_for_campaign(campaign, stats):
    failure_reason = parse_locust_failure_reason(campaign.csv_prefix)
    ai_analysis = analyze_campaign_with_ai(campaign, stats)
    
    result = ResultatTest.objects.create(
        campaign=campaign,
        total_requests=stats.get('total_requests', 0),
        failed_requests=stats.get('failed_requests', 0),
        success_rate=stats.get('success_rate', 0.0),
        average_response_time=stats.get('average_response_time', 0.0),
        min_response_time=stats.get('min_response_time', 0.0),
        max_response_time=stats.get('max_response_time', 0.0),
        throughput=stats.get('throughput', 0.0),
        error_rate=stats.get('error_rate', 0.0),
        failure_reason=failure_reason,
        is_anomaly=ai_analysis['is_anomaly'],
        confidence_score=ai_analysis['confidence_score'],
    )
    
    # 🚀 Passer le result.id ici
    send_anomaly_to_n8n(campaign, stats, ai_analysis, result.id)
    
    
    return result