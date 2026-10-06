"""
Modules applicatifs

Chaque sous-dossier est un module (models.py / routes.py / schemas.py) ; son
routes.py est importé automatiquement et s'enregistre avec
core.utils.register_module('/prefixe', blueprint).
"""

import importlib
import pkgutil

for _module in pkgutil.iter_modules(__path__):
    if _module.ispkg:
        importlib.import_module("%s.%s.routes" % (__name__, _module.name))
