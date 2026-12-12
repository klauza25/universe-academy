from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.views import serve as serve_static
from django.urls import include, path, re_path

# NOTE: MEDIA_URL is intentionally NOT served by Django, even in DEBUG.
# Scholarship documents and expense receipts live under media/private/ and
# must only be reachable through the authenticated serve_private_file view.
urlpatterns = [
    path(settings.ADMIN_URL_PREFIX, admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('', include('core.urls')),
    # Certains hébergeurs (AlwaysData en uWSGI) ne servent pas /static/ :
    # WhiteNoise suffit en local, mais cette route garantit les fichiers
    # compilés en production sans dépendre de la configuration du serveur.
    re_path(r'^static/(?P<path>.*)$', serve_static,
            {'document_root': settings.STATIC_ROOT}),
]

handler404 = 'core.views_legal.custom_404'
