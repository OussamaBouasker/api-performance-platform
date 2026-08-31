from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .serializers import GoogleAuthSerializer

from .models import CustomUser as User
from .permissions import IsAdmin, IsAdminOrSelf
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UpdateProfileSerializer,
    UserSerializer,
)
from .services import (
    reset_password_with_token,
    send_password_reset_email,
    send_verification_email,
    verify_email_token,
)


from .services import google_authenticate_or_create


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class VerifyEmailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token):
        try:
            user = verify_email_token(token)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class ResendVerificationAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        if user.is_email_verified:
            return Response({'detail': 'Email is already verified.'}, status=status.HTTP_400_BAD_REQUEST)

        send_verification_email(request, user)
        return Response({'detail': 'Verification email resent.'}, status=status.HTTP_200_OK)


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        send_password_reset_email(request, user)
        return Response({'detail': 'Password reset email sent.'}, status=status.HTTP_200_OK)


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = reset_password_with_token(
                serializer.validated_data['token'],
                serializer.validated_data['new_password'],
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'detail': 'Password has been reset.'}, status=status.HTTP_200_OK)


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


# class GoogleAuthAPIView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         serializer = LoginSerializer(data=request.data) if False else None
#         # use dedicated Google serializer to validate input

#         # serializer = GoogleAuthSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         id_token = serializer.validated_data['id_token']

#         try:
#             user, created = google_authenticate_or_create(id_token, request=request)
#         except ValueError as exc:
#             return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

#         refresh = RefreshToken.for_user(user)
#         return Response(
#             {
#                 'access': str(refresh.access_token),
#                 'refresh': str(refresh),
#                 'user': UserSerializer(user).data,
#             },
#             status=status.HTTP_200_OK,
#         )

class GoogleAuthAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = GoogleAuthSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        id_token = serializer.validated_data['id_token']

        try:
            user, created = google_authenticate_or_create(
                id_token,
                request=request
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Logout successful.'}, status=status.HTTP_205_RESET_CONTENT)


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


class UpdateProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = UpdateProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


# class ChangePasswordAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
#         serializer.is_valid(raise_exception=True)
#         user = request.user
#         old_password = serializer.validated_data['old_password']
#         new_password = serializer.validated_data['new_password']

#         if not user.check_password(old_password):
#             return Response({'old_password': 'Wrong password.'}, status=status.HTTP_400_BAD_REQUEST)

#         user.set_password(new_password)
#         user.save()
#         return Response({'detail': 'Password changed successfully.'}, status=status.HTTP_200_OK)

class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )

        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(
            serializer.validated_data['new_password']
        )
        user.save(update_fields=['password'])

        return Response(
            {
                'detail':
                    'Mot de passe modifié avec succès.'
            },
            status=status.HTTP_200_OK
        )


class AdminUserListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        users = User.objects.all()
        return Response(UserSerializer(users, many=True).data, status=status.HTTP_200_OK)


class AdminUserDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrSelf]

    def get_object(self, pk):
        try:
            return User.objects.get(pk=pk)
        except User.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, user)
        serializer = UpdateProfileSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_user = serializer.save()

        role = request.data.get('role')
        if role and request.user.role == request.user.Role.ADMIN:
            updated_user.role = role

        is_active = request.data.get('is_active')
        if is_active is not None and request.user.role == request.user.Role.ADMIN:
            updated_user.is_active = bool(is_active)

        updated_user.save()
        return Response(UserSerializer(updated_user).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, user)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db.models import Avg, Count

# Importe tes modèles (ajuste le chemin d'import selon la structure de tes apps)
from apis.models import Api
from testing.models import CampagneTest, ResultatTest


class UserDashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # 1. Nombre total d'APIs de l'utilisateur (ou toutes si ADMIN)
        if user.role == user.Role.ADMIN:
            total_apis = Api.objects.count()
            user_campaigns = CampagneTest.objects.all()
            user_results = ResultatTest.objects.all()
        else:
            total_apis = Api.objects.filter(user=user).count()
            user_campaigns = CampagneTest.objects.filter(user=user)
            user_results = ResultatTest.objects.filter(campaign__user=user)

        # 2. Nombre total de tests exécutés (campagnes terminées ou résultats générés)
        total_tests = user_results.count()

        # 3. Taux de succès moyen calculé à partir de ResultatTest
        avg_success = user_results.aggregate(Avg('success_rate'))['success_rate__avg']
        success_rate = round(avg_success, 1) if avg_success is not None else 0.0

        # Données réelles calculées
        data = {
            "total_apis": total_apis,
            "total_tests": total_tests,
            "success_rate": success_rate,
            "anomalies_count": 0  # Réservé pour le modèle IA ultérieur
        }

        return Response(data, status=status.HTTP_200_OK)



# from datetime import timedelta
# from django.utils import timezone
# from django.db.models import Avg
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from apis.models import Api
# from testing.models import CampagneTest, ResultatTest

# class UserDashboardView(APIView): # Ou le nom de votre classe actuelle
#     def get(self, request):
#         # 1. Vos données existantes pour les cartes du haut
#         total_apis = Api.objects.count()
#         total_tests = CampagneTest.objects.count()
        
#         completed_tests = ResultatTest.objects.count()
#         successful_results = ResultatTest.objects.filter(success_rate__gte=95.0).count()
#         success_rate = round((successful_results / completed_tests * 100), 1) if completed_tests > 0 else 0
        
#         anomalies_count = ResultatTest.objects.filter(is_anomaly=True).count()

#         # 2. Génération des données pour le graphique (les 7 derniers jours)
#         labels = []
#         values = []
        
#         today = timezone.now().date()
#         for i in range(6, -1, -1):
#             day = today - timedelta(days=i)
#             day_label = day.strftime('%a') # 'Lun', 'Mar', etc.
            
#             # Moyenne du temps de réponse pour ce jour-là
#             avg_time = ResultatTest.objects.filter(
#                 created_at__date=day
#             ).aggregate(Avg('average_response_time'))['average_response_time__avg'] or 0
            
#             labels.append(day_label)
#             values.append(round(avg_time, 2))

#         # 3. Réponse JSON unifiée (Cartes + Graphique)
#         data = {
#             "total_apis": total_apis,
#             "total_tests": total_tests,
#             "success_rate": success_rate,
#             "anomalies_count": anomalies_count,
#             "chart_data": {
#                 "labels": labels,
#                 "values": values
#             }
#         }
        
#         return Response(data)



from datetime import timedelta
from django.utils import timezone
from django.db.models import Avg
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from apis.models import Api
from testing.models import CampagneTest, ResultatTest

class UserDashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # 1. Filtrage selon le rôle (Admin voit tout, Utilisateur voit ses propres données)
        if user.role == user.Role.ADMIN:
            total_apis = Api.objects.count()
            user_campaigns = CampagneTest.objects.all()
            user_results = ResultatTest.objects.all()
        else:
            total_apis = Api.objects.filter(user=user).count()
            user_campaigns = CampagneTest.objects.filter(user=user)
            user_results = ResultatTest.objects.filter(campaign__user=user)

        # 2. Calculs des métriques globales
        total_tests = user_results.count()
        
        completed_tests = user_results.count()
        successful_results = user_results.filter(success_rate__gte=95.0).count()
        success_rate = round((successful_results / completed_tests * 100), 1) if completed_tests > 0 else 0.0
        
        # Filtrage sécurisé des anomalies pour l'utilisateur connecté
        anomalies_count = user_results.filter(is_anomaly=True).count()

        # 3. Génération des données pour le graphique (les 7 derniers jours)
        labels = []
        values = []
        
        today = timezone.now().date()
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_label = day.strftime('%a')  # 'Mon', 'Tue', etc.
            
            avg_time = user_results.filter(
                created_at__date=day
            ).aggregate(Avg('average_response_time'))['average_response_time__avg'] or 0
            
            labels.append(day_label)
            values.append(round(avg_time, 2))

        # 4. Réponse JSON unifiée
        data = {
            "total_apis": total_apis,
            "total_tests": total_tests,
            "success_rate": success_rate,
            "anomalies_count": anomalies_count,
            "chart_data": {
                "labels": labels,
                "values": values
            }
        }
        
        return Response(data, status=status.HTTP_200_OK)