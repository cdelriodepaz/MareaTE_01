from django.apps import AppConfig
from django.db.models.signals import post_migrate

NOMBRE_GRUPO_GESTORES = "Gestores de parroquia"

# Qué puede hacer un gestor, por modelo. El admin ya se encarga de que solo
# lo haga sobre su parroquia (mareate/admin_parroquia.py).
PERMISOS_GESTORES = {
    ("comunidad", "parish"): ["view", "change"],
    ("comunidad", "publication"): ["view", "add", "change", "delete"],
    ("coro", "project"): ["view", "add", "change", "delete"],
    ("coro", "song"): ["view", "add", "change", "delete"],
    ("coro", "voicetrack"): ["view", "add", "change", "delete"],
}


def crear_grupo_gestores(sender, **kwargs):
    """Crea o actualiza el grupo tras cada migrate. Se hace aquí y no en una
    migración porque los permisos de Django se crean después de migrar."""
    from django.contrib.auth.models import Group, Permission

    grupo, _ = Group.objects.get_or_create(name=NOMBRE_GRUPO_GESTORES)
    permisos = []
    for (app, modelo), acciones in PERMISOS_GESTORES.items():
        for accion in acciones:
            permisos += Permission.objects.filter(
                content_type__app_label=app, codename=f"{accion}_{modelo}"
            )
    grupo.permissions.set(permisos)


class CuentasConfig(AppConfig):
    name = "cuentas"

    def ready(self):
        # Sin sender: post_migrate se envía una vez por app, y los permisos de
        # comunidad y coro pueden crearse después que los de cuentas. Así la
        # última llamada los encuentra todos (la función es idempotente).
        post_migrate.connect(crear_grupo_gestores, dispatch_uid="grupo_gestores")
