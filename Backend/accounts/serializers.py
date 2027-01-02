from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


from .models import UserProfile
from .models import Address


from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction


User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(required=True)
    phone = serializers.CharField(
        write_only=True,
        max_length=15,
        trim_whitespace=True
    )

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    confirm_password = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'email',
            'phone',
            'first_name',
            'last_name',
            'password',
            'confirm_password'
        ]

        read_only_fields = ['id']

    def validate_email(self, value):

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Email already registered"
            )

        return value

    def validate_phone(self, value):
        if not value.isascii() or not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain only digits."
            )

        if not 10 <= len(value) <= 15:
            raise serializers.ValidationError(
                "Phone number must contain 10 to 15 digits."
            )

        return value

    def validate(self, attrs):

        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                "Passwords do not match"
            )

        return attrs
    
    @transaction.atomic
    def create(self, validated_data):

        validated_data.pop('confirm_password')
        phone = validated_data.pop('phone')

        user = User.objects.create_user(
            **validated_data,
            is_active=False
        )
        
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.phone = phone
        profile.save(update_fields=['phone'])


        return user
    
class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'date_joined',
            'is_active'
        ]
        
class ValidationSerializer(serializers.Serializer):

    def create(self, validated_data):
        return validated_data

    def update(self, instance, validated_data):
        return instance
    
class VerifyOTPSerializer(ValidationSerializer):

    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

class ResendOTPSerializer(ValidationSerializer):

    email = serializers.EmailField()
    
    
class CustomerLoginSerializer(TokenObtainPairSerializer, ValidationSerializer):

    def validate(self, attrs):

        data = super().validate(attrs)

        if self.user.is_staff or self.user.is_superuser:
            raise serializers.ValidationError(
                "Please use admin login."
            )

        profile = getattr(self.user, 'profile', None)

        if not profile or not profile.email_verified:
            raise serializers.ValidationError(
                "Please verify your email."
            )

        return data

class ForgotPasswordSerializer(ValidationSerializer):
    email = serializers.EmailField()   

class VerifyResetOTPSerializer(ValidationSerializer):

    email = serializers.EmailField()

    otp = serializers.RegexField(
        regex=r'^[0-9]{6}$',
        write_only=True
    )


class ResetPasswordSerializer(ValidationSerializer):

    email = serializers.EmailField()

    reset_token = serializers.CharField(
        write_only=True,
        max_length=128
    )

    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    confirm_password = serializers.CharField(
        write_only=True
    )

    def validate(self, attrs):

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                "Passwords do not match."
            )

        return attrs
    
class UserProfileSerializer(serializers.ModelSerializer):
    
    username = serializers.CharField(
        source ='user.username',
        read_only =True
    )
    
    email=serializers.EmailField(
        source='user.email',
        read_only=True
    )
    first_name = serializers.CharField(
        source ='user.first_name',
        read_only = True
    )
    last_name = serializers.CharField(
        source = 'user.last_name',
        read_only = True
    )
    class Meta:
        
        model = UserProfile
        
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'gender',
            'profile_image',
            'email_verified',
            'created_at',
            'updated_at'
        ]
        read_only_fields = fields
        
class EditProfileSerializer(serializers.ModelSerializer):

    first_name = serializers.CharField(
        source='user.first_name',
        max_length=150,
        required=False
    )

    last_name = serializers.CharField(
        source='user.last_name',
        max_length=150,
        required=False
    )

    class Meta:
        model = UserProfile

        fields = [
            'first_name',
            'last_name',
            'phone',
            'gender'
        ]

    def validate_phone(self, value):
        if not value:
            return value

        if not value.isascii() or not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain only digits."
            )

        if not 10 <= len(value) <= 15:
            raise serializers.ValidationError(
                "Phone number must contain 10 to 15 digits."
            )

        return value

    @transaction.atomic
    def update(self, instance, validated_data):

        user_data = validated_data.pop('user', {})

        user = instance.user

        for field, value in user_data.items():
            setattr(user, field, value)

        user.save()

        return super().update(instance, validated_data)
    
class ProfileImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserProfile
        fields = ['profile_image']

    def validate_profile_image(self, value):

        if value is None:
            raise serializers.ValidationError(
                "Please select an image."
            )

        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Image size must not exceed 5 MB."
            )

        return value


    def validate(self, attrs):

        if not attrs.get('profile_image'):
            raise serializers.ValidationError(
                "Please upload a profile image."
            )

        return attrs

class ChangePasswordSerializer(ValidationSerializer):

    old_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                "Passwords do not match."
            )

        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError(
                "New password must be different from old password."
            )

        return attrs
    
class VerifyPasswordChangeSerializer(ChangePasswordSerializer):

    otp = serializers.RegexField(
        regex=r"^[0-9]{6}\Z",
        write_only=True,
        trim_whitespace=False
    )

class ChangeEmailSerializer(ValidationSerializer):

    new_email = serializers.EmailField()

    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):

        user = self.context['request'].user

        new_email = attrs['new_email'].lower()

        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({
                "current_password": "Incorrect password."
            })

        if user.email.lower() == new_email:
            raise serializers.ValidationError({
                "new_email": "This is your current email."
            })

        if User.objects.filter(
            email__iexact=new_email
        ).exclude(pk=user.pk).exists():
            raise serializers.ValidationError({
                "new_email": "Email already registered."
            })

        attrs['new_email'] = new_email

        return attrs
    
class VerifyEmailChangeSerializer(ValidationSerializer):

    otp = serializers.RegexField(
        regex=r'^[0-9]{6}$',
        write_only=True,
        error_messages={
            'invalid': 'OTP must contain 6 digits.'
        }
    )

class AddressSerializer(serializers.ModelSerializer):

    class Meta:

        model = Address

        fields = [
            'id',
            'full_name',
            'phone',
            'address_line',
            'city',
            'state',
            'country',
            'pincode',
            'is_default'
        ]

        read_only_fields = ['id']

        validators = []

    def validate_phone(self, value):

        if not value.isascii() or not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain only digits."
            )

        if not 10 <= len(value) <= 15:
            raise serializers.ValidationError(
                "Phone number must contain 10 to 15 digits."
            )

        return value

    def validate_pincode(self, value):

        if not value.strip():
            raise serializers.ValidationError(
                "Pincode is required."
            )

        return value
