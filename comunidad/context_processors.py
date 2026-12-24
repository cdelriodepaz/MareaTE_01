from django.conf import settings


def parroquia_principal(request):
    """Pone en todas las plantillas el slug de la parroquia de la web (para el
    menú) y los datos del responsable (para los textos legales)."""
    legal = settings.LEGAL
    faltan = [k for k in ("responsable", "nif", "direccion", "email") if not legal.get(k)]
    return {
        "PARROQUIA_SLUG": settings.PARROQUIA_SLUG,
        "LEGAL": legal,
        "LEGAL_INCOMPLETO": bool(faltan),
    }
