import logging

from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from config import throttle
from profiles.models import Profile

from .forms import RegisterForm, StyledAuthenticationForm

logger = logging.getLogger('accounts')

# Anti brute-force sur la connexion
LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 300  # 5 minutes

# Anti-spam sur l'inscription
REGISTER_MAX_PER_HOUR = 5


def register(request):
    if request.user.is_authenticated:
        return redirect('profiles:dashboard')

    if request.method == 'POST':
        rl_key = f"register-bf:{throttle.client_ip(request)}"
        if throttle.over_quota(rl_key, REGISTER_MAX_PER_HOUR, 3600):
            logger.warning("Inscription bloquée (trop de comptes) ip=%s", throttle.client_ip(request))
            form = RegisterForm(request.POST)
            form.add_error(None, "Trop de comptes créés depuis ce réseau. Réessaie plus tard.")
            return render(request, 'accounts/register.html', {'form': form})

        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.get_or_create(user=user, defaults={'email_public': user.email})
            login(request, user)
            return redirect('profiles:onboarding')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


class ElyonLoginView(LoginView):
    template_name = 'accounts/login.html'
    form_class = StyledAuthenticationForm
    redirect_authenticated_user = True

    def _lock_key(self):
        # Clé par (IP, identifiant) : protège chaque compte sans qu'une IP
        # partagée (reverse-proxy / NAT Docker) ne verrouille tous les users.
        ip = throttle.client_ip(self.request)
        username = (self.request.POST.get('username') or '').strip().lower()[:150]
        return f"login-bf:{ip}:{username}"

    def post(self, request, *args, **kwargs):
        if throttle.is_locked(self._lock_key(), LOGIN_MAX_ATTEMPTS):
            logger.warning(
                "Connexion bloquée (brute-force) ip=%s user=%s",
                throttle.client_ip(request), (request.POST.get('username') or '')[:150],
            )
            form = self.get_form()
            form.add_error(None, "Trop de tentatives échouées. Réessaie dans quelques minutes.")
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        throttle.reset(self._lock_key())
        return super().form_valid(form)

    def form_invalid(self, form):
        attempts = throttle.register_failure(self._lock_key(), LOGIN_LOCKOUT_SECONDS)
        if attempts >= LOGIN_MAX_ATTEMPTS:
            logger.warning(
                "Compte verrouillé après %s échecs ip=%s", attempts, throttle.client_ip(self.request)
            )
        return super().form_invalid(form)


class ElyonLogoutView(LogoutView):
    next_page = reverse_lazy('home')
