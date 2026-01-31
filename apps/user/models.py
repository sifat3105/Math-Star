from django.db import models
from django.contrib.auth.base_user import BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.utils import timezone
from datetime import timedelta
import random

# Create your models here.
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        """
        Creates a regular user after validating email and normalizing it.
        """
        if not email:
            raise ValueError("email must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user
    
    def create_staffuser(self, email, password=None):
        user = self.create_user(email,
                password=password
        )
        user.is_staff = True
        user.save(using=self._db)
        
        return user
    def create_superuser(self, email, password=None):
        user = self.create_user(email,
                password=password
        )
        user.is_staff = True
        user.is_admin = True
        user.is_superuser = True
        user.is_active = True
        user.save(using=self._db)
        
        return user



class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True, default='')
    login_attempts = models.IntegerField(default=0)

    objects = UserManager()
    USERNAME_FIELD = 'email'
    def __str__(self):
        return self.email

    @property
    def username(self):
        # Provide a username-compatible attribute for templates/admin
        return self.email


    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, if admin
        return self.is_admin

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, if admin
        return self.is_admin 

    def __str__(self):
        return self.email
    
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    name = models.CharField(max_length=255, blank=True, null=True)
    profile_pic = models.FileField(upload_to='profile_pics', blank=True, null=True)
    grade = models.CharField(max_length=255, blank=True, null=True)
    star = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_exp = models.DateTimeField(blank=True, null=True)
    otp_verified = models.BooleanField(default=False)
    is_premium = models.BooleanField(default=False)
    

    def generate_otp(self):
        self.otp = str(random.randint(100000, 999999))
        self.otp_exp = timezone.now() + timedelta(minutes=10)
        self.otp_verified = False
        self.save()

    def __str__(self):
        return self.user.email
    
    
class Reward(models.Model):
    icon = models.FileField( upload_to='reword_icons', blank=True, null=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    star_range = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    class Meta:
        ordering = ['star_range']


class Achievement(models.Model):
    ACHIEVEMENT_TYPES = [
        # Basic Progress
        ('FIRST_STAR', 'First Star'),
        ('SPEED_DEMON', 'Speed Demon'),
        ('PERFECT_SCORE', 'Perfect Score'),
        ('MATH_MASTER', 'Math Master'),
        
        # Child-Friendly Achievements
        ('PERFECT_FOR_CHILD', 'Perfect for Child'),
        ('STREAK_MASTER', 'Streak Master'),
        ('QUICK_LEARNER', 'Quick Learner'),
        ('PATTERN_PRO', 'Pattern Pro'),
        ('NO_MISTAKE_CHAMP', 'No Mistake Champion'),
        ('HUNDRED_CLUB', '100 Questions Club'),
        ('DAILY_PRACTICER', 'Daily Practicer'),
        ('WEEKLY_CHAMPION', 'Weekly Champion'),
        ('OPERATION_EXPERT', 'Operation Expert'),
        
        # New Child Math Game Achievements
        ('STAR_COLLECTOR', 'Star Collector'),
        ('GRADE_UPGRADER', 'Grade Upgrader'),
        ('PREMIUM_LEARNER', 'Premium Learner'),
        ('DAILY_LOGIN', 'Daily Login'),
        ('WEEKLY_STREAK', 'Weekly Streak'),
        ('MONTHLY_CHAMPION', 'Monthly Champion'),
    ]
    
    DIFFICULTY_LEVELS = [
        ('BRONZE', 'Bronze'),
        ('SILVER', 'Silver'),
        ('GOLD', 'Gold'),
        ('PLATINUM', 'Platinum'),
    ]
    
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=20, choices=ACHIEVEMENT_TYPES, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=100, blank=True)
    requirement = models.IntegerField(default=1)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS, default='BRONZE')
    is_child_friendly = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} ({self.difficulty})"

class UserAchievement(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="achievements")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)
    progress = models.IntegerField(default=0)
    notified = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('user', 'achievement')
    
    def __str__(self):
        return f"{self.user} - {self.achievement.name}"
    


class DailyProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_progress')
    date = models.DateField(default=timezone.now, db_index=True)
    
    target_score = models.PositiveIntegerField(default=50)
    achieved_score = models.PositiveIntegerField(default=0)
    
    # Completion flag
    is_completed = models.BooleanField(default=False)
    
    # Percentage of target achieved (0–100)
    percentage_completed = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.user.username} - {self.date} ({self.percentage_completed}%)"

    def update_progress(self, new_score):
        """
        Add new score and recalculate completion percentage and status.
        """
        self.achieved_score += new_score
        self._recalculate_percentage()
        self.save()

    def _recalculate_percentage(self):
        """
        Internal helper to calculate progress percentage and update 'is_completed'.
        Caps percentage at 100% if target is exceeded.
        """
        if self.target_score > 0:
            raw_percentage = (self.achieved_score / self.target_score) * 100
            # Cap the percentage at 100%
            self.percentage_completed = min(round(raw_percentage, 2), 100.00)
        else:
            self.percentage_completed = 0
        
        self.is_completed = self.achieved_score >= self.target_score
        
    def get_next_target(self):
        """
        Simple target increase logic: if completed, +10 next day.
        """
        if self.is_completed:
            return self.target_score + 10
        return self.target_score
