"""Limiteurs de débit basés sur le cache.

Le cache par défaut est la table en base (voir CACHES dans settings), donc ces
compteurs sont partagés entre tous les workers gunicorn — contrairement à un
cache mémoire local qui serait propre à chaque process et contournable.

Deux usages :
  * verrou anti brute-force (compte les échecs, bloque après N tentatives) ;
  * quota d'appels (fenêtre glissante, ex. IA par minute / par jour).
"""

from django.core.cache import cache


def client_ip(request):
    """IP du client, en tenant compte d'un éventuel reverse-proxy."""
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or 'inconnue'


# --- Verrou anti brute-force -------------------------------------------------

def is_locked(key, max_attempts):
    return cache.get(key, 0) >= max_attempts


def register_failure(key, lockout_seconds):
    """Incrémente le compteur d'échecs et renvoie le total. Chaque échec
    repousse l'expiration, donc la fenêtre est glissante."""
    attempts = cache.get(key, 0) + 1
    cache.set(key, attempts, lockout_seconds)
    return attempts


def reset(key):
    cache.delete(key)


# --- Quota (fenêtre fixe) ----------------------------------------------------

def over_quota(key, limit, window_seconds):
    """Compte un appel pour `key` et renvoie True si `limit` est dépassé dans
    la fenêtre `window_seconds`. L'expiration est fixée au premier appel."""
    if cache.add(key, 1, window_seconds):
        return False  # premier appel de la fenêtre
    try:
        count = cache.incr(key)
    except ValueError:
        # la clé a expiré entre add et incr : on redémarre une fenêtre
        cache.set(key, 1, window_seconds)
        count = 1
    return count > limit
