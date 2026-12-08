#!/usr/bin/env bash
# Script de build Render (runtime Python natif).
# Exécuté à chaque déploiement : dépendances, statiques, migrations, démo.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py createcachetable   # cache en base : quotas IA, anti brute-force

# Compte de démonstration pour les recruteurs (optionnel)
if [ -n "${DEMO_PASSWORD:-}" ]; then
  python manage.py seed_demo --username "${DEMO_USERNAME:-demo}" --password "$DEMO_PASSWORD"
fi

# Superutilisateur (optionnel) : DJANGO_SUPERUSER_USERNAME / _PASSWORD / _EMAIL
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  python manage.py createsuperuser --noinput \
    --username "$DJANGO_SUPERUSER_USERNAME" \
    --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" 2>/dev/null \
    || echo "Superutilisateur déjà existant."
fi
