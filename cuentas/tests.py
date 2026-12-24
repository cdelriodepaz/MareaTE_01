import re
import smtplib

from allauth.account.models import EmailAddress
from django.core import mail
from django.core.cache import cache
from django.core.mail.backends.base import BaseEmailBackend
from django.test import TestCase, override_settings
from django.urls import reverse

from cuentas.models import ParishUser

CODE_RE = re.compile(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b")


def extraer_codigo(email):
    match = CODE_RE.search(email.body)
    assert match, f"No hay código en el email:\n{email.body}"
    return match.group(1)


class BackendQueFalla(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise smtplib.SMTPException("Proveedor caído")


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class LoginPorCodigoTests(TestCase):
    """Entrar sin contraseña: email -> código -> dentro. Sirve también de registro."""

    def setUp(self):
        # allauth guarda los límites de intentos en la caché; sin limpiarla
        # se arrastran de un test a otro y acaban dando 429.
        cache.clear()

    def entrar(self, client, email):
        resp = client.post(reverse("account_login"), {"login": email})
        self.assertRedirects(
            resp, reverse("account_confirm_login_code"), fetch_redirect_response=False
        )
        codigo = extraer_codigo(mail.outbox[-1])
        return client.post(reverse("account_confirm_login_code"), {"code": codigo})

    def test_primera_vez_crea_cuenta_y_deja_dentro(self):
        resp = self.entrar(self.client, "nueva@ejemplo.com")
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)
        user = ParishUser.objects.get(email="nueva@ejemplo.com")
        self.assertFalse(user.has_usable_password())
        # Confirmar el código demuestra que el correo es suyo.
        self.assertTrue(EmailAddress.objects.get(user=user).verified)

    def test_primera_vez_recibe_codigo_y_no_aviso_de_registro(self):
        self.client.post(reverse("account_login"), {"login": "nueva@ejemplo.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Tu código de acceso", mail.outbox[0].subject)
        self.assertNotIn("Aún no tienes cuenta", mail.outbox[0].subject)

    def test_segunda_vez_no_duplica_la_cuenta(self):
        self.entrar(self.client_class(), "socio@ejemplo.com")
        resp = self.entrar(self.client, "socio@ejemplo.com")
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        self.assertEqual(ParishUser.objects.filter(email="socio@ejemplo.com").count(), 1)
        # La sesión sobrevive al cierre del navegador (ACCOUNT_SESSION_REMEMBER)
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_registro_a_medias_se_puede_terminar(self):
        # Un intento anterior que no llegó a confirmar el código deja la cuenta
        # creada sin verificar; volver a entrar tiene que funcionar.
        self.client_class().post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        mail.outbox.clear()
        resp = self.entrar(self.client, "socio@ejemplo.com")
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)

    def test_signup_lleva_al_login(self):
        resp = self.client.get("/accounts/signup/")
        self.assertRedirects(resp, reverse("account_login"), fetch_redirect_response=False)

    def test_codigo_incorrecto_muestra_error(self):
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        resp = self.client.post(reverse("account_confirm_login_code"), {"code": "AAAA-AAAA"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "auth-errors")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_pagina_de_codigo_usa_nuestra_plantilla(self):
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        resp = self.client.get(reverse("account_confirm_login_code"))
        self.assertTemplateUsed(resp, "account/_confirm_code_base.html")
        self.assertContains(resp, "socio@ejemplo.com")

    def test_emails_sin_example_com(self):
        self.client.post(reverse("account_login"), {"login": "socio@ejemplo.com"})
        for email in mail.outbox:
            self.assertNotIn("example.com", email.subject + email.body)
            self.assertIn("Civitas Virtualis", email.subject)

    @override_settings(EMAIL_BACKEND="cuentas.tests.BackendQueFalla")
    def test_si_falla_el_correo_se_avisa_sin_error_500(self):
        resp = self.client.post(
            reverse("account_login"), {"login": "socio@ejemplo.com"}, follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No hemos podido enviarte el código")
