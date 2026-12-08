#!/bin/sh
set -e

if [ -n "$POSTGRES_DB" ]; then
  echo "Attente de PostgreSQL sur ${POSTGRES_HOST:-db}:${POSTGRES_PORT:-5432}..."
  python docker/wait_for_db.py
fi

python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput

# Création optionnelle d'un superutilisateur (DJANGO_SUPERUSER_USERNAME / _PASSWORD / _EMAIL)
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --noinput \
    --username "$DJANGO_SUPERUSER_USERNAME" \
    --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" 2>/dev/null \
    || echo "Superutilisateur déjà existant."
fi

exec "$@"
