
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import  views 
from apps.user.views import GoogleLoginView

urlpatterns = [
    path('admin/', admin.site.urls),    
    # path('', views.api_front_page, name='api_front_page'),
    path('api-discovery/', views.api_discovery_view, name='api_discovery'),
    path('api/', include('apps.user.urls')),
    path('api/', include('apps.subscriptions.urls')),
    path('api/', include('apps.practice.urls')),
    path("api/", include("apps.cms.urls")),
    path('auth/google/', GoogleLoginView.as_view(), name='google_login'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)