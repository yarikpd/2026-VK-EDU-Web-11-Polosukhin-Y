from datetime import timedelta
from typing import cast

from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import models
from django.utils import timezone

from .models import Tag


def calculate_popular_tags() -> list[Tag]:
    return list(Tag.objects.popular()[:10])


def calculate_popular_members() -> list[User]:
    members = get_user_model().objects.annotate(
        question_count=models.Count(
            'questions',
            filter=models.Q(
                questions__created_at__gte=timezone.now() - timedelta(days=7)
            )
        ),
    ).filter(question_count__gt=0).order_by('-question_count', 'id')
    return list(members[:10])

def get_popular_tags() -> list[Tag]:
    return cast(list[Tag], cache.get_or_set('sidebar:popular_tags', calculate_popular_tags, 5 * 60))

def get_popular_members() -> list[User]:
    return cast(list[User], cache.get_or_set('sidebar:popular_members', calculate_popular_members, 5 * 60))

def invalidate_sidebar_cache():
    cache.delete_many(['sidebar:popular_tags', 'sidebar:popular_members'])
