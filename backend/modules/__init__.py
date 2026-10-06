"""
Modules applicatifs

Chaque sous-dossier est un module (models.py / schemas.py / routes.py). Ses
modèles et ses routes sont importés automatiquement ; un routes.py s'enregistre
avec core.utils.register_module('/prefixe', blueprint).
"""

import importlib
import importlib.util
import pkgutil

for _module in pkgutil.iter_modules(__path__):
    if not _module.ispkg:
        continue
    for _part in ("models", "routes"):
        _name = "%s.%s.%s" % (__name__, _module.name, _part)
        if importlib.util.find_spec(_name) is not None:
            importlib.import_module(_name)
