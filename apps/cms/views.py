from rest_framework.generics import RetrieveAPIView, ListAPIView, ListCreateAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import SocialLinks, Languages
from .serializers import SocialLinksSerializer, LanguagesSerializer

class SocialLinksSingletonView(RetrieveAPIView):
    serializer_class = SocialLinksSerializer

    def get_object(self):
        return SocialLinks.objects.first()
    
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Languages
from .serializers import LanguagesSerializer

class LanguagesSingletonView(APIView):

    def get(self, request):
        lang = request.query_params.get("lang")
        if not lang:
            lang = request.COOKIES.get("mathstar-language")
        print("Cookie lang:", request.COOKIES.get("lang_key"))
        if not lang:
            lang = "de"

        language_obj = Languages.objects.filter(language=lang).first()
        data = LanguagesSerializer(language_obj).data if language_obj else None

        response = Response({
            "status": "success",
            "status_code": 200,
            "message": "Languages retrieved successfully",
            "data": data
        })

        if request.query_params.get("lang"):
            response.set_cookie(
                key="lang_key",
                value=lang,
                max_age=60 * 60 * 24 * 365,  # 30 days
                httponly=False,
                samesite="Lax"
            )

        return response


