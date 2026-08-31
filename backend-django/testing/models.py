from django.conf import settings
from django.db import models


class CampagneTest(models.Model):
    class TestType(models.TextChoices):
        FUNCTIONAL = 'FUNCTIONAL', 'FUNCTIONAL'
        LOAD = 'LOAD', 'LOAD'
        STRESS = 'STRESS', 'STRESS'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'PENDING'
        RUNNING = 'RUNNING', 'RUNNING'
        COMPLETED = 'COMPLETED', 'COMPLETED'
        FAILED = 'FAILED', 'FAILED'
        CANCELLED = 'CANCELLED', 'CANCELLED'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='test_campaigns',
    )
    api = models.ForeignKey(
        'apis.Api',
        on_delete=models.CASCADE,
        related_name='test_campaigns',
    )
    endpoint = models.ForeignKey(
        'apis.Endpoint',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='test_campaigns',
    )
    name = models.CharField(max_length=255)
    test_type = models.CharField(max_length=20, choices=TestType.choices)
    number_of_users = models.PositiveIntegerField()
    duration = models.PositiveIntegerField(help_text='Duration in seconds')
    spawn_rate = models.PositiveIntegerField(default=5, help_text='Number of users spawned per second')
    csv_prefix = models.CharField(max_length=500, blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.api})"


# class ResultatTest(models.Model):
# 	campaign = models.ForeignKey(
# 		'testing.CampagneTest',
# 		on_delete=models.CASCADE,
# 		related_name='results',
# 	)
# 	success_rate = models.FloatField()
# 	error_rate = models.FloatField()
# 	average_response_time = models.FloatField()
# 	min_response_time = models.FloatField()
# 	max_response_time = models.FloatField()
# 	throughput = models.FloatField()
# 	total_requests = models.IntegerField()
# 	failed_requests = models.IntegerField()
# 	created_at = models.DateTimeField(auto_now_add=True)
# 	updated_at = models.DateTimeField(auto_now=True)

# 	def __str__(self):
# 		return f"Result {self.id} for {self.campaign}"
    

# class ResultatTest(models.Model):
#     campaign = models.ForeignKey(
#         'testing.CampagneTest',
#         on_delete=models.CASCADE,
#         related_name='results',
#     )
#     success_rate = models.FloatField()
#     error_rate = models.FloatField()
#     average_response_time = models.FloatField()
#     min_response_time = models.FloatField()
#     max_response_time = models.FloatField()
#     throughput = models.FloatField()
#     total_requests = models.IntegerField()
#     failed_requests = models.IntegerField()

    
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     def __str__(self):
#         return f"Result {self.id} for {self.campaign}"

class ResultatTest(models.Model):
    campaign = models.ForeignKey(
        'testing.CampagneTest',
        on_delete=models.CASCADE,
        related_name='results',
    )
    success_rate = models.FloatField()
    error_rate = models.FloatField()
    average_response_time = models.FloatField()
# 🟢 Ajouter null=True, blank=True, default=0.0
    min_response_time = models.FloatField(null=True, blank=True, default=0.0)
    max_response_time = models.FloatField(null=True, blank=True, default=0.0)
    throughput = models.FloatField()
    total_requests = models.IntegerField()
    failed_requests = models.IntegerField()
    
    # 🟢 Champ ajouté pour stocker l'erreur Locust
    failure_reason = models.TextField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    is_anomaly = models.BooleanField(default=False)
    confidence_score = models.FloatField(default=0.0)

    ai_report = models.TextField(null=True, blank=True, verbose_name="Rapport d'anomalie IA")
    ai_recommendation = models.TextField(null=True, blank=True, verbose_name="Recommandation technique")

    def __str__(self):
        return f"Result {self.id} for {self.campaign}"