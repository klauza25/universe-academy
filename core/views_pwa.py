"""Manifeste et service worker de l'application installable.

Le navigateur ne propose « Installer » que si le site expose un manifeste
complet et un service worker. Les deux sont servis par Django, à la racine :
un service worker déposé sous ``/static/`` ne pourrait pas couvrir tout le
site, et son en-tête de portée ne serait pas posé par le serveur de fichiers.

Le service worker ne met rien en cache. Les écrans portent des soldes, des
notes et des listes nominatives qui ne doivent pas survivre à une déconnexion :
il sert uniquement à rendre l'application installable, pas à la faire
fonctionner hors ligne.
"""

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.templatetags.static import static
from django.utils.translation import get_language, gettext as _
from django.views.decorators.http import require_GET

from . import parametres

_SERVICE_WORKER = """\
const UA_PWA_VERSION = '1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));
// Aucune requête n'est interceptée : les données restent celles du serveur.
self.addEventListener('fetch', () => {});
"""


def _nom_court(nom):
    """Le libellé sous l'icône, borné à la largeur admise par le manifeste."""
    nom = (nom or '').strip()
    return nom if len(nom) <= 15 else nom[:14].rstrip() + '…'


@require_GET
def manifeste(request):
    nom = parametres.nom()
    icones = [
        {
            'src': static('img/pwa/icon-192.png'),
            'sizes': '192x192',
            'type': 'image/png',
            'purpose': 'any',
        },
        {
            'src': static('img/pwa/icon-512.png'),
            'sizes': '512x512',
            'type': 'image/png',
            'purpose': 'any',
        },
        {
            'src': static('img/pwa/icon-maskable-512.png'),
            'sizes': '512x512',
            'type': 'image/png',
            'purpose': 'maskable',
        },
    ]
    contenu = {
        'name': nom,
        'short_name': _nom_court(nom),
        'description': _('plateforme de gestion académique'),
        'lang': (get_language() or 'fr').split('-')[0],
        'dir': 'ltr',
        'start_url': '/',
        'scope': '/',
        'display': 'standalone',
        'orientation': 'any',
        'background_color': settings.PWA_BACKGROUND_COLOR,
        'theme_color': settings.PWA_THEME_COLOR,
        'icons': icones,
    }
    reponse = JsonResponse(
        contenu,
        content_type='application/manifest+json',
        json_dumps_params={'ensure_ascii': False},
    )
    # Le nom vient des réglages : le navigateur doit le relire, pas le figer
    # pour trente jours comme un fichier statique.
    reponse['Cache-Control'] = 'no-cache'
    return reponse


@require_GET
def service_worker(request):
    reponse = HttpResponse(
        _SERVICE_WORKER, content_type='application/javascript')
    # Le fichier est déjà à la racine ; l'en-tête rend la portée explicite si
    # un proxy réécrit un jour le chemin.
    reponse['Service-Worker-Allowed'] = '/'
    reponse['Cache-Control'] = 'no-cache'
    return reponse
