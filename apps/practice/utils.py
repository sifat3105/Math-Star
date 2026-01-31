from itertools import chain
from operator import attrgetter
from .models import Challenge, QuestionSet
from django.db.models import Sum, Min, Max
from django.utils.timezone import now, timedelta

def get_activity_data(request, language):
        user = request.user

        # Get last 10 QuestionSets (acts as practice)
        question_sets = QuestionSet.objects.filter(
            carry_setting__practice__user=user
        ).order_by('-created_at')[:10]

        # Get last 10 Challenges
        challenges = Challenge.objects.filter(
            practice__user=user
        ).order_by('-created_at')[:10]

        # Combine and sort by created_at descending
        all_activities = sorted(
            chain(question_sets, challenges),
            key=attrgetter('created_at'),
            reverse=True
        )[:4]  # pick last 4

        # Prepare unified output
        data = []
        for activity in all_activities:
            if isinstance(activity, Challenge):
                
                stats = activity.get_challenge_stats(language)
                data.append({
                    'stars': activity.total_correct,
                    'description': stats["description"],
                    'created_at': activity.created_at,

                })
            else:  # QuestionSet
                data.append({
                    'stars': activity.total_correct,
                    'description': f"Practice – Question: {(activity.total_correct or 0) + (activity.total_wrong or 0)} | Correct: {activity.total_correct or 0}" if language == 'en' else f"Übung – Fragen: {(activity.total_correct or 0) + (activity.total_wrong or 0)} | Richtig: {activity.total_correct or 0}",
                    'created_at': activity.created_at
                })

        return data




def get_user_daily_progress(user, daily_goal=60):
    # Find the first activity date from Challenge or QuestionSet
    challenge_first = Challenge.objects.filter(practice__user=user).aggregate(first=Min('created_at'))['first']
    questionset_first = QuestionSet.objects.filter(carry_setting__practice__user=user).aggregate(first=Min('created_at'))['first']

    first_activity = min(filter(None, [challenge_first, questionset_first]))  # earliest date
    if not first_activity:
        return []  # user has no activity

    today = now().replace(hour=0, minute=0, second=0, microsecond=0)
    days_diff = (today.date() - first_activity.date()).days + 1  # total number of days

    timeline = []

    for i in range(days_diff):
        day_start = first_activity.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=i)
        day_end = day_start + timedelta(days=1)

        # Total questions from Challenge
        challenge_total = Challenge.objects.filter(
            practice__user=user,
            created_at__range=(day_start, day_end)
        ).aggregate(total=Sum('total_questions'))['total'] or 0

        # Total questions from QuestionSet
        question_set_total = QuestionSet.objects.filter(
            carry_setting__practice__user=user,
            created_at__range=(day_start, day_end)
        ).aggregate(total=Sum('total_correct') + Sum('total_wrong'))['total'] or 0

        total_questions = challenge_total + question_set_total
        progress_percent = min(100, round((total_questions / daily_goal) * 100))
        reached = progress_percent >= 100

        timeline.append({
            'day_number': i + 1,
            'date': day_start.date(),
            'total_questions': total_questions,
            'progress_percent': progress_percent,
            'goal_reached': reached
        })

    return timeline
