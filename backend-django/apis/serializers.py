from rest_framework import serializers

from .models import Api, ApiAuthConfig, Endpoint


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


class EndpointSerializer(serializers.ModelSerializer):
    api = serializers.PrimaryKeyRelatedField(queryset=Api.objects.all(), required=False)

    class Meta:
        model = Endpoint
        fields = [
            'id',
            'api',
            'name',
            'path',
            'method',
            'description',
            'expected_status_code',
            'headers',
            'body',
            'requires_auth',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError('Name is required.')
        return value

    def validate_path(self, value):
        if not value or not value.startswith('/'):
            raise serializers.ValidationError('Path must start with "/".')
        return value

    def validate_api(self, value):
        request = self.context.get('request')
        if request and request.user and request.user.role != request.user.Role.ADMIN:
            if value.user != request.user:
                raise serializers.ValidationError('You can only create endpoints for your own APIs.')
        return value

    def validate_expected_status_code(self, value):
        if value <= 0:
            raise serializers.ValidationError('expected_status_code must be greater than 0.')
        return value


class ApiAuthConfigSerializer(serializers.ModelSerializer):
    api = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = ApiAuthConfig
        fields = [
            'id',
            'api',
            'auth_type',
            'bearer_token',
            'api_key_name',
            'api_key_value',
            'api_key_location',
            'username',
            'password',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'api', 'created_at', 'updated_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for field in ('bearer_token', 'api_key_value', 'password'):
            if data.get(field):
                data[field] = '********'
        return data

    def validate(self, attrs):
        auth_type = attrs.get('auth_type', getattr(self.instance, 'auth_type', None))

        bearer_token = attrs.get('bearer_token')
        api_key_name = attrs.get('api_key_name')
        api_key_value = attrs.get('api_key_value')
        username = attrs.get('username')
        password = attrs.get('password')

        if auth_type == ApiAuthConfig.AuthType.BEARER_TOKEN:
            if not bearer_token and not (self.instance and self.instance.bearer_token):
                raise serializers.ValidationError('bearer_token is required for BEARER_TOKEN auth.')
        elif auth_type == ApiAuthConfig.AuthType.API_KEY:
            if not api_key_name and not (self.instance and self.instance.api_key_name):
                raise serializers.ValidationError('api_key_name is required for API_KEY auth.')
            if not api_key_value and not (self.instance and self.instance.api_key_value):
                raise serializers.ValidationError('api_key_value is required for API_KEY auth.')
        elif auth_type == ApiAuthConfig.AuthType.BASIC_AUTH:
            if not username and not (self.instance and self.instance.username):
                raise serializers.ValidationError('username is required for BASIC_AUTH auth.')
            if not password and not (self.instance and self.instance.password):
                raise serializers.ValidationError('password is required for BASIC_AUTH auth.')

        return attrs
