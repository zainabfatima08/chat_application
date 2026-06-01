from rest_framework import serializers
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser, UserProfile, DeviceToken
import re

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name','phone', 'bio', 'avatar', 'is_online', 'last_seen','created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_online', 'last_seen']

class UserDetailSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField()
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    avatar_url = serializers.CharField(source = 'get_avatar_url', read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name','full_name', 'phone', 'bio', 'avatar', 'avatar_url','is_online', 'last_seen', 'is_verified', 'created_at','updated_at', 'profile'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'is_online',
            'last_seen', 'full_name', 'avatar_url'
        ],

    def get_profile(self, obj):
        try:
            profile = obj.profile
            return UserProfileSerializer(profile).data
        except:
            return None

class UserProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.CharField(source='user.id', read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            'user_id', 'gender', 'location', 'website', 'company','job_title', 'theme', 'language', 'timezone','show_online_status', 'show_last_seen', 'allow_friend_requests','allow_group_invites', 'email_on_message', 'email_on_friend_request','push_notifications', 'sound_notifications', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user_id', 'created_at', 'updated_at']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password], style={'input_type':'password'})
    password_confirm = serializers.CharField(write_only=True, required=True, validators=[validate_password], style={'input_type':'password'})

    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'password', 'password_confirm'
        ]

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError(
                {'password': 'Passwords do not match.'}
            )
        if not re.match(r'^[a-zA-Z0-9_]{3,30}$', attrs['username']):
            raise serializers.ValidationError(
                {'username': 'Username must be 3-30 characters, alphanumeric and underscore only.'}
            )

        return attrs

    def create(self, validated_data):
        user = CustomUser.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user)
        return user

class LoginSerializer(serializers.ModelSerializer):
    username_or_email = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username_or_email = attrs.get('username_or_email')
        password = attrs.get('password')

        user = authenticate(username=username_or_email, password=password)
        if not user:
            try:
                user = CustomUser.objects.get(email=username_or_email)
                user = authenticate(username=username_or_email, password=password)
            except CustomUser.DoesNotExist:
                pass
        if not user:
            raise serializers.ValidationError({'username': 'Username and email does not exist.'})

        if not user.is_active:
            raise serializers.ValidationError({'username': 'Username and email are inactive.'})

        attrs['user']= user
        return attrs

class TokenSerializer(serializers.ModelSerializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class ChangePasswordSerializer(serializers.Serializer):

    old_password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {'new_password': 'Passwords do not match.'}
            )
        return attrs

class DeviceTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceToken
        fields = ['id', 'token', 'device_type', 'device_name', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class LogoutSerializer(serializers.Serializer):

    refresh = serializers.CharField()




