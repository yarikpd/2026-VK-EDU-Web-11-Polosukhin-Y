from celery import shared_task
from django.core.cache import cache

from core.services import publish_centrifugo_message
from questions.services import calculate_popular_tags, calculate_popular_members


@shared_task(ignore_result=True)
def refresh_popular_tags():
    cache.set('sidebar:popular_tags', calculate_popular_tags())

@shared_task(ignore_result=True)
def refresh_popular_members():
    cache.set('sidebar:popular_members', calculate_popular_members())

@shared_task(ignore_result=True)
def publish_new_answer(question_id, answer_id):
    publish_centrifugo_message(f"question:{question_id}", {
        "type": "new_answer",
        "question_id": question_id,
        "answer_id": answer_id
    })
