import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.validators import UniqueValidator

from expenses.models import EmailVerification

__all__ = ["logout_view", "me_view", "password_view", "resend_code_view", "signup_view", "verify_email_view"]

RESEND_COOLDOWN_SECONDS = 60
PENDING_APPROVAL = "Email verified. An administrator must approve your account before you can sign in."


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["username", "is_staff"]
        read_only_fields = ["is_staff"]


@api_view(["POST"])
def logout_view(request):
    """Revoke the user's token so it stops working server-side."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)


@api_view(["GET", "PATCH"])
def me_view(request):
    if request.method == "GET":
        return Response(MeSerializer(request.user).data)
    serializer = MeSerializer(request.user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
def password_view(request):
    user = request.user
    if not user.check_password(request.data.get("current_password", "")):
        return Response({"current_password": ["Incorrect password."]}, status=400)
    new = request.data.get("new_password", "")
    try:
        validate_password(new, user)
    except ValidationError as e:
        return Response({"new_password": e.messages}, status=400)
    user.set_password(new)
    user.save()
    return Response(status=204)


class SignupSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(validators=[UniqueValidator(User.objects.all(), lookup="iexact")])
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def validate(self, attrs):
        try:
            validate_password(attrs["password"], User(username=attrs["username"], email=attrs["email"]))
        except ValidationError as e:
            raise serializers.ValidationError({"password": e.messages}) from e
        return attrs

    def create(self, validated_data):
        # inactive until an admin approves it (data is shared by every user)
        return User.objects.create_user(**validated_data, is_active=False)


def send_verification_code(user):
    code = f"{secrets.randbelow(10**8):08d}"
    EmailVerification.objects.update_or_create(
        user=user,
        defaults={"code_hash": make_password(code), "sent_at": timezone.now(), "attempts": 0},
    )
    minutes = int(EmailVerification.CODE_TTL.total_seconds() // 60)
    send_mail(
        "Your Expenses verification code",
        f"Your verification code is {code}. It expires in {minutes} minutes.",
        None,  # DEFAULT_FROM_EMAIL
        [user.email],
    )


@api_view(["POST"])
@authentication_classes([])  # a stale token must not 401 a public page
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def signup_view(request):
    serializer = SignupSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():  # email fails -> no half-created user, they can retry
        send_verification_code(serializer.save())
    return Response({"detail": "Verification code sent."}, status=201)


@api_view(["POST"])
@authentication_classes([])  # a stale token must not 401 a public page
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def verify_email_view(request):
    v = (
        EmailVerification.objects.select_related("user")
        .filter(user__username=request.data.get("username", ""), verified_at__isnull=True)
        .first()
    )
    expired = v and timezone.now() - v.sent_at > EmailVerification.CODE_TTL
    if not v or expired or v.attempts >= EmailVerification.MAX_ATTEMPTS:
        return Response({"code": ["Invalid or expired code. Request a new one."]}, status=400)
    if not check_password(str(request.data.get("code", "")), v.code_hash):
        EmailVerification.objects.filter(pk=v.pk).update(attempts=F("attempts") + 1)
        return Response({"code": ["Invalid code."]}, status=400)
    v.verified_at = timezone.now()
    v.save(update_fields=["verified_at"])
    return Response({"detail": PENDING_APPROVAL})


@api_view(["POST"])
@authentication_classes([])  # a stale token must not 401 a public page
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def resend_code_view(request):
    """Always 204, so it can't be used to discover which usernames exist."""
    v = (
        EmailVerification.objects.select_related("user")
        .filter(user__username=request.data.get("username", ""), verified_at__isnull=True)
        .first()
    )
    if v and (timezone.now() - v.sent_at).total_seconds() > RESEND_COOLDOWN_SECONDS:
        send_verification_code(v.user)
    return Response(status=204)
