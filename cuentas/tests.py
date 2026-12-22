import re

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from cuentas.models import ParishUser

CODE_RE = re.compile(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b")


def extraer_codigo(email):
    match = CODE_RE.search(email.body)
    assert match, f"No hay código en el email:\n{email.body}"
    return match.group(1)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class LoginPorCodigoTests(TestCase):
    """Registro y login sin contraseña: email -> código -> dentro."""

    def setUp(self):
        # allauth guarda los límites de intentos en la caché; sin limpiarla
        # se arrastran de un test a otro y acaban dando 429.
        cache.clear()

    def registrar(self, client, email):
        resp = client.post(reverse("account_signup"), {"email": email})
        self.assertRedirects(
            resp, reverse("account_email_verification_sent"), fetch_redirect_response=False
        )
        codigo = extraer_codigo(mail.outbox[-1])
        return client.post(reverse("account_email_verification_sent"), {"code": codigo})

    def test_registro_crea_cuenta_y_deja_dentro(self):
        resp = self.registrar(self.client, "nueva@ejemplo.com")
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        self.assertTrue(ParishUser.objects.filter(email="nueva@ejemplo.com").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_login_con_codigo(self):
        self.registrar(self.client_class(), "socio@ejemplo.com")
        mail.outbox.clear()

        resp = self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        self.assertRedirects(
            resp, reverse("account_confirm_login_code"), fetch_redirect_response=False
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Tu código de acceso", mail.outbox[0].subject)

        codigo = extraer_codigo(mail.outbox[0])
        resp = self.client.post(reverse("account_confirm_login_code"), {"code": codigo})
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)
        # La sesión sobrevive al cierre del navegador (ACCOUNT_SESSION_REMEMBER)
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_codigo_incorrecto_muestra_error(self):
        self.registrar(self.client_class(), "socio@ejemplo.com")
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        resp = self.client.post(reverse("account_confirm_login_code"), {"code": "AAAA-AAAA"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "auth-errors")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_pagina_de_codigo_usa_nuestra_plantilla(self):
        self.registrar(self.client_class(), "socio@ejemplo.com")
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        resp = self.client.get(reverse("account_confirm_login_code"))
        self.assertTemplateUsed(resp, "account/_confirm_code_base.html")
        self.assertContains(resp, "socio@ejemplo.com")

    def test_correo_sin_cuenta_recibe_aviso_de_registro(self):
        self.client.post(reverse("account_login"), {"login": "nadie@ejemplo.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Aún no tienes cuenta", mail.outbox[0].subject)
        self.assertIn("/accounts/signup/", mail.outbox[0].body)

    def test_emails_sin_example_com(self):
        self.registrar(self.client_class(), "socio@ejemplo.com")
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        for email in mail.outbox:
            self.assertNotIn("example.com", email.subject + email.body)
            self.assertIn("Civitas Virtualis", email.subject)
