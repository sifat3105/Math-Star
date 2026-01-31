from django.urls import path
from .views import SocialLinksSingletonView, LanguagesSingletonView

urlpatterns = [
    path("social-links/", SocialLinksSingletonView.as_view(), name="social-links"),
    path("languages/", LanguagesSingletonView.as_view(), name="languages"),
]