"""Modèles de CV intégrés (disponibles sans passer par l'admin).

Chaque modèle est une fiche de style au même format que celle produite par
l'analyse IA d'un thème (`CVTheme.design_spec`), plus un nom et une couleur
de fond pour la colonne latérale / le bandeau.
"""

PRESETS = {
    'elyon': {
        'name': 'ELYON',
        'description': "Le style maison : rouge ELYON, une colonne, net et lisible.",
        'layout_archetype': 'single-column',
        'typography_mood': 'modern',
        'spacing': 'comfortable',
        'palette': ['#E8231A', '#1A1A1A'],
    },
    'atelier': {
        'name': 'Atelier',
        'description': "Colonne latérale sombre, idéale pour les profils tech.",
        'layout_archetype': 'sidebar',
        'typography_mood': 'modern',
        'spacing': 'comfortable',
        'palette': ['#13A89E', '#1F2A37'],
    },
    'classique': {
        'name': 'Classique',
        'description': "Sobre et typographique, pour la finance, le droit, l'enseignement.",
        'layout_archetype': 'single-column',
        'typography_mood': 'classic',
        'spacing': 'comfortable',
        'palette': ['#1E3A8A', '#334155'],
    },
    'bandeau': {
        'name': 'Bandeau',
        'description': "Grand bandeau de couleur en tête, qui marque dès le premier regard.",
        'layout_archetype': 'header-band',
        'typography_mood': 'bold',
        'spacing': 'comfortable',
        'palette': ['#6D28D9', '#2E1065'],
    },
    'epure': {
        'name': 'Épuré',
        'description': "Beaucoup de blanc, une seule touche de couleur.",
        'layout_archetype': 'single-column',
        'typography_mood': 'modern',
        'spacing': 'spacious',
        'palette': ['#E4572E', '#27272A'],
    },
    'ardoise': {
        'name': 'Ardoise',
        'description': "Colonne gris ardoise et accent ambré, pour les métiers créatifs.",
        'layout_archetype': 'sidebar',
        'typography_mood': 'bold',
        'spacing': 'compact',
        'palette': ['#F59E0B', '#334155'],
    },
    'horizon': {
        'name': 'Horizon',
        'description': "Bandeau bleu océan, compact, pour tenir sur une page.",
        'layout_archetype': 'header-band',
        'typography_mood': 'modern',
        'spacing': 'compact',
        'palette': ['#0369A1', '#0C4A6E'],
    },
}

DEFAULT_PRESET = 'elyon'

# Couleurs proposées dans l'éditeur pour remplacer l'accent du modèle
ACCENT_SWATCHES = [
    '#E8231A', '#13A89E', '#0369A1', '#1E3A8A', '#6D28D9', '#DB2777',
    '#E4572E', '#F59E0B', '#16A34A', '#27272A',
]


def get_preset(key):
    return PRESETS.get(key) or PRESETS[DEFAULT_PRESET]


def preset_choices():
    return [(k, v['name']) for k, v in PRESETS.items()]


def gallery_presets():
    """Modèles prêts à afficher en miniature (clé, nom, couleurs, archétype)."""
    return [
        {
            'key': key,
            'name': p['name'],
            'description': p['description'],
            'arch': p['layout_archetype'],
            'accent': p['palette'][0],
            'dark': p['palette'][1],
            'serif': p['typography_mood'] == 'classic',
        }
        for key, p in PRESETS.items()
    ]


def design_summary(profile):
    """Résumé de la mise en page active, pour l'affichage dans l'interface."""
    theme = getattr(profile, 'cv_theme', None)
    key = profile.cv_preset if profile.cv_preset in PRESETS else DEFAULT_PRESET
    preset = PRESETS[key]
    if theme:
        spec = theme.design_spec or {}
        palette = spec.get('palette') or preset['palette']
        return {
            'key': None,
            'name': theme.name,
            'is_theme': True,
            'archetype': spec.get('layout_archetype', preset['layout_archetype']),
            'accent': palette[0],
            'dark': palette[1] if len(palette) > 1 else preset['palette'][1],
            'custom_accent': False,
        }
    return {
        'key': key,
        'name': preset['name'],
        'is_theme': False,
        'archetype': preset['layout_archetype'],
        'accent': profile.cv_accent or preset['palette'][0],
        'dark': preset['palette'][1],
        'custom_accent': bool(profile.cv_accent),
    }
