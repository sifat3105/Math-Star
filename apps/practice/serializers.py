from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Practice, CarrySettings, QuestionSet, Challenge, ChallengeTopScore





class CarrySettingsSerializer(serializers.ModelSerializer):
    mode_display = serializers.CharField(source='get_mode_display', read_only=True)
    
    class Meta:
        model = CarrySettings
        fields = ['id', 'practice', 'mode', 'mode_display', 'range_value', 'percentage', 'star']


class QuestionSetSerializer(serializers.ModelSerializer):
    mode = serializers.CharField(source='carry_setting.mode', read_only=True)
    mode_display = serializers.CharField(source='carry_setting.get_mode_display', read_only=True)
    
    class Meta:
        model = QuestionSet
        fields = ['id', 'carry_setting', 'mode', 'mode_display', 'number', 'total_correct', 'total_wrong', 'created_at']


class ChallengeSerializer(serializers.ModelSerializer):
    mode = serializers.CharField(source='practice.mode', read_only=True)
    mode_display = serializers.CharField(source='practice.get_mode_display', read_only=True)
    
    class Meta:
        model = Challenge
        fields = ['id', 'practice', 'mode', 'mode_display', 'questions_answered', 'final_score', 'created_at']


class PracticeSerializer(serializers.ModelSerializer):
    practice_type_display = serializers.CharField(source='get_practice_type_display', read_only=True)
    carry_settings = CarrySettingsSerializer(many=True, read_only=True)
    question_sets = QuestionSetSerializer(many=True, read_only=True)
    challenges = ChallengeSerializer(many=True, read_only=True)
    
    class Meta:
        model = Practice
        fields = ['id', 'practice_type', 'practice_type_display', 'carry_settings', 'question_sets', 'challenges']





# Serializers for creating objects
class CarrySettingsCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarrySettings
        fields = ['mode', 'range_value', 'percentage', 'star']


class PracticeCreateSerializer(serializers.ModelSerializer):
    carry_settings = CarrySettingsCreateSerializer(many=True, required=False)
    
    class Meta:
        model = Practice
        fields = ['practice_type', 'carry_settings']
    
    def create(self, validated_data):
        carry_settings_data = validated_data.pop('carry_settings', [])
        practice = Practice.objects.create(**validated_data)
        
        for carry_setting_data in carry_settings_data:
            CarrySettings.objects.create(practice=practice, **carry_setting_data)
        
        return practice


class QuestionSetCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionSet
        fields = ['carry_setting', 'number', 'total_correct', 'total_wrong']


class ChallengeSerializer(serializers.ModelSerializer):
    practice_type_display = serializers.CharField(source='practice.get_practice_type_display', read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    challenge_stats = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Challenge
        fields = [
            'id', 'practice', 'practice_type_display', 'type', 'type_display',
            'questions_answered', 'final_score', 'total_questions', 'total_correct', 
            'total_wrong', 'time_taken_seconds', 'speed_mode_time', 'current_question',
            'whats_missing_pattern', 'challenge_stats', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'total_questions']

    def get_challenge_stats(self, obj):
        return obj.get_challenge_stats()
    



class ChallengeTopScoreSerializer(serializers.ModelSerializer):
    display_top_score = serializers.SerializerMethodField()

    class Meta:
        model = ChallengeTopScore
        fields = ['practice_type', 'challenge_type', 'score', 'time', 'display_top_score']

    def get_display_top_score(self, obj):
        return obj.get_desplay_top_score()