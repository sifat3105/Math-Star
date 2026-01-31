from django.db import models
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

PRACTICE_TYPES = [
        ("ADDITION", "Addition"),
        ("SUBTRACTION", "Subtraction"),
        ("MULTIPLICATION", "Multiplication"),
        ("DIVISION", "Division"),
    ]

class Practice(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="practices")
    practice_type = models.CharField(max_length=20, choices=PRACTICE_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def str(self):
        return f"{self.get_practice_type_display()} by {self.user.email}"
    
    def get_practice_type_display(self):
        return self.practice_type
    
    class Meta:
        unique_together = ('user', 'practice_type')


class CarrySettings(models.Model):
    MODE_CHOICES = [
        ("NO_CARRY", "No Carrying Over"),
        ("CARRY", "Carrying Over"),
    ]

    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="carry_settings")
    mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    range_value = models.TextField(null=True, blank=True)
    percentage = models.IntegerField(null=True, blank=True)
    star = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def update_stats(self):
        """Recalculate percentage and stars based on QuestionSets."""
        total_correct = self.questions.aggregate(models.Sum("total_correct"))["total_correct__sum"] or 0
        total_wrong = self.questions.aggregate(models.Sum("total_wrong"))["total_wrong__sum"] or 0
        total_attempts = total_correct + total_wrong

        # Calculate percentage
        if total_attempts > 0:
            self.percentage = round((total_correct / total_attempts) * 100)
        else:
            self.percentage = 0

        # 1 correct = 1 star
        self.star = total_correct  

        self.save(update_fields=["percentage", "star", "updated_at"])

    def __str__(self):
        return f"{self.get_mode_display()} - {self.practice.get_practice_type_display()}"
    
    class Meta:
        unique_together = ('practice', 'mode', 'range_value')


class QuestionSet(models.Model):
    carry_setting = models.ForeignKey(CarrySettings, on_delete=models.CASCADE, related_name="questions")
    number = models.IntegerField(null=True, blank=True)
    total_correct = models.IntegerField(null=True, blank=True, default=0)
    total_wrong = models.IntegerField(null=True, blank=True, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update parent CarrySettings after saving
        self.carry_setting.update_stats()

    @property
    def total_questions(self):
        return self.total_correct + self.total_wrong

    def __str__(self):
        return f"Questions ({self.carry_setting.get_mode_display()}) - {self.number or 0} total"


CHALLENGE_TYPES = [
        ('NO_MISTAKE', 'No Mistake'),
        ('SPEED_MODE', 'Speed Mode'),
        ('100_QUESTIONS', '100 Questions'),
        ('WHATS_MISSING', 'What\'s Missing'),
    ]

class Challenge(models.Model):
    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="challenges")
    questions_answered = models.IntegerField(null=True, blank=True)
    type = models.CharField(max_length=20, choices=CHALLENGE_TYPES)
    final_score = models.IntegerField(null=True, blank=True)
    total_questions = models.IntegerField(null=True, blank=True, default=0)
    total_correct = models.IntegerField(null=True, blank=True, default=0)
    total_wrong = models.IntegerField(null=True, blank=True, default=0)
    time_taken_seconds = models.IntegerField(null=True, blank=True, default=0)
    speed_mode_time = models.IntegerField(null=True, blank=True, help_text="Time limit for speed mode in seconds")
    current_question = models.IntegerField(null=True, blank=True, default=0)
    whats_missing_pattern = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    completed = models.BooleanField(default=False)
    perfect_score = models.BooleanField(default=False)
    is_perfect_for_child = models.BooleanField(default=False)

    def __str__(self):
        return f"Challenge ({self.get_type_display()}) - Score: {self.final_score or 0}"

    def save(self, *args, **kwargs):
        if self.final_score is not None and not self.completed:
            self.completed = True
            self.perfect_score = (self.final_score == 100)
            self.is_perfect_for_child = (self.final_score >= 90)

        # Auto-calculate some fields before saving
        if self.total_correct is not None and self.total_wrong is not None:
            self.total_questions = self.total_correct + self.total_wrong
            self.questions_answered = self.total_questions
        
        # Set final_score as total_correct if not explicitly set
        if self.final_score is None and self.total_correct is not None:
            self.final_score = self.total_correct

        self.update_top_score()

        # top_score = ChallengeTopScore.objects.filter(
        #     user=self.practice.user,
        #     practice_type=self.practice.practice_type.upper(),
        #     challenge_type=self.type.upper()
        # ).order_by('-score').first()
        # print(top_score, "top_score here is")
        # if top_score and top_score.score is not None and top_score.score < self.final_score and self.type != '100_QUESTIONS':
        #     top_score.score = self.final_score
        #     top_score.save()

        # elif top_score and top_score.time is not None and top_score.time < self.time_taken_seconds and self.type == '100_QUESTIONS':
        #     top_score.time = self.time_taken_seconds
        #     top_score.save()
        # else:
        #     c,_ =ChallengeTopScore.objects.get_or_create(
        #         user=self.practice.user,
        #         practice_type=self.practice.practice_type,
        #         challenge_type=self.type,
        #     )
        #     c.score = self.final_score
        #     c.time = self.time_taken_seconds
        #     c.save()

        super().save(*args, **kwargs)
        if self.completed and self.practice.user:
            from apps.user.achievements import check_achievements
            check_achievements(self.practice.user, self)

    def get_challenge_stats(self, language ='de'):
        """Return challenge-specific statistics"""
        stats = {
            'type': self.type,
            'type_display': self.get_type_display(),
            'final_score': self.final_score or 0,
            'questions_answered': self.questions_answered or 0,
        }
        
        if self.type == 'NO_MISTAKE':
            stats.update({
                'answered_questions': self.questions_answered or 0,
                'description': f"No Mistake - Ended after {self.questions_answered or 0} questions" if language == 'en' else f"Kein Fehler - Nach {self.questions_answered or 0} Frage beendet"
            })
        
        elif self.type == 'SPEED_MODE':
            stats.update({
                'time_taken': self.time_taken_seconds or 0,
                'total_correct': self.total_correct or 0,
                'total_questions': self.total_questions or 0,
                'description': f"Speed Mode - Question: {self.total_questions or 0} | Correct: {self.total_correct or 0}" if language == 'en' else f"Schnellmodus - Frage: {self.total_questions or 0} | Richtig: {self.total_correct or 0}"
            })
        
        elif self.type == '100_QUESTIONS':
            minutes = self.time_taken_seconds // 60 if self.time_taken_seconds else 0
            remaining_seconds = self.time_taken_seconds % 60 if self.time_taken_seconds else 0
            stats.update({
                'current_question': self.current_question or 0,
                'total_correct': self.total_correct or 0,
                'total_wrong': self.total_wrong or 0,
                'description': f"100 Questions - Time: {minutes}:{remaining_seconds} | Correct: {self.total_correct or 0}" if language == 'en' else f"100 Fragen - Zeit: {minutes}:{remaining_seconds} | Richtig: {self.total_correct or 0}"
            })
        
        elif self.type == 'WHATS_MISSING':
            stats.update({
                'time_taken': self.time_taken_seconds or 0,
                'total_correct': self.total_correct or 0,
                'total_questions': self.total_questions or 0,
                'pattern': self.whats_missing_pattern or 'Unknown',
                'description': f"What's Missing - Question: {self.total_questions or 0} | Correct: {self.total_correct or 0}" if language == 'en' else f"Was fehlt - Frage: {self.total_questions or 0} | Richtig: {self.total_correct or 0}"
            })
        
        return stats
    

    def update_top_score(self):
        """Create or update the top score entry for this user and challenge type."""
        user = self.practice.user  # assuming Practice has a FK to User
        practice_type = self.practice.practice_type
        challenge_type = self.type

        # Pick the metric depending on challenge type
        if challenge_type == '100_QUESTIONS':
            # Lower time is better
            new_score = None
            new_time = self.time_taken_seconds or 0
        else:
            # Higher score is better
            new_score = self.final_score or 0
            new_time = None

        with transaction.atomic():
            top_score, created = ChallengeTopScore.objects.select_for_update().get_or_create(
                user=user,
                practice_type=practice_type,
                challenge_type=challenge_type,
                defaults={'score': new_score, 'time': new_time}
            )

            if challenge_type == '100_QUESTIONS':
                # Update if this attempt was faster
                if top_score.time is None or new_time < top_score.time:
                    top_score.time = new_time
                    top_score.save()
            else:
                # Update if this attempt scored higher
                if top_score.score is None or new_score > top_score.score:
                    top_score.score = new_score
                    top_score.save()
    

class ChallengeTopScore(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="challenge_top_scores")
    practice_type = models.CharField(max_length=20, choices=PRACTICE_TYPES)
    challenge_type = models.CharField(max_length=20, choices=CHALLENGE_TYPES)
    score = models.IntegerField(null=True, blank=True)
    time = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Challenge Top Score - {self.practice_type} - {self.challenge_type}"
    
    class Meta:
        unique_together = ('user', 'practice_type', 'challenge_type')

    def get_desplay_top_score(self):
        if self.challenge_type != '100_QUESTIONS' and self.score:
            return f"{self.score}"
        elif self.time:
            minutes = self.time // 60
            seconds = self.time % 60
            return f"{minutes}:{seconds:02d}"
        else:
            return "0"
