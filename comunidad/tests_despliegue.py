import tempfile

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings


class CollectstaticTests(SimpleTestCase):
    """collectstatic con el almacenamiento de producción (WhiteNoise con
    manifiesto), que es lo que ejecuta Railway al arrancar. Falla si algún
    estático hace referencia a un archivo que no existe, como un .map."""

    def test_collectstatic_de_produccion(self):
        with tempfile.TemporaryDirectory() as destino:
            with override_settings(
                STATIC_ROOT=destino,
                STORAGES={
                    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                    "staticfiles": {
                        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
                    },
                },
            ):
                call_command("collectstatic", interactive=False, verbosity=0)
