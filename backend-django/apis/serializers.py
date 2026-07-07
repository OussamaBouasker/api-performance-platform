from rest_framework import serializers

from .models import Api


class ApiSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Api
        fields = [
            'id',
            'user',
            'name',
            'base_url',
            'description',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError('Name is required.')
        return value

    def validate_base_url(self, value):
        if not value:
            raise serializers.ValidationError('Base URL is required.')
        return value
