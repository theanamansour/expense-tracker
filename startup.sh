#!/bin/bash
set -e
mkdir -p /home/data
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn --bind=0.0.0.0:8000 --workers 1 --timeout 120 website.wsgi:application
