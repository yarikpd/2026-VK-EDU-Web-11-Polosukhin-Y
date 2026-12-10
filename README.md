# 2026-VK-EDU-Web-11-Polosukhin-Y

**AskVK** — учебный сайт вопросов и ответов на Django и PostgreSQL.

- Регистрация, авторизация, профиль, вопросы, ответы, теги и голосование.
- Кеширование популярных тегов и лучших пользователей через Redis, Celery и Celery Beat.
- Обновление ответов в реальном времени через Centrifugo.
- Email-уведомления о новых ответах через Maildev.
- Полнотекстовый поиск PostgreSQL с GIN-индексом и поисковыми подсказками.
- Gunicorn с двумя воркерами, Nginx с gzip, браузерным кешем и proxy_cache.

## Настройка окружения

Создайте отсутствующие файлы конфигурации из примера:

```sh
cp .env.example .env.local
cp .env.example .env.docker
```

Замените заглушки паролей и секретных ключей. При работе с одними и теми же сервисами учётные данные PostgreSQL и Redis, а также ключи Centrifugo должны совпадать в обоих файлах.

## Запуск через Docker Compose

Требуется Docker Compose 2.32.0 или новее.

```sh
docker compose up --build
```

Миграции и сбор статики выполняются автоматически при запуске Django.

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

## Веб-серверы

- [WSGI-демо](http://localhost:8081/) выводит GET и POST параметры без Django.
- [Статический документ](http://localhost/sample.html) отдаётся напрямую Nginx.
- Загруженные файлы доступны по `/uploads/`; прежние URL `/media/` также работают через Nginx.
- Конфиги: `gunicorn.conf.py`, `wsgi_demo/gunicorn.conf.py`, `nginx/default.conf`.
- Proxy cache используется только для публичного тестового маршрута `/benchmark/cached`.

```sh
curl 'http://localhost:8081/?q=python' -d 'name=Ivan&tag=web'
curl -i http://localhost/benchmark/cached
curl -i http://localhost/benchmark/cached
python3 -m unittest wsgi_demo.tests
python3 benchmarks/run.py
```

Подробности и результаты тестирования: [benchmarks/README.md](benchmarks/README.md).
