from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from .tasks import send_otp_email, send_dynamic_email
import datetime
from .models import Profile, Reward, Achievement, UserAchievement
User = get_user_model()


from django.db import transaction

class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    name = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['name', 'email', 'password', 'confirm_password']

    def validate(self, data):

        if data['password'] != data['confirm_password']:
            raise ValidationError({"password": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        name = validated_data.pop('name')

        with transaction.atomic():
            user = User.objects.create_user(
                email=validated_data['email'],
                password=validated_data['password'],
                is_active=False
            )
            profile = Profile.objects.create(user=user, name=name)

            profile.generate_otp()
            profile.save()
            expiry_minutes = int((profile.otp_exp - timezone.now()).total_seconds() / 60)

            context = {
                'name': profile.name,
                'otp': profile.otp,
                'expiry_minutes': expiry_minutes,  
                'current_year': datetime.datetime.now().year
            }
            send_dynamic_email(user.email, context, 'signup_otp')

            return user


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    achievements = serializers.SerializerMethodField()
    unlocked_achievements_count = serializers.SerializerMethodField()
    login_attempts = serializers.IntegerField(source='user.login_attempts', read_only=True)
    last_login = serializers.DateTimeField(source='user.last_login', read_only=True)
    class Meta:
        model = Profile
        fields = ['email', 'name', 'profile_pic', 'grade', 'star', 'level', 'login_attempts', 'last_login', 'is_premium', 'achievements', 'unlocked_achievements_count']
    
    def get_email(self, instance):
        return instance.user.email
    
    def get_achievements(self, obj):
        achievements = UserAchievement.objects.filter(user=obj.user)
        return UserAchievementSerializer(achievements, many=True).data
    
    def get_unlocked_achievements_count(self, obj):
        return UserAchievement.objects.filter(user=obj.user).count()
    
    def update(self, instance, validated_data):
        
        instance.name = validated_data.get('name', instance.name)
        instance.profile_pic = validated_data.get('profile_pic', instance.profile_pic)
        instance.grade = validated_data.get('grade', instance.grade)
        instance.save()
        return instance

# ===== Password Reset =====
class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")

        user.profile.generate_otp()
        context = {
                    'name': user.profile.name,
                    'otp': user.profile.otp,
                    'expiry_time': user.profile.otp_exp - timezone.now(),
                    'current_year': datetime.datetime.now().year
                }
        send_dynamic_email(user.email, context, 'password_reset')
        return value



class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    confirm_password = serializers.CharField(required=True)

    def validate(self, data):
        if data["new_password"] != data["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match"})
        return data
    


class RewardSerializer(serializers.ModelSerializer):
    unlocked = serializers.SerializerMethodField()
    class Meta:
        model = Reward
        fields = ['name', 'description', 'icon', 'star_range', 'created_at', 'updated_at','unlocked']

    def get_unlocked(self, instance):
        user = self.context['request'].user
        return user.profile.star >= instance.star_range
    

class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Achievement
        fields = '__all__'

class UserAchievementSerializer(serializers.ModelSerializer):
    achievement_details = AchievementSerializer(source='achievement', read_only=True)
    
    class Meta:
        model = UserAchievement
        fields = ['id', 'achievement_details', 'earned_at', 'progress', 'notified']
