from django.db import models

class SocialLinks(models.Model):
    header_video_title = models.CharField("Header / Video Title", max_length=255)

    facebook_link = models.URLField("Facebook URL", max_length=500, blank=True, null=True)
    twitter_x_link = models.URLField("Twitter / X URL", max_length=500, blank=True, null=True)
    instagram_link = models.URLField("Instagram URL", max_length=500, blank=True, null=True)
    youtube_link = models.URLField("YouTube URL", max_length=500, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Social Links"
        verbose_name_plural = "Social Links"

    def __str__(self):
        return "Website Social Links (Header & Footer)"

    def save(self, *args, **kwargs):
        # Enforce only one instance
        if not self.pk and SocialLinks.objects.exists():
            raise Exception("Only one SocialLinks instance is allowed. Please edit the existing one.")
        super().save(*args, **kwargs)


class Languages(models.Model):
    LANGUAGE_CHOICES = [
        ('de', 'Deutsch'),
        ('en', 'English'),
    ]
    language = models.CharField("Language", max_length=10, choices=LANGUAGE_CHOICES)
    content = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('language',)