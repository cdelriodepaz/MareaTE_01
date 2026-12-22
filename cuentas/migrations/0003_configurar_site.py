"""
Pone nombre y dominio al Site que usa allauth (por defecto es "example.com").

El nombre sale en los asuntos y el cuerpo de los emails. Después de esta
migración se puede cambiar desde el admin, en "Sitios".
"""

from django.conf import settings
from django.db import migrations


def configurar_site(apps, schema_editor):
    Site = apps.get_model("sites", "Site")
    Site.objects.update_or_create(
        id=settings.SITE_ID,
        defaults={"domain": settings.SITE_DOMAIN, "name": settings.SITE_NAME},
    )


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas", "0002_alter_parishuser_options"),
        ("sites", "0002_alter_domain_unique"),
    ]

    operations = [
        migrations.RunPython(configurar_site, migrations.RunPython.noop),
    ]
