from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CampagneTest, ResultatTest
from .permissions import IsAdminOrOwnerCampaign, IsAdminOrOwnerResult
from .serializers import CampagneTestSerializer, ResultatTestSerializer
from .services import (
    create_result_for_campaign,
    get_campaign_statistics,
    get_load_testing_paths,
    get_result_statistics,
    get_user_campaign_queryset,
    get_user_result_queryset,
    parse_locust_stats_csv,
    run_locust_for_campaign,
)


class CampagneTestViewSet(viewsets.ModelViewSet):
    serializer_class = CampagneTestSerializer
    permission_classes = [IsAuthenticated, IsAdminOrOwnerCampaign]
    queryset = CampagneTest.objects.all()

    def get_queryset(self):
        return get_user_campaign_queryset(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], url_path='statistics')
    def statistics(self, request):
        stats = get_campaign_statistics(request.user)
        return Response(stats, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='results')
    def results(self, request, pk=None):
        campaign = self.get_object()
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

            # Lancement de Locust et enregistrement des résultats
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
        campaign = serializer.validated_data.get('campaign')
        if campaign.user != self.request.user and self.request.user.role != self.request.user.Role.ADMIN:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You can only create results for your own campaigns.')
        serializer.save()

    @action(detail=False, methods=['get'], url_path='statistics')
    def statistics(self, request):
        stats = get_result_statistics(request.user)
        return Response(stats, status=status.HTTP_200_OK)


class CampaignHistoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, campaign_id):
        results = (
            ResultatTest.objects.filter(
                campaign_id=campaign_id, campaign__user=request.user
            )
            .order_by('-created_at')
            .values(
                'id',
                'created_at',
                'success_rate',
                'average_response_time',
                'throughput',
                'total_requests',
                'failed_requests',
                'error_rate',
                'failure_reason',

                'ai_report',           # 🟢 Ajouté
                'ai_recommendation',   # 🟢 Ajouté
                'is_anomaly',          # 🟢 Ajouté
                'confidence_score',    # 🟢 Ajouté
            )
        )
        return Response(list(results), status=status.HTTP_200_OK)








from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import ResultatTest # Remplace par ton vrai modèle

@csrf_exempt # À sécuriser plus tard par Token/API Key si besoin
def save_ai_report_from_n8n(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            test_id = data.get('test_id')
            report = data.get('ai_report')
            recommendation = data.get('ai_recommendation')

            # Récupération et mise à jour de l'objet
            test_obj = ResultatTest.objects.get(id=test_id)
            test_obj.ai_report = report
            test_obj.ai_recommendation = recommendation
            test_obj.save()

            return JsonResponse({'status': 'success', 'message': 'Rapport enregistré avec succès.'}, status=200)
        except ResultatTest.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Test non trouvé.'}, status=404)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Méthode non autorisée.'}, status=405)




# api de test 

import time
import random
from rest_framework.views import APIView
from rest_framework.response import Response

class SimulateAnomalyView(APIView):
    def get(self, request):
        # Paramètre optionnel pour forcer l'anomalie via l'URL (ex: ?lag=true)
        force_lag = request.GET.get('lag', 'false').lower() == 'true'
        
        # 30% de chance de simuler un ralentissement soudain (ou forcé par paramètre)
        if force_lag or random.random() < 0.3:
            # Simule un blocage / contention DB ou saturation (ex: 6 à 9 secondes de latence)
            delay = random.uniform(6.0, 9.5)
            time.sleep(delay)
            
            return Response({
                "status": "warning",
                "message": "Réponse ralentie artificiellement pour test de charge",
                "delay_seconds": round(delay, 2)
            }, status=200)
        
        # Comportement normal et rapide
        time.sleep(random.uniform(0.05, 0.15))
        return Response({
            "status": "success",
            "message": "Requête traitée normalement"
        }, status=200)
    



# import json
# from django.http import JsonResponse
# from django.views.decorators.csrf import csrf_exempt
# from .models import ResultatTest

# @csrf_exempt 
# def receive_ai_report(request):
#     if request.method == 'POST':
#         try:
#             data = json.loads(request.body)
#             test_id = data.get('test_id')
#             ai_report = data.get('ai_report')
#             ai_recommendation = data.get('ai_recommendation')

#             if test_id:
#                 test_obj = ResultatTest.objects.get(id=test_id)
#                 test_obj.ai_report = ai_report
#                 test_obj.ai_recommendation = ai_recommendation
#                 test_obj.save()

#             return JsonResponse({"status": "success", "message": "Rapport et recommandations enregistrés"})
#         except Exception as e:
#             return JsonResponse({"status": "error", "message": str(e)}, status=400)

#     return JsonResponse({"status": "error", "message": "Méthode non autorisée"}, status=400)

import json
import time
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import ResultatTest

@csrf_exempt 
def receive_ai_report(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            test_id = data.get('test_id')
            ai_report = data.get('ai_report')
            ai_recommendation = data.get('ai_recommendation')

            if not test_id:
                return JsonResponse({"status": "error", "message": "test_id manquant"}, status=400)

            # Mécanisme de sécurité : 3 essais au cas où la base de données n'a pas encore commité le test
            test_obj = None
            for _ in range(3):
                try:
                    test_obj = ResultatTest.objects.get(id=test_id)
                    break
                except ResultatTest.DoesNotExist:
                    time.sleep(1)

            if not test_obj:
                return JsonResponse({"status": "error", "message": f"ResultatTest avec l'ID {test_id} est introuvable."}, status=404)

            # Mise à jour des champs avec les rapports des agents IA
            test_obj.ai_report = ai_report
            test_obj.ai_recommendation = ai_recommendation
            test_obj.save()

            return JsonResponse({"status": "success", "message": "Rapport et recommandations enregistrés avec succès"})
            
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=400)

    return JsonResponse({"status": "error", "message": "Méthode non autorisée"}, status=405)



from datetime import timedelta
from django.utils import timezone
from django.db.models import Avg
from rest_framework.views import APIView
from rest_framework.response import Response
from apis.models import Api
from .models import CampagneTest, ResultatTest

class GlobalDashboardStatsView(APIView):
    def get(self, request):
        total_apis = Api.objects.count()
        total_tests = CampagneTest.objects.count()
        
        completed_tests = ResultatTest.objects.count()
        successful_results = ResultatTest.objects.filter(success_rate__gte=95.0).count()
        success_rate = round((successful_results / completed_tests * 100), 1) if completed_tests > 0 else 0
        
        anomalies_count = ResultatTest.objects.filter(is_anomaly=True).count()

        # 🟢 GÉNÉRATION DES DONNÉES DU GRAPHIQUE (Les 7 derniers jours)
        labels = []
        values = []
        
        today = timezone.now().date()
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_label = day.strftime('%a') # Ex: 'Lun', 'Mar', etc.
            
            # Moyenne du temps de réponse pour ce jour précis
            avg_time = ResultatTest.objects.filter(
                created_at__date=day
            ).aggregate(Avg('average_response_time'))['average_response_time__avg'] or 0
            
            labels.append(day_label)
            values.append(round(avg_time, 2))

        # Réponse JSON complète incluant chart_data
        data = {
            "total_apis": total_apis,
            "total_tests": total_tests,
            "success_rate": success_rate,
            "anomalies_count": anomalies_count,
            "chart_data": {  # <--- C'est cette partie qui manquait dans la réponse de votre API
                "labels": labels,
                "values": values
            }
        }
        
        return Response(data)