from django.conf import settings
from django.shortcuts import render

from comunidad.models import Parish
from comunidad.views import render_pagina_comunidad


def pagina_principal(request):
    """La portada es la página de la parroquia de la web (PARROQUIA_SLUG).

    Si esa parroquia aún no existe en la base de datos (instalación nueva),
    se muestra la página de Civitas Virtualis con un aviso para el admin.
    """
    parish = Parish.objects.filter(slug=settings.PARROQUIA_SLUG, active=True).first()
    if parish is None:
        return render(request, "civitas_virtualis.html", {"falta_parroquia": True})
    return render_pagina_comunidad(request, parish)


def civitas_virtualis(request):
    return render(request, "civitas_virtualis.html")


def privacidad(request):
    return render(request, "legal/privacidad.html")


def aviso_legal(request):
    return render(request, "legal/aviso_legal.html")


def cookies(request):
    return render(request, "legal/cookies.html")
