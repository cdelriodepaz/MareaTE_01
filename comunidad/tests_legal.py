import re

from django.test import TestCase, override_settings
from django.urls import reverse

from cuentas.models import ParishUser

LEGAL_COMPLETO = {
    "responsable": "Asociación de Prueba",
    "nif": "G00000000",
    "direccion": "C/ Ejemplo, 1, Salinas",
    "email": "contacto@gmail.com",
    "registro": "Registro de Asociaciones de Prueba, n.º 1",
    "actualizado": "1 de enero de 2027",
}


class PaginasLegalesTests(TestCase):
    def test_paginas_legales_responden(self):
        for nombre in ("privacidad", "aviso_legal", "cookies"):
            with self.subTest(nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_pie_enlaza_a_las_paginas_legales(self):
        resp = self.client.get(reverse("civitas_virtualis"))
        for nombre in ("privacidad", "aviso_legal", "cookies"):
            self.assertContains(resp, f'href="{reverse(nombre)}"')

    @override_settings(LEGAL=LEGAL_COMPLETO)
    def test_sin_aviso_a_admin_si_estan_los_datos(self):
        admin = ParishUser.objects.create_superuser("root", "root@x.es", "x")
        self.client.force_login(admin)
        resp = self.client.get(reverse("privacidad"))
        self.assertNotContains(resp, "LEGAL_RESPONSABLE")

    def test_login_informa_y_enlaza_privacidad(self):
        resp = self.client.get(reverse("account_login"))
        self.assertContains(resp, f'href="{reverse("privacidad")}"')
        self.assertContains(resp, "menos de 14 años")

    @override_settings(LEGAL=LEGAL_COMPLETO)
    def test_datos_del_responsable_se_muestran(self):
        resp = self.client.get(reverse("aviso_legal"))
        self.assertContains(resp, "Asociación de Prueba")
        self.assertContains(resp, "G00000000")
        self.assertNotContains(resp, "[NIF]")
        self.assertContains(resp, "Registro de Asociaciones de Prueba")

    @override_settings(LEGAL=LEGAL_COMPLETO)
    def test_privacidad_explica_el_correo_de_contacto(self):
        resp = self.client.get(reverse("privacidad"))
        self.assertContains(resp, "Si nos escribes")
        self.assertContains(resp, "cuenta de Gmail")

    @override_settings(LEGAL={**LEGAL_COMPLETO, "responsable": "", "nif": ""})
    def test_aviso_a_admin_si_faltan_datos(self):
        # Fija sus propios datos: no puede depender de las LEGAL_* del .env.
        admin = ParishUser.objects.create_superuser("root", "root@x.es", "x")
        self.client.force_login(admin)
        resp = self.client.get(reverse("privacidad"))
        self.assertContains(resp, "LEGAL_RESPONSABLE")

    def test_sin_recursos_de_terceros(self):
        # La política de cookies dice que no se carga nada de otros servidores.
        resp = self.client.get(reverse("civitas_virtualis"))
        html = resp.content.decode()
        externos = re.findall(r'<(?:link|script)[^>]+(?:href|src)="(https?://[^"]+)"', html)
        self.assertEqual(externos, [])
