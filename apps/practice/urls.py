from django.urls import path
from .views import PracticeCreateAPI, UserProgressTodayAPI, CarrySettingsAPI, QuestionSetAPI, ChallengeAPI, ChallengeTopScoreListView

urlpatterns = [
    path('progress-today/', UserProgressTodayAPI.as_view(), name='user-progress-today'),
    path('practice/<str:type>/', PracticeCreateAPI.as_view()),
    path('practice/<str:type>/<str:carry>/', CarrySettingsAPI.as_view()),
    path('practice/<str:type>/<str:carry>/questionset/', QuestionSetAPI.as_view()),
    path('practice/<str:type>/challenge/<str:challenge_type>/', ChallengeAPI.as_view()),
    path('challenge-top-scores/<str:type>/', ChallengeTopScoreListView.as_view(), name='challenge-top-scores'),

]   