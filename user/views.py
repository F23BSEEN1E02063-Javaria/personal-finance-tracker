from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import logout
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import UserRegisterSerializer, UserProfileSerializer

class RegisterView(generics.CreateAPIView):
    """
    POST /api/user/register/
    Naye users ko database mein register karne ka open view (Kisi authentication ki zaroorat nahi hai).
    """
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny] # Anyone can sign up


class UserLoginView(TokenObtainPairView):
    """
    POST /api/user/login/
    JWT login controller jo aap ke username aur password check karke authorization tokens generate karega.
    """
    permission_classes = [AllowAny] # Har koi is login page ko access kar sakta hai


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    GET /api/user/profile/ -> Logged in user details show karega
    PUT/PATCH /api/user/profile/ -> Active user details edit karega
    """
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated] # Sirf login users access kar sakte hain

    def get_object(self):
        # Current login user object ko request se directly fetch karke return karega
        return self.request.user


class LogoutView(APIView):
    """
    POST /api/user/logout/
    JWT Token ko blacklist karega aur browser level session ko destroy (clean) karega.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            # Step 1: Frontend ya postman ke liye JWT refresh token ko blacklist (expire) karein
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist() # Token invalid ho gaya, ab isse naya access token nahi ban sakega

            # Step 2: Browser session ko flush/destroy karein clickable button level par logout karne ke liye
            logout(request) # Session variables cleaned directly

            return Response(
                {"detail": "Successfully logged out. Tokens blacklisted and browser session cleared."},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": "Logout failed. Invalid token reference."},
                status=status.HTTP_400_BAD_REQUEST
            )
