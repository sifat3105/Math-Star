from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone
from django.db.models import Sum
from .models import Practice, CarrySettings, QuestionSet, Challenge
from .serializers import PracticeSerializer, CarrySettingsSerializer, QuestionSetSerializer, ChallengeSerializer
from django.shortcuts import get_object_or_404
from .utils import get_activity_data
from django.db.models import F, Sum

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone
from django.db.models import Sum
from .models import Practice, Challenge, QuestionSet, ChallengeTopScore, CHALLENGE_TYPES
from apps.user.models import DailyProgress

class UserProgressTodayAPI(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        today = timezone.now().date()
        today_start = timezone.make_aware(timezone.datetime(today.year, today.month, today.day))
        
        # Calculate practice time (using time_taken_seconds from challenges)
        total_practice_time = Challenge.objects.filter(
            practice__user=user,
            created_at__gte=today_start
        ).aggregate(total_time=Sum('time_taken_seconds'))['total_time'] or 0
        practice_time_minutes = round(total_practice_time / 60)

        total_question_set = QuestionSet.objects.filter(
            carry_setting__practice__user=user,
            created_at__gte=today_start
        ).aggregate(
            total_questions=Sum(F('total_correct') + F('total_wrong'))
        )['total_questions'] or 0
        practice_time_minutes += round(total_question_set / 12)

        
        # Calculate stars earned today (1 correct answer = 1 star)
        stars_earned = Challenge.objects.filter(
            practice__user=user,
            created_at__gte=today_start
        ).aggregate(total_stars=Sum('total_correct'))['total_stars'] or 0

        total_question_stars = QuestionSet.objects.filter(
            carry_setting__practice__user=user,
            created_at__gte=today_start
        ).aggregate(total_stars=Sum('total_correct'))['total_stars'] or 0

        stars_earned += total_question_stars
        
        # Best challenge score today
        best_challenge = Challenge.objects.filter(
            practice__user=user,
            created_at__gte=today_start
        ).order_by('-final_score').first()

        question_set_best_challenge = QuestionSet.objects.filter(
            carry_setting__practice__user=user,
            created_at__gte=today_start
        ).order_by('-total_correct').first()

        best_challenge_scores = best_challenge.final_score if best_challenge else 0
        question_set_best_challenge_score = question_set_best_challenge.total_correct if question_set_best_challenge else 0
        
        best_challenge_score = best_challenge_scores if best_challenge_scores > question_set_best_challenge_score else question_set_best_challenge_score
        
        progress, _ = DailyProgress.objects.get_or_create(user=request.user, date=timezone.now().date())
        if progress.percentage_completed > 100:
            daily_goal_progress = 100
        else:   
            daily_goal_progress = progress.percentage_completed
        
        lang = request.query_params.get("lang")
        if not lang:
            lang = request.COOKIES.get("lang_key", "de")
        print("Cookie lang in progress:", lang)
        recent_activities = get_activity_data(request, language=lang)
        
        data = {
            "progress_today": {
                "practice_time_minutes": practice_time_minutes,
                "stars_earned": stars_earned,
                "best_challenge_score": best_challenge_score,
                "daily_goal_progress": daily_goal_progress
            },
            "recent_activities": recent_activities,
            "recent_activities_count": len(recent_activities)
        }
        
        response = {
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'data retrieved successfully' if data else 'no data found',
            'data': data
        }
        return Response(response, status=status.HTTP_200_OK)


class PracticeCreateAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            practice_type = kwargs.get('type')
            if practice_type not in ['addition', 'subtraction', 'multiplication', 'division']:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'practice type is not valid, must in [ADDITION, SUBTRACTION, MULTIPLICATION, DIVISION]',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'practice type is required in the URL, e.g. /practice/addition',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        
        practice, _ = Practice.objects.get_or_create(practice_type=practice_type.upper(), user=request.user)
        serializer = PracticeSerializer(practice)
        response = {
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'practice created successfully' if _ else 'practice retrieved successfully',
            'data': serializer.data
        }
        return Response(response, status=status.HTTP_200_OK)
    
    def get(self, request, *args, **kwargs):
        practice_type=kwargs.get('type')
        if practice_type not in ['addition', 'subtraction', 'multiplication', 'division']:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'practice type is not valid, must in [addition, subtraction, multiplication, division]',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        practice = get_object_or_404(Practice, user=request.user, practice_type=practice_type.upper())
        if practice is None:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_404_NOT_FOUND,
                'message': 'practice not found',
                'data': None
            }
            return Response(error_response, status=status.HTTP_404_NOT_FOUND)
        data = PracticeSerializer(practice).data
        carry_datas = data.pop('carry_settings')
        carry_settings = {
            'no_carry': [],
            'carry': []
        }
        for carry_setting in carry_datas:
            if carry_setting['mode'] == 'NO_CARRY':
                carry_settings['no_carry'].append(carry_setting)
            else:
                carry_settings['carry'].append(carry_setting)
        data['carry_settings'] = carry_settings
        response = {
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'practice retrieved successfully',
            'data': data
        }
        return Response(response, status=status.HTTP_200_OK)
    
class CarrySettingsAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        practice_type=kwargs.get('type')
        if practice_type not in ['addition', 'subtraction', 'multiplication', 'division']:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'practice type is not valid, must in [ADDITION, SUBTRACTION, MULTIPLICATION, DIVISION]',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        practice = get_object_or_404(Practice, user=request.user, practice_type=practice_type.upper())
        if practice is None:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_404_NOT_FOUND,
                'message': 'practice not found',
                'data': None
            }
            return Response(error_response, status=status.HTTP_404_NOT_FOUND)
        carry_type = kwargs.get('carry')
        if carry_type not in ['no-carry', 'carry']:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'carry type is not valid, must in [no_carry, carry]',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        range_value = request.data.get('range_value')
        carry_setting, _ = CarrySettings.objects.get_or_create(practice=practice, mode=carry_type.upper(), range_value=range_value)
        serializer = CarrySettingsSerializer(carry_setting)
        response = {
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'carry setting created successfully' if _ else 'carry setting retrieved successfully',
            'data': serializer.data
        }
        return Response(response, status=status.HTTP_200_OK)
    
class QuestionSetAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        practice_type=kwargs.get('type')
        if practice_type not in ['addition', 'subtraction', 'multiplication', 'division']:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'practice type is not valid, must in [ADDITION, SUBTRACTION, MULTIPLICATION, DIVISION]',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        practice = get_object_or_404(Practice, user=request.user, practice_type=practice_type.upper())
        if practice is None:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_404_NOT_FOUND,
                'message': 'practice not found',
                'data': None
            }
            return Response(error_response, status=status.HTTP_404_NOT_FOUND)
        carry_type = kwargs.get('carry')
        if carry_type not in ['no-carry', 'carry']:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'carry type is not valid, must in [no_carry, carry]',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        carry_setting = get_object_or_404(CarrySettings, practice=practice, mode=carry_type.upper(), range_value = request.data.get('range_value'))
        if carry_setting is None:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_404_NOT_FOUND,
                'message': 'carry setting not found',
                'data': None
            }
            return Response(error_response, status=status.HTTP_404_NOT_FOUND)
        number=request.data.get('question_number')
        total_correct=request.data.get('total_correct')
        total_wrong=request.data.get('total_wrong')
        if number is None or total_correct is None or total_wrong is None:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'question number, total correct and total wrong are required. e.g. "question_number": 1, "total_correct": 2, "total_wrong": 3',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        question= QuestionSet.objects.create(
            carry_setting=carry_setting,
            number=number,
            total_correct=total_correct,
            total_wrong=total_wrong
        )
        request.user.profile.star += int(total_correct)
        progress, _ = DailyProgress.objects.get_or_create(user=request.user, date=timezone.now().date())
        progress.update_progress(int(total_correct))
        progress.save()
        request.user.profile.save()
        serializer = QuestionSetSerializer(question)
        response = {
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'question set created successfully' ,
            'data': serializer.data
        }
        return Response(response, status=status.HTTP_200_OK)
    
class ChallengeAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        practice_type = kwargs.get('type')
        if practice_type not in ['addition', 'subtraction', 'multiplication', 'division']:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'practice type is not valid, must in [addition, subtraction, multiplication, division]',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
        
        practice = get_object_or_404(Practice, user=request.user, practice_type=practice_type.upper())
        
        # try:
        challenge_type = kwargs.get('challenge_type')
        if challenge_type not in ['no_mistake', 'speed_mode', '100_questions', 'whats_missing']:
            error_response = {
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'challenge type is not valid, must in [no_mistake, speed_mode, 100_questions, whats_missing]',
                'data': None
            }
            return Response(error_response, status=status.HTTP_400_BAD_REQUEST)

        # Map URL challenge types to model challenge types
        challenge_type_map = {
            'no_mistake': 'NO_MISTAKE',
            'speed_mode': 'SPEED_MODE',
            '100_questions': '100_QUESTIONS',
            'whats_missing': 'WHATS_MISSING'
        }
        model_challenge_type = challenge_type_map[challenge_type]

        # Get common fields
        questions_answered = request.data.get('questions_answered')
        final_score = request.data.get('final_score')
        total_correct = request.data.get('total_correct', final_score) 
        total_wrong = request.data.get('total_wrong', 0)
        time_taken_seconds = request.data.get('time_taken_seconds', 0)
        
        # Validate required fields based on challenge type
        if challenge_type == 'no_mistake':
            if questions_answered is None:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'questions_answered is required for No Mistake challenge',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
            # For no_mistake, final_score should equal questions_answered until mistake
            if final_score is None:
                final_score = questions_answered
        
        elif challenge_type == 'speed_mode':
            if time_taken_seconds is None or total_correct is None:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'time_taken_seconds and total_correct are required for Speed Mode challenge',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
            questions_answered = request.data.get('questions_answered', total_correct + total_wrong)
            speed_mode_time = request.data.get('speed_mode_time')  # Time limit for speed mode
        
        elif challenge_type == '100_questions':
            current_question = request.data.get('current_question', questions_answered)
            if total_correct is None or total_wrong is None:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'total_correct and total_wrong are required for 100 Questions challenge',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
            questions_answered = request.data.get('questions_answered', current_question)
        
        elif challenge_type == 'whats_missing':
            if time_taken_seconds is None or total_correct is None:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_400_BAD_REQUEST,
                    'message': 'time_taken_seconds and total_correct are required for What\'s Missing challenge',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_400_BAD_REQUEST)
            questions_answered = request.data.get('questions_answered', total_correct + total_wrong)
            whats_missing_pattern = request.data.get('whats_missing_pattern')

        # Create challenge with all fields
        challenge_data = {
            'practice': practice,
            'type': model_challenge_type,
            'questions_answered': questions_answered,
            'final_score': final_score,
            'total_correct': total_correct,
            'total_wrong': total_wrong,
            'time_taken_seconds': time_taken_seconds,
        }

        # Add challenge-specific fields
        if challenge_type == 'speed_mode' and 'speed_mode_time' in request.data:
            challenge_data['speed_mode_time'] = request.data['speed_mode_time']
        
        if challenge_type == '100_questions' and 'current_question' in request.data:
            challenge_data['current_question'] = request.data['current_question']
        
        if challenge_type == 'whats_missing' and 'whats_missing_pattern' in request.data:
            challenge_data['whats_missing_pattern'] = request.data['whats_missing_pattern']

        challenge = Challenge.objects.create(**challenge_data)
        if challenge.practice and challenge.practice.user:
            from apps.user.achievements import check_achievements
            check_achievements(challenge.practice.user, challenge)

        # Update user profile stars (1 correct answer = 1 star)
        stars_earned = total_correct or 0
        request.user.profile.star += stars_earned
        request.user.profile.save()
        progress, _ = DailyProgress.objects.get_or_create(user=request.user, date=timezone.now().date())
        progress.update_progress(int(total_correct))
        progress.save()

        serializer = ChallengeSerializer(challenge)
        response = {
            'status': 'success',
            'status_code': status.HTTP_201_CREATED,
            'message': f'{challenge.get_type_display()} challenge created successfully',
            'data': {
                'challenge': serializer.data,
                'stars_earned': stars_earned,
                'total_stars': request.user.profile.star
            }
        }
        return Response(response, status=status.HTTP_201_CREATED)



class ChallengeTopScoreListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        user = request.user
        practice_type = kwargs.get('type')
        
        
        if not practice_type:
            return Response({
                'status': 'error',
                'status_code': status.HTTP_400_BAD_REQUEST,
                'message': 'practice_type is required',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)

        response_data = []

        for challenge_key, challenge_name in CHALLENGE_TYPES:
            obj, created = ChallengeTopScore.objects.get_or_create(
                user=user,
                practice_type=practice_type.upper(),
                challenge_type=challenge_key
            )

            response_data.append({
                "practice_type": obj.practice_type,
                "challenge_type": obj.challenge_type,
                "challenge_name": challenge_name,  # human-readable
                "score": obj.score,
                "time": obj.time,
                "display_top_score": obj.get_desplay_top_score()
            })

        return Response({
            'status': 'success',
            'status_code': status.HTTP_200_OK,
            'message': 'Challenge top scores retrieved successfully',
            'data': response_data
        }, status=status.HTTP_200_OK)