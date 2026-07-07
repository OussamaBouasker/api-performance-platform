from django.contrib import admin

from .models import CampagneTest


@admin.register(CampagneTest)
class CampagneTestAdmin(admin.ModelAdmin):
	list_display = ('id', 'name', 'api', 'user', 'test_type', 'number_of_users', 'status', 'created_at')
	list_filter = ('test_type', 'status', 'created_at')
	search_fields = ('name', 'api__name', 'user__email', 'user__username')
	ordering = ('-created_at',)


from .models import ResultatTest


@admin.register(ResultatTest)
class ResultatTestAdmin(admin.ModelAdmin):
	list_display = (
		'id', 'campaign', 'success_rate', 'error_rate', 'average_response_time', 'throughput', 'total_requests', 'failed_requests', 'created_at'
	)
	list_filter = ('created_at',)
	search_fields = ('campaign__name', 'campaign__api__name')
	ordering = ('-created_at',)
