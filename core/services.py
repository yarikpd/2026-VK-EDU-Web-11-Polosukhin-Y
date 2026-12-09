import json
from datetime import timedelta

import jwt
import requests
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


def publish_centrifugo_message(channel: str, data: dict):
    url = f"http://{settings.CENTRIFUGO_HOST}:{settings.CENTRIFUGO_PORT}"

    body = json.dumps({
        "channel": channel,
        "data": data
    })

    r = requests.post(
        f"{url}/api/publish",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": settings.CENTRIFUGO_HTTP_API_KEY
        },
        timeout=5
    )

    r.raise_for_status()

    if "result" not in r.json() or "error" in r.json():
        raise Exception(f"Unexpected response from Centrifugo: {r.text}")
