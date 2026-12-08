from django import forms

from .models import Education, Experience, Profile, SocialLink, Skill

SKILL_LEVELS = [
    (1, '1 · Notions'),
    (2, '2 · Intermédiaire'),
    (3, '3 · Confirmé'),
    (4, '4 · Avancé'),
    (5, '5 · Expert'),
]

DESCRIPTION_HELP = "Une réalisation par ligne. Commence une ligne par « - » pour en faire une puce."

MAX_PHOTO_BYTES = 5 * 1024 * 1024  # 5 Mo


class StyledFormMixin:
    """Ajoute les classes Bootstrap aux widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            'photo', 'full_name', 'profession', 'location', 'bio',
            'email_public', 'phone', 'availability',
        ]
        labels = {
            'photo': 'Photo',
            'full_name': 'Nom complet',
            'profession': 'Métier visé',
            'location': 'Ville, pays',
            'bio': 'Profil (3 à 4 phrases)',
            'email_public': 'E-mail affiché sur le CV',
            'phone': 'Téléphone',
            'availability': 'Disponibilité',
        }
        help_texts = {
            'bio': "Qui tu es, ce que tu sais faire, ce que tu cherches.",
            'availability': "Ex. : Disponible pour un CDI dès janvier",
        }
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 5}),
            'full_name': forms.TextInput(attrs={'placeholder': 'Awa Ouédraogo'}),
            'profession': forms.TextInput(attrs={'placeholder': 'Développeuse full-stack'}),
            'location': forms.TextInput(attrs={'placeholder': 'Ouagadougou, Burkina Faso'}),
        }

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        size = getattr(photo, 'size', None)
        if size and size > MAX_PHOTO_BYTES:
            raise forms.ValidationError("Image trop lourde : 5 Mo maximum.")
        return photo


class SocialLinkForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = SocialLink
        fields = ['platform', 'url']
        labels = {'platform': 'Plateforme', 'url': 'Adresse du lien'}
        widgets = {'url': forms.URLInput(attrs={'placeholder': 'https://'})}


class SkillForm(StyledFormMixin, forms.ModelForm):
    level = forms.TypedChoiceField(choices=SKILL_LEVELS, coerce=int, initial=3, label='Niveau')

    class Meta:
        model = Skill
        fields = ['name', 'level']
        labels = {'name': 'Compétence'}
        widgets = {'name': forms.TextInput(attrs={'placeholder': 'Ex. : Gestion de projet'})}


class ExperienceForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Experience
        fields = ['title', 'company', 'location', 'start_date', 'end_date', 'is_current', 'description']
        labels = {
            'title': 'Poste', 'company': 'Entreprise', 'location': 'Lieu',
            'start_date': 'Début', 'end_date': 'Fin', 'is_current': "J'occupe toujours ce poste",
            'description': 'Missions et réalisations',
        }
        help_texts = {'description': DESCRIPTION_HELP}
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': "- Refonte du site : +40 % de conversions\n- Encadrement de 2 stagiaires",
            }),
        }


class EducationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Education
        fields = ['degree', 'school', 'start_date', 'end_date', 'description']
        labels = {
            'degree': 'Diplôme', 'school': 'Établissement', 'start_date': 'Début',
            'end_date': 'Fin (vide si en cours)', 'description': 'Détails (mention, spécialité…)',
        }
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={'rows': 2}),
        }
