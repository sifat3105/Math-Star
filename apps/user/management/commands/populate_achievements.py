# management/commands/populate_achievements.py
from django.core.management.base import BaseCommand
from apps.user.models import Achievement

class Command(BaseCommand):
    help = 'Populate achievements database'
    
    def handle(self, *args, **options):
        achievements_data = [
            # Basic Progress
            {'name': 'First Star!', 'type': 'FIRST_STAR', 'description': 'Earned your first star', 'requirement': 1, 'difficulty': 'BRONZE'},
            {'name': 'Speed Demon', 'type': 'SPEED_DEMON', 'description': 'Completed Speed Mode 3 times', 'requirement': 3, 'difficulty': 'SILVER'},
            {'name': 'Perfect Score', 'type': 'PERFECT_SCORE', 'description': 'Got 100% in a challenge', 'requirement': 1, 'difficulty': 'SILVER'},
            {'name': 'Math Master', 'type': 'MATH_MASTER', 'description': 'Practice all 4 operations', 'requirement': 4, 'difficulty': 'GOLD'},
            
            # Child-Friendly Achievements
            {'name': 'Awesome Job!', 'type': 'PERFECT_FOR_CHILD', 'description': 'Got 90% or higher in a challenge', 'requirement': 1, 'difficulty': 'BRONZE'},
            {'name': 'Quick Thinker', 'type': 'QUICK_LEARNER', 'description': 'Completed a challenge quickly', 'requirement': 1, 'difficulty': 'SILVER'},
            {'name': 'Pattern Finder', 'type': 'PATTERN_PRO', 'description': 'Did great in What\'s Missing challenges', 'requirement': 1, 'difficulty': 'SILVER'},
            {'name': 'No Mistakes!', 'type': 'NO_MISTAKE_CHAMP', 'description': 'Completed a No Mistake challenge perfectly', 'requirement': 1, 'difficulty': 'GOLD'},
            {'name': '100 Questions Pro', 'type': 'HUNDRED_CLUB', 'description': 'Completed a 100 Questions challenge', 'requirement': 1, 'difficulty': 'GOLD'},
            
            # Profile-based Achievements
            {'name': 'Star Collector', 'type': 'STAR_COLLECTOR', 'description': 'Collected 50 stars', 'requirement': 50, 'difficulty': 'SILVER'},
            {'name': 'Grade Up!', 'type': 'GRADE_UPGRADER', 'description': 'Reached a new grade level', 'requirement': 1, 'difficulty': 'GOLD'},
            {'name': 'Premium Member', 'type': 'PREMIUM_LEARNER', 'description': 'Became a premium member', 'requirement': 1, 'difficulty': 'PLATINUM'},
            {'name': 'Daily Learner', 'type': 'DAILY_LOGIN', 'description': 'Logged in today', 'requirement': 1, 'difficulty': 'BRONZE'},
        ]
        
        for data in achievements_data:
            achievement, created = Achievement.objects.get_or_create(
                type=data['type'],
                defaults=data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created achievement: {data["name"]}'))
            else:
                self.stdout.write(self.style.WARNING(f'Achievement already exists: {data["name"]}'))