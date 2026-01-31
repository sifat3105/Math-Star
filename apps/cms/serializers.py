from rest_framework import serializers
from .models import SocialLinks, Languages

class SocialLinksSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLinks
        fields = [
            "id",
            "header_video_title",
            "facebook_link",
            "twitter_x_link",
            "instagram_link",
            "youtube_link",
            "created_at",
            "updated_at",
        ]


class LanguagesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Languages
        fields = [
            "id",
            "language",
            "content",
            "created_at",
            "updated_at",
        ]