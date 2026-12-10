# 2026-VK-EDU-Web-11-Polosukhin-Y

**AskVK** — учебный сайт вопросов и ответов на Django и PostgreSQL.

- Регистрация, авторизация, профиль, вопросы, ответы, теги и голосование.
- Кеширование популярных тегов и лучших пользователей через Redis, Celery и Celery Beat.
- Обновление ответов в реальном времени через Centrifugo.
- Email-уведомления о новых ответах через Maildev.
- Полнотекстовый поиск PostgreSQL с GIN-индексом и поисковыми подсказками.

## Настройка окружения

Создайте отсутствующие файлы конфигурации из примера:

```sh
cp .env.example .env.local
cp .env.example .env.docker
```

Замените заглушки паролей и секретных ключей. При работе с одними и теми же сервисами учётные данные PostgreSQL и Redis, а также ключи Centrifugo должны совпадать в обоих файлах.

| Переменная | .env.local (сервисы из Docker) | .env.docker |
| --- | --- | --- |
| POSTGRES_HOST | localhost | askvk_postgres |
| POSTGRES_PORT | 5430 | 5432 |
| REDIS_HOST | localhost | askvk_redis |
| REDIS_PORT | 6380 | 6379 |
| CENTRIFUGO_HOST | localhost | askvk_centrifugo |
| CENTRIFUGO_PORT | 8001 | 8000 |
| CENTRIFUGO_WS_URL | ws://localhost:8001/connection/websocket | /connection/websocket |
| EMAIL_HOST | localhost | askvk_maildev |
| EMAIL_PORT | 1025 | 1025 |

Redis DB: 0 — брокер, 1 — кеш, 2 — расписание RedBeat.

## Запуск через Docker Compose

Требуется Docker Compose 2.32.0 или новее.

```sh
docker compose up --build
```

Сайт: [localhost](http://localhost/). Почта: [Maildev](http://localhost:1080/).

Миграции и сбор статики выполняются автоматически при запуске Django.

| Сервис | Назначение |
| --- | --- |
| askvk_postgres | PostgreSQL |
| askvk_redis | Брокер, кеш и расписание |
| askvk_django | Django / Gunicorn |
| askvk_nginx | HTTP, статика и WebSocket-прокси |
| askvk_celery_worker | Фоновые задачи |
| askvk_celery_beat | Периодические задачи |
| askvk_centrifugo | Real-time обновления |
| askvk_maildev | Тестовый SMTP-сервер |

Для автоматического перезапуска Django при изменениях используйте `docker compose up --build --watch`.

## Локальный запуск

Требуется Python 3.14. Запустите вспомогательные сервисы:

```sh
docker compose up -d --wait askvk_postgres askvk_redis askvk_centrifugo askvk_maildev
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
set -a
. ./.env.local
set +a
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

В двух отдельных терминалах с активированным окружением и загруженным `.env.local` запустите:

```sh
celery -A AskVK worker --loglevel=INFO
celery -A AskVK beat --loglevel=INFO
```

Сайт: [localhost:8000](http://127.0.0.1:8000/). SDK Centrifugo загружается через CDN.

## Тестовые данные

```sh
docker compose exec askvk_django python manage.py fill_db 2
docker compose exec askvk_django python manage.py createsuperuser
```

При локальном запуске используйте те же команды без префикса `docker compose exec askvk_django`.
