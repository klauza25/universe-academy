"""Point d'entrée WSGI pour l'instance de test AlwaysData.

À renseigner dans l'interface AlwaysData :
  - répertoire de travail : /home/universe-academy/app
  - chemin de l'application : /home/universe-academy/app/deploy/alwaysdata_wsgi.py
  - virtualenv : /home/universe-academy/app/.venv

Le chemin du projet est calculé depuis ce fichier : le déploiement fonctionne
donc quel que soit le nom du compte AlwaysData.
"""

import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'univers_academy.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
