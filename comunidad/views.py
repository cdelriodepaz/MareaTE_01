from django.conf import settings
from django.shortcuts import get_object_or_404, redirect, render

from .models import Parish, Publication


def render_pagina_comunidad(request, parish):
    ultimos_avisos = Publication.objects.filter(parish=parish, published=True).order_by(
        "-date"
    )[:3]
    return render(
        request,
        "comunidad/pagina_comunidad.html",
        {"parish": parish, "ultimos_avisos": ultimos_avisos},
    )


def pagina_comunidad(request, slug):
    # La parroquia de la web vive en la portada; /salinas/ redirige allí
    # para que no haya dos direcciones con el mismo contenido.
    if slug == settings.PARROQUIA_SLUG:
        return redirect("inicio", permanent=True)
    parish = get_object_or_404(Parish, slug=slug, active=True)
    return render_pagina_comunidad(request, parish)


def community_publications(request, slug):
    parish = get_object_or_404(Parish, slug=slug, active=True)
    publications = Publication.objects.filter(parish=parish, published=True).order_by(
        "-date"
    )
    return render(
        request,
        "comunidad/community_publications.html",
        {"publications": publications, "parish": parish},
    )


def community_publication_closeup(request, slug, publication_id):
    parish = get_object_or_404(Parish, slug=slug, active=True)
    # Solo avisos de esta parroquia y marcados como visibles: antes un aviso
    # en borrador se podía abrir escribiendo su número en la dirección.
    publication = get_object_or_404(
        Publication, id=publication_id, parish=parish, published=True
    )
    return render(
        request,
        "comunidad/community_publications_closeup.html",
        {"publication": publication, "parish": parish},
    )
