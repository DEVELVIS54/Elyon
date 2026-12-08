from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.static import serve

from profiles.views import about, home


def healthz(request):
    """Sonde de santé pour l'hébergeur (Render) : ne touche pas la base."""
    return HttpResponse('ok', content_type='text/plain')


urlpatterns = [
    path('healthz/', healthz, name='healthz'),
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('a-propos/', about, name='about'),

    path('accounts/', include('accounts.urls')),
    path('ai/', include('ai.urls')),
    path('cv/', include('cvgen.urls')),
    path('', include('profiles.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA:
    # Docker local / Render : pas de serveur web frontal, Django sert les uploads
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
