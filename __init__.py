"""Point d'entrée WSGI quand AlwaysData charge le dossier `app` comme module.

L'interface AlwaysData est configurée avec « Chemin de l'application = app » :
uWSGI importe donc ce fichier comme module `app` et y cherche le callable
`application`. Le chemin du projet est ajouté à ``sys.path`` pour que Django
trouve ``univers_academy.settings``.
"""

import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'univers_academy.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
