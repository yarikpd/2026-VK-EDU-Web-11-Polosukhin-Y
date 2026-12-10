from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail

from core.services import publish_centrifugo_message
from questions.models import Answer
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

@shared_task(ignore_result=True)
def send_new_answer_email(answer_id):
    answer = Answer.objects.select_related('author', 'question__author').filter(pk=answer_id).first()
    if answer is None or not answer.question.author.email:
        return

    question = answer.question
    site_url = getattr(settings, 'SITE_URL', 'http://localhost').rstrip('/')
    question_url = f'{site_url}{question.get_absolute_url()}'

    send_mail(
        subject='AskVK: новый ответ на ваш вопрос',
        message=(
            f'Здравствуйте, {question.author.username}!\n\n'
            f'Пользователь {answer.author.username} ответил на ваш вопрос «{question.title}».\n\n'
            f'{answer.text}\n\n'
            f'Посмотреть ответы: {question_url}'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[question.author.email],
        using='default',
    )
