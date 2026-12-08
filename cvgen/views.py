from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from .models import CVTheme
from .presets import ACCENT_SWATCHES, PRESETS, design_summary, gallery_presets
from .services import build_cv_pdf


def _store_pdf(profile):
    """Génère le PDF avec la configuration actuelle et l'enregistre sur le profil."""
    pdf_bytes = build_cv_pdf(profile).getvalue()
    profile.cv_pdf.save(f"cv_{profile.user.username}.pdf", ContentFile(pdf_bytes), save=True)
    return pdf_bytes


def _regenerate_if_exists(profile):
    """Garde le fichier stocké à jour quand le modèle ou la couleur changent."""
    if profile.cv_pdf:
        _store_pdf(profile)


def _redirect_back(request, default='profiles:dashboard'):
    target = request.POST.get('next', '')
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect(default)


def _pdf_response(profile, pdf_bytes, disposition):
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'{disposition}; filename="cv_{profile.user.username}.pdf"'
    return response


@login_required
@require_POST
def generate_cv(request):
    profile = request.user.profile
    _store_pdf(profile)
    messages.success(request, "CV généré. Tu peux le télécharger.")
    return redirect('profiles:dashboard')


@login_required
def download_cv(request):
    profile = request.user.profile
    return _pdf_response(profile, _store_pdf(profile), 'attachment')


@login_required
@xframe_options_sameorigin
def preview_cv(request):
    """Aperçu toujours à jour, affiché dans l'éditeur (iframe) ou dans un onglet."""
    profile = request.user.profile
    return _pdf_response(profile, build_cv_pdf(profile).getvalue(), 'inline')


@login_required
def choose_theme(request):
    profile = request.user.profile
    current = design_summary(profile)
    presets = gallery_presets()
    for p in presets:
        p['is_current'] = not profile.cv_theme_id and current['key'] == p['key']
        if p['is_current']:
            p['accent'] = current['accent']
    return render(request, 'cvgen/choose_theme.html', {
        'presets': presets,
        'photo_url': profile.photo.url if profile.photo else '',
        'themes': CVTheme.objects.filter(is_active=True),
        'current_theme_id': profile.cv_theme_id,
        'current': current,
        'swatches': ACCENT_SWATCHES,
        'profile': profile,
    })


@login_required
@require_POST
def select_preset(request, key):
    if key not in PRESETS:
        raise Http404
    profile = request.user.profile
    profile.cv_preset = key
    profile.cv_theme = None
    profile.save(update_fields=['cv_preset', 'cv_theme'])
    _regenerate_if_exists(profile)
    messages.success(request, f"Modèle « {PRESETS[key]['name']} » appliqué.")
    return _redirect_back(request)


@login_required
@require_POST
def set_accent(request):
    color = request.POST.get('color', '')
    if color and color not in ACCENT_SWATCHES:
        messages.error(request, "Cette couleur n'est pas proposée.")
        return _redirect_back(request)
    profile = request.user.profile
    profile.cv_accent = color
    profile.save(update_fields=['cv_accent'])
    _regenerate_if_exists(profile)
    messages.success(request, "Couleur appliquée." if color else "Couleur d'origine du modèle rétablie.")
    return _redirect_back(request)


@login_required
@require_POST
def select_theme(request, pk):
    theme = get_object_or_404(CVTheme, pk=pk, is_active=True)
    profile = request.user.profile
    profile.cv_theme = theme
    profile.save(update_fields=['cv_theme'])
    _regenerate_if_exists(profile)
    messages.success(request, f"Thème « {theme.name} » appliqué.")
    return redirect('profiles:dashboard')


@login_required
@require_POST
def clear_theme(request):
    profile = request.user.profile
    profile.cv_theme = None
    profile.save(update_fields=['cv_theme'])
    _regenerate_if_exists(profile)
    messages.success(request, "Thème importé retiré : ton modèle intégré est de nouveau utilisé.")
    return redirect('cvgen:choose_theme')
