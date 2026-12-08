# Déploiement d'EASY CV — Render Free + Neon Free (0 €)

Architecture en ligne :

- **Application Django** : Render, plan Free « Web Service », runtime Python natif
  (pas de Docker : la génération PDF utilise ReportLab, 100 % Python, aucune bibliothèque système).
- **Base PostgreSQL** : Neon Free (1 Go, sans expiration, sans carte bancaire).
  Ne **jamais** utiliser la base Postgres gratuite de Render : elle expire au bout de 30 jours.
- **Statiques** : WhiteNoise (servis par gunicorn).
- **IA** : API Groq (clé personnelle, offre gratuite).

URL finale attendue : `https://easy-cv.onrender.com` (le nom exact dépend de la disponibilité).
Sonde de santé : `https://easy-cv.onrender.com/healthz/` → `ok`.

---

## 1. Créer la base sur Neon

1. Se connecter sur https://neon.com (compte GitHub possible), **New Project**.
2. Nom : `easy-cv` ; Postgres 16 ou plus ; région **AWS Europe Central 1 (Frankfurt)**
   (même région que le service Render, donc latence minimale).
3. Dans **Connect** (tableau de bord du projet) : décocher **Connection pooling**
   pour obtenir l'URL **directe** (hôte sans `-pooler`).
4. Copier la chaîne de connexion. Format :
   `postgresql://UTILISATEUR:MOT_DE_PASSE@ep-xxxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`
   Elle contient un mot de passe : ne la colle **dans aucun fichier du dépôt**.

## 2. Pousser le code sur GitHub

1. Vérifier que `.env` et `db.sqlite3` ne sont pas suivis (`git status`) — ils sont dans `.gitignore`.
2. Committer `build.sh`, `render.yaml`, `.env.example`, `.gitattributes`, `DEPLOIEMENT.md`
   et les modifications de `config/` et `requirements.txt`, puis pousser la branche `main`.

## 3. Créer le service sur Render

1. Se connecter sur https://render.com avec GitHub.
2. **New → Blueprint**, choisir le dépôt. Render lit `render.yaml` et propose le service `easy-cv`
   (plan Free, région Frankfurt).
3. Render demande les variables marquées `sync: false` :

   | Variable        | Valeur à saisir                                                     |
   |-----------------|---------------------------------------------------------------------|
   | `DATABASE_URL`  | la chaîne Neon de l'étape 1 (avec `?sslmode=require`)               |
   | `GROQ_API_KEY`  | ta clé Groq (https://console.groq.com/keys)                        |
   | `DEMO_PASSWORD` | un mot de passe pour le compte de démo `demo` (à mettre sur le CV) |

   Variables déjà fixées par `render.yaml` (rien à saisir) : `PYTHON_VERSION`, `DEBUG=False`,
   `SECRET_KEY` (générée par Render), `COOKIE_SECURE=True`, `SSL_REDIRECT=True`,
   `SERVE_MEDIA=True`, `GROQ_MODEL`, `GROQ_VISION_MODEL`.
   `ALLOWED_HOSTS` et `CSRF_TRUSTED_ORIGINS` sont complétés automatiquement avec
   l'hôte Render (`RENDER_EXTERNAL_HOSTNAME`).

   Facultatif (accès à `/admin/` pour ajouter des thèmes) : `DJANGO_SUPERUSER_USERNAME`,
   `DJANGO_SUPERUSER_PASSWORD`, `DJANGO_SUPERUSER_EMAIL`.
4. **Apply**. Le build (`build.sh`) installe les dépendances, collecte les statiques,
   applique les migrations sur Neon, crée la table de cache et le compte de démo.

Sans Blueprint (création manuelle d'un « Web Service ») : runtime Python, plan Free,
Build Command `bash build.sh`, Start Command identique à `startCommand` dans `render.yaml`,
Health Check Path `/healthz/`, et les mêmes variables (générer `SECRET_KEY` avec
`python -c "import secrets; print(secrets.token_urlsafe(50))"`).

## 4. Vérifier

1. `https://<service>.onrender.com/healthz/` affiche `ok`.
2. La page d'accueil s'affiche, CSS compris.
3. Connexion avec `demo` / `DEMO_PASSWORD` → tableau de bord → **Aperçu du CV** (PDF).
4. Un bouton IA (ex. « Générer ma bio ») répond.

---

## Points de vigilance

- **Réveil** : le service s'endort après 15 min sans visite ; la première visite prend
  environ 1 minute. À indiquer sur le CV : « la démo peut mettre 1 minute à démarrer ».
- **Fichiers uploadés éphémères** : photos de profil, images de thèmes et PDF stockés dans
  `media/` sont **effacés** à chaque redéploiement, redémarrage ou mise en veille.
  Le reste (comptes, CV, expériences…) est dans Neon et persiste. Le PDF est régénéré
  à la demande, et une photo manquante est simplement ignorée par le moteur PDF.
  Solution gratuite possible plus tard : stockage objet externe (ex. Cloudinary Free,
  ou un bucket compatible S3) via `django-storages` — non mis en place ici.
- **Coût IA** : l'offre gratuite de Groq ne facture rien (au-delà des limites, l'API renvoie
  une erreur 429). Rester sur le plan gratuit, sans carte bancaire, pour garder un coût nul.
  Le projet limite déjà chaque utilisateur à 10 appels IA/minute et 100/jour.
- **Neon** : 100 heures de calcul par mois sur le plan Free, mise en veille après 5 min
  d'inactivité (réveil en moins d'une seconde).
- **Render** : 750 heures d'instance gratuites par mois et par espace de travail
  (suffisant pour un service ; attention si plusieurs projets tournent en continu).

## Lancement local (inchangé)

```bash
cp .env.example .env      # puis remplir GROQ_API_KEY ; DATABASE_URL vide => SQLite
python manage.py migrate
python manage.py runserver
```

## Intégration continue (GitHub Actions)

Le fichier `.github/workflows/ci.yml` se lance à chaque push et pull request sur `main` :
tests Django sur PostgreSQL 16 (comme Neon), migrations manquantes, `check --deploy`,
build Render simulé (`build.sh`) et démarrage de gunicorn avec test des pages.

`render.yaml` contient `autoDeployTrigger: checksPass` : Render ne déploie un commit que si
ce workflow est vert. Un push qui casse les tests ne part donc jamais en ligne.
Résultats : onglet **Actions** du dépôt GitHub. Aucun secret GitHub n'est nécessaire.

## Site en ligne et réveil automatique

- Adresse publique : https://easy-cv-wcvo.onrender.com (base Neon `easy-cv-frankfurt`, région Frankfurt).
- `.github/workflows/keep-alive.yml` visite `/healthz/` toutes les 10 minutes, du lundi au vendredi,
  de 7 h à 20 h (UTC). Le site reste éveillé aux heures de recrutement et dort le reste du temps,
  ce qui garde de la marge sur les 750 h gratuites par mois du compte Render.
- GitHub peut retarder un peu ces pings, et met la tâche en pause après 60 jours sans commit :
  onglet **Actions** > **Keep-alive** > **Enable workflow** pour la relancer.
- Lancer un ping à la main : onglet **Actions** > **Keep-alive** > **Run workflow**.
