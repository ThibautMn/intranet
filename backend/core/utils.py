"""
Utilitaires communs à tous les modules
"""

registered_modules = {}


def register_module(prefix, blueprint):
    """
    Déclare le blueprint d'un module applicatif ; get_app() le monte sous `prefix`.
    """
    registered_modules[prefix] = blueprint
