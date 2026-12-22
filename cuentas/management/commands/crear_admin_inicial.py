"""
Crea el primer superusuario en producción sin consola interactiva.

Se ejecuta en cada arranque (ver railpack.json), pero solo hace algo si:
  - están definidas DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL y
    DJANGO_SUPERUSER_PASSWORD, y
  - todavía no existe ningún superusuario.

Una vez creado, borra esas tres variables en Railway: la contraseña no debe
quedarse guardada allí.
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea el primer superusuario a partir de variables de entorno."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not (username and email and password):
            return

        User = get_user_model()
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write(
                "Ya hay un superusuario: no se crea otro. "
                "Borra las variables DJANGO_SUPERUSER_* de Railway."
            )
            return

        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write(self.style.SUCCESS(f"Superusuario «{username}» creado."))
