from datetime import timedelta
import uuid
from django.contrib.auth import authenticate, get_user_model
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import *
from dj_rest_auth.registration.views import SocialLoginView
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Error


class GoogleLoginView(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter

    def post(self, request, *args, **kwargs):
        try:
            response = super().post(request, *args, **kwargs)
            user = self.user


            refresh = RefreshToken.for_user(user)
            return Response({
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "email": user.email,
                }
            })
        
        except OAuth2Error as e:
            return Response({
                "error": "Access token expired or invalid. Please login again.",
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)



User = get_user_model()

# ===== Helper Function =====
def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

class BaseAPIView(APIView):
    def success_response(self, message="Your request Accepted", data=None, status_code=status.HTTP_200_OK):
        return Response(
            {"success": True, "message": message, "status": status_code, "data": data or {}},
            status=status_code
        )

    def error_response(self, message="Your request rejected", data=None, status_code=status.HTTP_400_BAD_REQUEST):
        return Response(
            {"success": False, "message": message, "status": status_code, "data": data or {}},
            status=status_code
        )

# ===== Signup =====
class SignupView(BaseAPIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get("email")
        
        # Check for inactive user with the same email
        if email:
            try:
                user = User.objects.get(email=email, is_active=False)
                user.delete()  # Remove inactive user
            except User.DoesNotExist:
                pass  # No inactive user found, continue normally
        
        serializer = SignupSerializer(data=request.data)
        
        if not serializer.is_valid():
            return self.error_response(serializer.errors)
        
        user = serializer.save()
        return self.success_response(
            "User created successfully. Please verify OTP.",
            data={"email": user.email}
        )

class SignupOTPVerifyView(BaseAPIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        otp = request.data.get("otp")
        email = request.data.get("email")
        if not otp and not email:
            return self.error_response("OTP is required.")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return self.error_response("Invalid or expired OTP.")

        if user.profile.otp != otp:
            return self.error_response("Invalid or expired OTP.")
        profile = user.profile
        profile.otp_verified = True
        profile.save()
        user.is_active = True
        user.save() 
        return self.success_response(
            "OTP verified successfully.",
            data=None
        )

from .achievements import AchievementManager
class LoginView(BaseAPIView):
    permission_classes = []
    def post(self, request):
            email = request.data.get('email')
            password = request.data.get('password')
            user = authenticate(email=email, password=password)
            if user is None:
                error_response = {
                    'status': 'error',
                    'status_code': status.HTTP_401_UNAUTHORIZED,
                    'message': 'Invalid email or password',
                    'data': None
                }
                return Response(error_response, status=status.HTTP_401_UNAUTHORIZED)

            AchievementManager.check_daily_login(user)
            user.last_login = timezone.now()
            user.login_attempts += 1
            user.save()
            refresh = RefreshToken.for_user(user)
            tokens = {
                "refresh": str(refresh),
                "access": str(refresh.access_token)
            }

            return self.success_response(
                "Login successful",
                data={
                    "user": {
                        "id": user.id,
                        "name": user.profile.name,
                        "email": user.email,
                    },
                    "tokens": tokens
                },
                status_code=status.HTTP_200_OK
            )
                

from rest_framework.decorators import action
class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        profile, _ = Profile.objects.get_or_create(user=user)
        reward = Reward.objects.filter(star_range__lte=user.profile.star).order_by('-star_range')
        if profile.level != len(reward)-1:
            profile.level = len(reward)+1
        serializer = ProfileSerializer(profile).data
        reward_data = {}
        if reward.first():
            reward_data = {
                "name": reward.first().name,
                "description": reward.first().description,
                "icon": reward.first().icon.url,
            }
        serializer['reward'] = reward_data
        response = {
            "status": "success",
            "status_code": status.HTTP_200_OK,
            "message": "Profile retrieved successfully",
            "data": serializer
        }
        return Response(response, status=status.HTTP_200_OK)
    @action(detail=False, methods=['get'])
    def achievements(self, request):
        """Get user's achievements"""
        achievements = UserAchievement.objects.filter(user=request.user)
        serializer = UserAchievementSerializer(achievements, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get user dashboard with achievements"""
        profile = Profile.objects.get(user=request.user)
        
        recent_achievements = UserAchievement.objects.filter(
            user=request.user
        ).order_by('-earned_at')[:5]
        
        dashboard_data = {
            'profile': ProfileSerializer(profile).data,
            'recent_achievements': UserAchievementSerializer(recent_achievements, many=True).data,
            'total_achievements': Achievement.objects.count(),
            'unlocked_achievements': UserAchievement.objects.filter(user=request.user).count(),
        }

    def put(self, request):
        user = request.user
        profile, _ = Profile.objects.get_or_create(user=user)
        email = request.data.get('email')
        if email:
            user.email = email  
            user.save()

        serializer = ProfileSerializer(instance=profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            response = {
                "status": "success",
                "status_code": status.HTTP_200_OK,
                "message": "Profile updated successfully",
                "data": serializer.data
            }
            return Response(response, status=status.HTTP_200_OK)
        error_response = {
            "status": "error",
            "status_code": status.HTTP_400_BAD_REQUEST,
            "message": "Validation error",
            "detail": serializer.errors
        }
        return Response(error_response, status=status.HTTP_400_BAD_REQUEST)



class PasswordResetRequestAPIView(BaseAPIView):
    # permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if serializer.is_valid():
            return self.success_response("OTP sent to email.", data={"email": serializer.validated_data["email"]})
        return self.error_response("Validation error", data=serializer.errors)

class PasswordResetOTPVerifyView(BaseAPIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        otp = request.data.get("otp")
        email = request.data.get("email")

        if not otp or not email:
            return self.error_response("Email and OTP are required.")

        try:
            user = User.objects.get(
                email=email,
                profile__otp=otp,
                profile__otp_exp__gte=timezone.now(),
                profile__otp_verified=False
            )
        except User.DoesNotExist:
            return self.error_response("Invalid or expired OTP.")

        # Mark OTP as verified
        user.otp_verified = True
        user.save()

        # Generate temporary reset token (UUID)
        reset_token = str(uuid.uuid4())
        user.reset_token = reset_token   # add this field in User model
        user.reset_token_exp = timezone.now() + timezone.timedelta(minutes=15)
        user.save()

        return self.success_response(
            "OTP verified successfully. Use the reset token to change password.",
            data={"reset_token": reset_token, "email": user.email}
        )


class PasswordResetChangeAPIView(BaseAPIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")
        if password != confirm_password:
            return self.error_response("Passwords do not match.")
        try:
            user = User.objects.get(email=email)
            user.set_password(password)
            user.save()
            return self.success_response("Password changed successfully.")
        except User.DoesNotExist:
            return self.error_response("Invalid or expired reset token.")



class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"error": "Refresh token is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Logout successful"}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"error": f"Logout failed: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        

        
from rest_framework import generics

class ChangePasswordView(BaseAPIView, generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def put(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return self.error_response("Validation error", data=serializer.errors)

        user = request.user
        old_password = serializer.validated_data["old_password"]
        new_password = serializer.validated_data["new_password"]

        if not user.check_password(old_password):
            return self.error_response("Old password does not match")

        user.set_password(new_password)
        user.save()
        return self.success_response("Password changed successfully")



class RewardAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        rewards = Reward.objects.all()
        serializer = RewardSerializer(
            rewards, 
            many=True,
            context={'request': request}
        )
        response = {
            "status": "success",
            "status_code": status.HTTP_200_OK,
            "message": "Rewards retrieved successfully" ,
            "data": serializer.data
        }
        return Response(response, status=status.HTTP_200_OK)
    

class AchievementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Achievement.objects.all()
    serializer_class = AchievementSerializer
    permission_classes = [IsAuthenticated]
    

class UserAchievementViewSet(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        achievements = UserAchievement.objects.filter(user=user)
        serializer = UserAchievementSerializer(achievements, many=True)
        response = {
            "status": "success",
            "status_code": status.HTTP_200_OK,
            "message": "Achievements retrieved successfully" if serializer.data else "No achievements found",
            "data": serializer.data
        }
        return Response(response, status=status.HTTP_200_OK)

