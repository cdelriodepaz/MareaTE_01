"""
Entrar y registrarse son el mismo paso: escribes tu correo y te llega un código.

Con el LoginForm de allauth, un correo sin cuenta recibía un aviso de "aún no
tienes cuenta" y la sesión se quedaba esperando un código que nunca llegaba;
el enlace de registro del aviso volvía a esa misma pantalla (un bucle).

Aquí, si el correo no tiene cuenta, se crea una sin verificar y se le manda el
código como a cualquiera. Al confirmarlo, allauth marca el correo como
verificado. Además, la web responde igual exista o no la cuenta, así que no
revela quién está registrado (en una web parroquial eso es un dato sensible).
"""

import logging
import smtplib

from allauth.account.adapter import get_adapter
from allauth.account.forms import LoginForm
from allauth.account.models import EmailAddress
from allauth.account.utils import user_email
from django.contrib import messages
from django.shortcuts import redirect

try:
    from anymail.exceptions import AnymailError
except ImportError:  # anymail es opcional en desarrollo
    AnymailError = ()

logger = logging.getLogger(__name__)

ERRORES_DE_ENVIO = (AnymailError, smtplib.SMTPException, ConnectionError, TimeoutError)


def crear_usuario_sin_verificar(request, email):
    adapter = get_adapter(request)
    user = adapter.new_user(request)
    user_email(user, email)
    adapter.populate_username(request, user)
    user.set_unusable_password()
    user.save()
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=False)
    return user


class EntrarOCrearForm(LoginForm):
    def login(self, request, redirect_url=None):
        email = self.user_credentials().get("email")
        if self.user is None and email:
            self.user = crear_usuario_sin_verificar(request, email)
        try:
            return super().login(request, redirect_url)
        except ERRORES_DE_ENVIO:
            # Si el proveedor de correo falla, mejor un mensaje claro que un
            # error 500. El fallo queda en los logs para revisarlo.
            logger.exception("No se pudo enviar el código de acceso a %s", email)
            messages.error(
                request,
                "No hemos podido enviarte el código ahora mismo. "
                "Inténtalo de nuevo en unos minutos.",
            )
            return redirect("account_login")
