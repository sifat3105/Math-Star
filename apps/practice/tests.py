from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from itertools import chain
from operator import attrgetter
from .models import Challenge, QuestionSet

class LastActivitiesView(APIView):
    permission_classes = [IsAuthenticated]

    
