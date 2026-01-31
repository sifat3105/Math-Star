from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import Achievement, UserAchievement, Profile
from apps.practice.models import Challenge, Practice

class AchievementManager:
    
    @staticmethod
    def check_all_achievements(user, challenge=None):
        """Check all achievements for a user"""
        achievements_to_check = [
            'check_first_star',
            'check_speed_demon', 
            'check_perfect_score',
            'check_math_master',
            'check_perfect_for_child',
            'check_quick_learner',
            'check_pattern_pro',
            'check_no_mistake_champ',
            'check_hundred_club',
            'check_daily_practicer',
            'check_weekly_champion',
            'check_operation_expert',
            'check_star_collector',
            'check_grade_upgrader',
            'check_premium_learner',
            'check_daily_login',
        ]
        
        for method_name in achievements_to_check:
            method = getattr(AchievementManager, method_name)
            if challenge and 'challenge' in method.__code__.co_varnames:
                method(user, challenge)
            else:
                method(user)
    
    @staticmethod
    def check_first_star(user):
        """Earned first star - complete any challenge"""
        achievement_type = 'FIRST_STAR'
        
        has_completed_challenge = Challenge.objects.filter(
            practice__user=user, 
            completed=True
        ).exists()
        
        if has_completed_challenge:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_speed_demon(user):
        """Completed Speed Mode multiple times"""
        achievement_type = 'SPEED_DEMON'
        
        speed_mode_count = Challenge.objects.filter(
            practice__user=user,
            type='SPEED_MODE',
            completed=True
        ).count()
        
        AchievementManager.award_incremental_achievement(user, achievement_type, speed_mode_count)
    
    @staticmethod
    def check_perfect_score(user, challenge=None):
        """Got 100% in a challenge"""
        achievement_type = 'PERFECT_SCORE'
        
        if challenge and challenge.perfect_score:
            AchievementManager.award_achievement(user, achievement_type)
        else:
            has_perfect_score = Challenge.objects.filter(
                practice__user=user,
                perfect_score=True
            ).exists()
            
            if has_perfect_score:
                AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_math_master(user):
        """Practiced all 4 operations"""
        achievement_type = 'MATH_MASTER'
        
        practiced_operations = Practice.objects.filter(
            user=user
        ).values_list('practice_type', flat=True).distinct()
        
        required_operations = {'addition', 'subtraction', 'multiplication', 'division'}
        user_operations = set(practiced_operations)
        
        if required_operations.issubset(user_operations):
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_perfect_for_child(user, challenge=None):
        """Got a child-friendly perfect score (90%+)"""
        achievement_type = 'PERFECT_FOR_CHILD'
        
        if challenge and challenge.is_perfect_for_child:
            AchievementManager.award_achievement(user, achievement_type)
        else:
            has_child_perfect = Challenge.objects.filter(
                practice__user=user,
                is_perfect_for_child=True
            ).exists()
            
            if has_child_perfect:
                AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_quick_learner(user):
        """Completed challenges quickly"""
        achievement_type = 'QUICK_LEARNER'
        
        # Check if user has any fast completions (under 2 minutes)
        fast_completions = Challenge.objects.filter(
            practice__user=user,
            completed=True,
            time_taken_seconds__lte=120
        ).exists()
        
        if fast_completions:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_pattern_pro(user):
        """Excelled at What's Missing challenges"""
        achievement_type = 'PATTERN_PRO'
        
        pattern_challenges = Challenge.objects.filter(
            practice__user=user,
            type='WHATS_MISSING',
            completed=True,
            final_score__gte=80
        ).exists()
        
        if pattern_challenges:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_no_mistake_champ(user):
        """Completed No Mistake challenges perfectly"""
        achievement_type = 'NO_MISTAKE_CHAMP'
        
        no_mistake_completions = Challenge.objects.filter(
            practice__user=user,
            type='NO_MISTAKE',
            completed=True,
            perfect_score=True
        ).exists()
        
        if no_mistake_completions:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_hundred_club(user):
        """Completed 100 Questions challenges"""
        achievement_type = 'HUNDRED_CLUB'
        
        hundred_questions_completed = Challenge.objects.filter(
            practice__user=user,
            type='100_QUESTIONS',
            completed=True
        ).exists()
        
        if hundred_questions_completed:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_daily_practicer(user):
        """Practiced for multiple days"""
        achievement_type = 'DAILY_PRACTICER'
        
        practice_days = Practice.objects.filter(
            user=user
        ).dates('created_at', 'day').distinct().count()
        
        if practice_days >= 5:  # Practiced for 5 different days
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_weekly_champion(user):
        """Practiced for multiple weeks"""
        achievement_type = 'WEEKLY_CHAMPION'
        
        practice_weeks = Practice.objects.filter(
            user=user
        ).dates('created_at', 'week').distinct().count()
        
        if practice_weeks >= 2:  # Practiced for 2 different weeks
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_operation_expert(user):
        """Mastered specific operations"""
        achievement_type = 'OPERATION_EXPERT'
        
        # Check if user has high scores in any operation
        for operation in ['addition', 'subtraction', 'multiplication', 'division']:
            operation_mastery = Challenge.objects.filter(
                practice__user=user,
                practice__practice_type=operation.upper(),
                final_score__gte=85
            ).exists()
            
            if operation_mastery:
                AchievementManager.award_achievement(user, achievement_type)
                break
    
    @staticmethod
    def check_star_collector(user):
        """Collected a certain number of stars"""
        achievement_type = 'STAR_COLLECTOR'
        
        profile = Profile.objects.get(user=user)
        total_stars = profile.star
        
        AchievementManager.award_incremental_achievement(user, achievement_type, total_stars)
    
    @staticmethod
    def check_grade_upgrader(user):
        """Upgraded grade level"""
        achievement_type = 'GRADE_UPGRADER'
        
        profile = Profile.objects.get(user=user)
        # Check if grade has been set (meaning they progressed)
        if profile.grade and profile.grade != "1st Grade":  # Adjust based on your grade system
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_premium_learner(user):
        """Became a premium user"""
        achievement_type = 'PREMIUM_LEARNER'
        
        profile = Profile.objects.get(user=user)
        if profile.is_premium:
            AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def check_daily_login(user):
        """Logged in today"""
        achievement_type = 'DAILY_LOGIN'
        
        # This would be called from a login view
        AchievementManager.award_achievement(user, achievement_type)
    
    @staticmethod
    def award_incremental_achievement(user, achievement_type, current_progress):
        """Award achievements that have incremental progress"""
        try:
            achievement = Achievement.objects.get(type=achievement_type)
        except Achievement.DoesNotExist:
            achievement = None
        
        user_achievement, created = UserAchievement.objects.get_or_create(
            user=user,
            achievement=achievement,
            defaults={'progress': current_progress}
        )
        
        if not created:
            user_achievement.progress = current_progress
            user_achievement.save()
        
        # Award if requirement met and not already earned
        if (current_progress >= achievement.requirement and 
            not user_achievement.earned_at):
            user_achievement.earned_at = timezone.now()
            user_achievement.save()
            
            AchievementManager.notify_achievement_unlocked(user, achievement)
    
    @staticmethod
    def award_achievement(user, achievement_type):
        """Award a one-time achievement"""
        try:
            achievement = Achievement.objects.get(type=achievement_type)
        except Achievement.DoesNotExist:
            achievement = None
        
        if not UserAchievement.objects.filter(user=user, achievement=achievement).exists() and achievement is not None: 
            user_achievement = UserAchievement.objects.create(
                user=user, 
                achievement=achievement,
                progress=achievement.requirement if achievement else 0
            )
            
            AchievementManager.notify_achievement_unlocked(user, achievement)
    
    @staticmethod
    def notify_achievement_unlocked(user, achievement):
        """Handle achievement notifications"""
        user_achievement = UserAchievement.objects.get(user=user, achievement=achievement)
        user_achievement.notified = True
        user_achievement.save()
        
        print(f"🎉 {user.profile.name} unlocked: {achievement.name}!")

def check_achievements(user, challenge=None):
    """Main function to check achievements"""
    AchievementManager.check_all_achievements(user, challenge)