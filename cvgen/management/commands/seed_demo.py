"""Crée (ou remet à zéro) un compte de démonstration avec un CV complet.

Usage : python manage.py seed_demo --password <mot-de-passe> [--username demo]
"""
import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from profiles.models import Education, Experience, Skill, SocialLink


class Command(BaseCommand):
    help = "Crée un compte de démonstration avec un CV rempli."

    def add_arguments(self, parser):
        parser.add_argument('--username', default='demo')
        parser.add_argument('--password', required=True)

    def handle(self, *args, **opts):
        User = get_user_model()
        user, _ = User.objects.get_or_create(username=opts['username'])
        user.set_password(opts['password'])
        user.save()
        p = user.profile
        p.skills.all().delete()
        p.experiences.all().delete()
        p.educations.all().delete()
        p.social_links.all().delete()

        p.full_name = 'Awa Ouédraogo'
        p.profession = 'Développeuse full-stack Python & React'
        p.location = 'Ouagadougou, Burkina Faso'
        p.email_public = 'awa.ouedraogo@example.com'
        p.phone = '+226 70 00 00 00'
        p.availability = 'Disponible pour un CDI dès janvier'
        p.bio = ("Développeuse full-stack avec 5 ans d'expérience dans la conception d'applications web "
                 "à fort trafic. J'aime transformer des besoins métier flous en produits simples, "
                 "testés et maintenables, et accompagner les profils juniors.")
        p.cv_preset = 'atelier'
        p.cv_accent = ''
        p.save()

        for name, level in [('Python / Django', 5), ('React & TypeScript', 4), ('PostgreSQL', 4),
                            ('Tests automatisés', 4), ('Docker', 3), ('Anglais professionnel', 3)]:
            Skill.objects.create(profile=p, name=name, level=level)
        Experience.objects.create(
            profile=p, title='Développeuse full-stack senior', company='Faso Digital', location='Ouagadougou',
            start_date=datetime.date(2022, 3, 1), is_current=True,
            description=("- Refonte de la plateforme de paiement mobile : temps de réponse divisé par 3\n"
                         "- Mise en place de la CI/CD et de 600 tests automatisés\n"
                         "- Encadrement de 3 développeurs juniors"))
        Experience.objects.create(
            profile=p, title='Développeuse Python', company='AgriTech Sahel', location='Bobo-Dioulasso',
            start_date=datetime.date(2019, 9, 1), end_date=datetime.date(2022, 2, 28),
            description=("Conception d'une API de suivi des récoltes utilisée par 12 000 producteurs.\n"
                         "- Intégration SMS pour les zones sans Internet\n"
                         "- Tableaux de bord pour les coopératives"))
        Education.objects.create(profile=p, degree='Master Génie logiciel', school='Université Joseph Ki-Zerbo',
                                 start_date=datetime.date(2017, 10, 1), end_date=datetime.date(2019, 7, 1))
        Education.objects.create(profile=p, degree='Licence Informatique', school='Université Nazi Boni',
                                 start_date=datetime.date(2014, 10, 1), end_date=datetime.date(2017, 7, 1),
                                 description='Mention bien')
        SocialLink.objects.create(profile=p, platform='github', url='https://github.com/awa-demo')
        SocialLink.objects.create(profile=p, platform='linkedin', url='https://www.linkedin.com/in/awa-demo/')
        self.stdout.write(self.style.SUCCESS(f"Compte de démonstration « {user.username} » prêt."))
