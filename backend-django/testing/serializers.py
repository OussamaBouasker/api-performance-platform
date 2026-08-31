from rest_framework import serializers
from django.utils import timezone

from .models import CampagneTest, ResultatTest
from apis.models import Api, Endpoint


class CampagneTestSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = CampagneTest
        fields = [
            'id',
            'user',
            'api',
            'endpoint',
            'name',
            'test_type',
            'number_of_users',
            'duration',
            'spawn_rate',
            'status',
            'started_at',
            'ended_at',
            'csv_prefix',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at', 'csv_prefix']

    def validate_number_of_users(self, value):
        if value <= 0:
            raise serializers.ValidationError('number_of_users must be greater than 0.')
        return value

    def validate_duration(self, value):
        if value <= 0:
            raise serializers.ValidationError('duration must be greater than 0 (seconds).')
        return value

    def validate_spawn_rate(self, value):
        if value <= 0:
            raise serializers.ValidationError('spawn_rate must be greater than 0.')
        return value

    endpoint = serializers.PrimaryKeyRelatedField(queryset=Endpoint.objects.all(), required=False, allow_null=True)

    def validate_api(self, value):
        request = self.context.get('request')
        # ensure the API belongs to the user unless admin
        if request and request.user and request.user.role != request.user.Role.ADMIN:
            if value.user != request.user:
                raise serializers.ValidationError('You can only create campaigns for your own APIs.')
        return value

    def validate_endpoint(self, value):
        request = self.context.get('request')
        if request and request.user and request.user.role != request.user.Role.ADMIN:
            if value.api.user != request.user:
                raise serializers.ValidationError('You can only use endpoints for your own APIs.')
        return value

    def validate(self, attrs):
        api = attrs.get('api')
        endpoint = attrs.get('endpoint')
        if endpoint and api and endpoint.api != api:
            raise serializers.ValidationError('The selected endpoint must belong to the same API as the campaign.')
        return attrs

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['user'] = user
        # default status is handled by model
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Prevent changing owner
        validated_data.pop('user', None)
        return super().update(instance, validated_data)


class ResultatTestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultatTest
        fields = [
            'id',
            'campaign',
            'success_rate',
            'error_rate',
            'average_response_time',
            'min_response_time',
            'max_response_time',
            'throughput',
            'total_requests',
            'failed_requests',
            'failure_reason',  # for errors
            'ai_report',          # <-- Ajouté ici
            'ai_recommendation',  # <-- Ajouté ici
            'is_anomaly',           # <--- Assure-toi qu'il est bien listé ici
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_success_rate(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError('success_rate must be between 0 and 100.')
        return value

    def validate_error_rate(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError('error_rate must be between 0 and 100.')
        return value

    def validate_average_response_time(self, value):
        if value < 0:
            raise serializers.ValidationError('average_response_time must be >= 0.')
        return value

    def validate_min_response_time(self, value):
        if value < 0:
            raise serializers.ValidationError('min_response_time must be >= 0.')
        return value

    def validate_max_response_time(self, value):
        if value < 0:
            raise serializers.ValidationError('max_response_time must be >= 0.')
        return value

    def validate_throughput(self, value):
        if value < 0:
            raise serializers.ValidationError('throughput must be >= 0.')
        return value

    def validate_total_requests(self, value):
        if value < 0:
            raise serializers.ValidationError('total_requests must be >= 0.')
        return value

    def validate_failed_requests(self, value):
        if value < 0:
            raise serializers.ValidationError('failed_requests must be >= 0.')
        return value

    def validate(self, attrs):
        total = attrs.get('total_requests', None)
        failed = attrs.get('failed_requests', None)
        min_rt = attrs.get('min_response_time', None)
        avg_rt = attrs.get('average_response_time', None)
        max_rt = attrs.get('max_response_time', None)

        if total is not None and failed is not None and failed > total:
            raise serializers.ValidationError('failed_requests cannot be greater than total_requests.')

        if min_rt is not None and avg_rt is not None and min_rt > avg_rt:
            raise serializers.ValidationError('min_response_time cannot be greater than average_response_time.')

        if avg_rt is not None and max_rt is not None and avg_rt > max_rt:
            raise serializers.ValidationError('average_response_time cannot be greater than max_response_time.')

        return attrs

    def create(self, validated_data):
        # ensure campaign ownership handled elsewhere (serializer validation)
        return self.Meta.model.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()
        return instance
