"""
Admin limitado por parroquia.

Un superusuario lo ve todo. Cualquier otro usuario del admin (un "gestor")
solo ve y edita lo de su parroquia (ParishUser.parish):

- get_queryset: la lista y las páginas de edición solo contienen sus objetos,
  así que abrir /admin/.../<id>/ de otra parroquia no encuentra nada.
- formfield_for_foreignkey: los desplegables (parroquia, proyecto, canción)
  solo ofrecen cosas de su parroquia.
- parish_field: en los modelos que apuntan directamente a la parroquia, el
  campo se oculta y se rellena solo al guardar.

Es como un filtro que se aplica a todas las consultas del DAO en Java según
quién haya iniciado sesión: las vistas no tienen que acordarse de filtrar.
"""

from comunidad.models import Parish
from coro.models import Project, Song

# Cómo llegar desde cada modelo relacionado hasta su parroquia.
RUTA_A_PARROQUIA = {
    Parish: "pk",
    Project: "parish",
    Song: "project__parish",
}


def es_gestor(request):
    return not request.user.is_superuser


def parroquia_de(request):
    return getattr(request.user, "parish", None)


class ParroquiaAdminMixin:
    # Ruta desde ESTE modelo hasta su parroquia, p. ej. "song__project__parish".
    parish_path = "parish"
    # Si el modelo tiene una FK directa a Parish, su nombre: se oculta al
    # gestor y se rellena con su parroquia al guardar.
    parish_field = None

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not es_gestor(request):
            return qs
        parroquia = parroquia_de(request)
        if parroquia is None:
            return qs.none()
        return qs.filter(**{self.parish_path: parroquia})

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        ruta = RUTA_A_PARROQUIA.get(db_field.related_model)
        if es_gestor(request) and ruta:
            parroquia = parroquia_de(request)
            modelo = db_field.related_model
            kwargs["queryset"] = (
                modelo.objects.filter(**{ruta: parroquia})
                if parroquia
                else modelo.objects.none()
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_exclude(self, request, obj=None):
        exclude = list(super().get_exclude(request, obj) or [])
        if es_gestor(request) and self.parish_field:
            exclude.append(self.parish_field)
        return exclude

    def save_model(self, request, obj, form, change):
        if es_gestor(request) and self.parish_field:
            setattr(obj, self.parish_field, parroquia_de(request))
        super().save_model(request, obj, form, change)

    def has_add_permission(self, request, *args):
        # Un gestor sin parroquia asignada no puede crear nada.
        if es_gestor(request) and parroquia_de(request) is None:
            return False
        return super().has_add_permission(request, *args)
