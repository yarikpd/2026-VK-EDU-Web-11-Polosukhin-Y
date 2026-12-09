from datetime import timedelta

import jwt
from django.conf import settings
from django.contrib.auth.models import User, AnonymousUser
from django.utils import timezone


def generate_centrifugo_token(user: User | AnonymousUser) -> str:
    now = timezone.now()
    data = {
        "sub": "",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.CENTRIFUGO_TOKEN_TTL)).timestamp())
    }

    if user.is_authenticated:
        data["sub"] = str(user.pk)

    return jwt.encode(data, settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY, algorithm='HS256')