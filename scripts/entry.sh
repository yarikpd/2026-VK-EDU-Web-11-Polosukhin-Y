#!/bin/sh
set -e

python manage.py migrate
python manage.py collectstatic --no-input

mkdir -p /logs

exec gunicorn \
    --config gunicorn.conf.py \
    AskVK.wsgi:application
