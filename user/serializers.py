from rest_framework import serializers
from django.contrib.auth.models import User

class UserRegisterSerializer(serializers.ModelSerializer):
    """
    Naye users ko system mein register (signup) karne ka main serializer.
    """
    # Write-only password setup kiya taake response me password kabhi show na ho
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    def validate_username(self, value):
        # Database check: Agar username pehle se register ho to error show karein
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Yeh username pehle se register hai. Koi naya select karein.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def create(self, validated_data):
        # Ensure password is hashed using Django's user model helper
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for retrieving and updating the current user's profile.
    """
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')
        read_only_fields = ()