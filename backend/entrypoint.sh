#!/bin/sh
set -eu

python manage.py migrate --noinput

python manage.py load_ingredients --file /data/ingredients.json

python manage.py create_demo_data

python manage.py collectstatic --noinput

python manage.py create_admin

exec "$@"
