from django.conf import settings


def parroquia_principal(request):
    """Pone el slug de la parroquia de la web en todas las plantillas,
    para que el menú pueda enlazar a sus avisos y a su coro."""
    return {"PARROQUIA_SLUG": settings.PARROQUIA_SLUG}
