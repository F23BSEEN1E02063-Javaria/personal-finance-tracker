from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import RegisterView, UserLoginView, UserProfileView, LogoutView

urlpatterns = [
    # 1. Custom User Signup Endpoint (POST /api/user/register/)
    path('register/', RegisterView.as_view(), name='auth_register'),

    # 2. JWT Login Endpoint (POST /api/user/login/) -> Yeh access aur refresh tokens bhejega
    path('login/', UserLoginView.as_view(), name='auth_login'),

    # 3. JWT Token Refresh Endpoint (POST /api/user/token/refresh/) -> Naye access tokens lene ke liye
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # 4. User Profile Retrieve/Update Endpoint (GET/PUT /api/user/profile/)
    path('profile/', UserProfileView.as_view(), name='user_profile'),

    # 5. Logout Endpoint (POST /api/user/logout/) -> Token invalid + Session destroy karega
    path('logout/', LogoutView.as_view(), name='auth_logout'),
]