import datetime

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Parish, Publication


def crear_parroquia(slug="salinas", **extra):
    datos = dict(
        name="Parroquia de Salinas",
        description="Comunidad parroquial de Salinas.",
        church_dir="C/ Bernardo Álvarez Galán, 13",
        phone="985000000",
        mass_schedule="Domingos 12:00",
        slug=slug,
        color="#0077B6",
    )
    datos.update(extra)
    return Parish.objects.create(**datos)


@override_settings(PARROQUIA_SLUG="salinas")
class PortadaTests(TestCase):
    def test_portada_es_la_pagina_de_la_parroquia(self):
        crear_parroquia()
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "comunidad/pagina_comunidad.html")
        self.assertContains(resp, "Parroquia de Salinas")

    def test_portada_sin_parroquia_muestra_civitas(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "civitas_virtualis.html")

    def test_slug_de_la_parroquia_redirige_a_portada(self):
        crear_parroquia()
        resp = self.client.get("/salinas/")
        self.assertRedirects(resp, "/", status_code=301)

    def test_portada_muestra_ultimos_avisos_visibles(self):
        parish = crear_parroquia()
        hoy = datetime.date.today()
        Publication.objects.create(
            title="Visible", body="x", date=hoy, parish=parish, published=True
        )
        Publication.objects.create(
            title="Borrador", body="x", date=hoy, parish=parish, published=False
        )
        resp = self.client.get("/")
        self.assertContains(resp, "Visible")
        self.assertNotContains(resp, "Borrador")

    def test_menu_enlaza_avisos_coro_y_civitas(self):
        crear_parroquia()
        resp = self.client.get("/")
        self.assertContains(resp, 'href="/salinas/avisos/"')
        self.assertContains(resp, 'href="/salinas/coro/"')
        self.assertContains(resp, f'href="{reverse("civitas_virtualis")}"')


class CivitasVirtualisTests(TestCase):
    def test_pagina_civitas(self):
        resp = self.client.get(reverse("civitas_virtualis"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Lo que viene")


class AvisosTests(TestCase):
    def test_aviso_en_borrador_no_se_puede_abrir(self):
        parish = crear_parroquia()
        borrador = Publication.objects.create(
            title="Borrador",
            body="x",
            date=datetime.date.today(),
            parish=parish,
            published=False,
        )
        resp = self.client.get(f"/salinas/avisos/{borrador.id}/")
        self.assertEqual(resp.status_code, 404)

    def test_aviso_de_otra_parroquia_no_se_abre_desde_esta(self):
        salinas = crear_parroquia()
        otra = crear_parroquia(slug="otra", name="Otra")
        aviso = Publication.objects.create(
            title="De otra", body="x", date=datetime.date.today(), parish=otra, published=True
        )
        resp = self.client.get(f"/{salinas.slug}/avisos/{aviso.id}/")
        self.assertEqual(resp.status_code, 404)
