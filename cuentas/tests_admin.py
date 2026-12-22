import datetime

from django.contrib.auth.models import Group
from django.test import TestCase

from comunidad.models import Parish, Publication
from coro.models import Project
from cuentas.apps import NOMBRE_GRUPO_GESTORES
from cuentas.models import ParishUser


def parroquia(slug, nombre):
    return Parish.objects.create(
        name=nombre,
        description="x",
        church_dir="x",
        phone="0",
        mass_schedule="x",
        slug=slug,
        color="#000000",
    )


class AdminGestorParroquiaTests(TestCase):
    """Un gestor de Salinas solo ve y toca lo de Salinas."""

    def setUp(self):
        self.salinas = parroquia("salinas", "Salinas")
        self.otra = parroquia("otra", "Otra")
        hoy = datetime.date.today()
        self.aviso_salinas = Publication.objects.create(
            title="Aviso de Salinas", body="x", date=hoy, parish=self.salinas
        )
        self.aviso_otra = Publication.objects.create(
            title="Aviso de la otra", body="x", date=hoy, parish=self.otra
        )
        Project.objects.create(name="Proyecto Salinas", parish=self.salinas)
        Project.objects.create(name="Proyecto Otra", parish=self.otra)

        self.gestor = ParishUser.objects.create_user(
            username="gestor", password="x", is_staff=True, parish=self.salinas
        )
        self.gestor.groups.add(Group.objects.get(name=NOMBRE_GRUPO_GESTORES))
        self.client.force_login(self.gestor)

    def test_grupo_creado_con_permisos(self):
        grupo = Group.objects.get(name=NOMBRE_GRUPO_GESTORES)
        codenames = set(grupo.permissions.values_list("codename", flat=True))
        self.assertIn("add_publication", codenames)
        self.assertIn("change_parish", codenames)
        self.assertNotIn("add_parish", codenames)
        self.assertNotIn("change_parishuser", codenames)

    def test_lista_de_avisos_solo_de_su_parroquia(self):
        resp = self.client.get("/admin/comunidad/publication/")
        self.assertContains(resp, "Aviso de Salinas")
        self.assertNotContains(resp, "Aviso de la otra")

    def test_no_puede_abrir_aviso_de_otra_parroquia(self):
        resp = self.client.get(f"/admin/comunidad/publication/{self.aviso_otra.id}/change/")
        self.assertNotEqual(resp.status_code, 200)

    def test_aviso_nuevo_se_asigna_a_su_parroquia(self):
        resp = self.client.post(
            "/admin/comunidad/publication/add/",
            {"title": "Nuevo", "body": "x", "date": "2026-12-22", "author": ""},
        )
        self.assertEqual(resp.status_code, 302, resp.content[:2000])
        self.assertEqual(Publication.objects.get(title="Nuevo").parish, self.salinas)

    def test_lista_de_proyectos_funciona(self):
        resp = self.client.get("/admin/coro/project/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Proyecto Salinas")
        self.assertNotContains(resp, "Proyecto Otra")

    def test_desplegable_de_proyectos_al_crear_cancion(self):
        resp = self.client.get("/admin/coro/song/add/")
        self.assertContains(resp, "Proyecto Salinas")
        self.assertNotContains(resp, "Proyecto Otra")

    def test_no_puede_crear_parroquias(self):
        resp = self.client.get("/admin/comunidad/parish/add/")
        self.assertEqual(resp.status_code, 403)

    def test_no_puede_gestionar_usuarios(self):
        resp = self.client.get("/admin/cuentas/parishuser/")
        self.assertEqual(resp.status_code, 403)

    def test_gestor_sin_parroquia_no_ve_nada(self):
        self.gestor.parish = None
        self.gestor.save()
        resp = self.client.get("/admin/comunidad/parish/")
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "Salinas</a>")


class AdminSuperusuarioTests(TestCase):
    def test_superusuario_ve_todo_y_contrasena_cifrada(self):
        admin = ParishUser.objects.create_superuser("root", "root@x.es", "x")
        self.client.force_login(admin)
        parroquia("salinas", "Salinas")
        parroquia("otra", "Otra")
        resp = self.client.get("/admin/comunidad/parish/")
        self.assertContains(resp, "Salinas")
        self.assertContains(resp, "Otra")

        resp = self.client.post(
            "/admin/cuentas/parishuser/add/",
            {"username": "nuevo", "password1": "Una-clave-larga-123", "password2": "Una-clave-larga-123"},
        )
        self.assertEqual(resp.status_code, 302)
        nuevo = ParishUser.objects.get(username="nuevo")
        self.assertNotEqual(nuevo.password, "Una-clave-larga-123")
        self.assertTrue(nuevo.check_password("Una-clave-larga-123"))
