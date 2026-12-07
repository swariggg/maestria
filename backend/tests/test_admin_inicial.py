"""Primer administrador de un servidor sin datos de prueba (python -m app.crear_admin)."""
import pytest
from conftest import API, cedula_valida, login
from app.crear_admin import crear_admin


def test_el_administrador_creado_puede_iniciar_sesion(client, db, escenario):
    admin = crear_admin(db, " Nuevo.Admin@UIDE.edu.ec ", "Ana Administradora", cedula_valida(77), "ClaveSegura2026")
    assert admin.email == "nuevo.admin@uide.edu.ec"          # el correo se guarda en minúsculas
    h = login(client, "nuevo.admin@uide.edu.ec", "ClaveSegura2026")
    me = client.get(f"{API}/auth/me", headers=h).json()
    assert me["rol"]["codigo"] == "ADMIN"
    assert client.get(f"{API}/usuarios", headers=h).status_code == 200
    acciones = [r["accion"] for r in client.get(f"{API}/auditoria", headers=h, params={"accion": "CREAR_USUARIO"}).json()["registros"]]
    assert "CREAR_USUARIO" in acciones


@pytest.mark.parametrize("campo, valor, texto", [
    ("email", "sin-arroba", "correo"),
    ("nombre", "A", "nombre"),
    ("cedula", "1234567890", "cédula"),
    ("password", "corta1", "8 caracteres"),
    ("password", "SoloLetrasLargas", "número"),
])
def test_no_crea_el_administrador_con_datos_malos(db, escenario, campo, valor, texto):
    datos = dict(email="otro.admin@uide.edu.ec", nombre="Otra Persona", cedula=cedula_valida(78), password="ClaveSegura2026")
    datos[campo] = valor
    with pytest.raises(ValueError, match=texto):
        crear_admin(db, **datos)


def test_no_repite_correo_ni_cedula(db, escenario):
    with pytest.raises(ValueError, match="correo"):
        crear_admin(db, escenario.admin, "Repetida", cedula_valida(79), "ClaveSegura2026")
    crear_admin(db, "uno@uide.edu.ec", "Persona Uno", cedula_valida(80), "ClaveSegura2026")
    with pytest.raises(ValueError, match="cédula"):
        crear_admin(db, "dos@uide.edu.ec", "Persona Dos", cedula_valida(80), "ClaveSegura2026")


def test_avisa_si_la_base_no_tiene_los_roles(db):
    with pytest.raises(ValueError, match="rol ADMIN"):
        crear_admin(db, "x@uide.edu.ec", "Persona Sola", cedula_valida(81), "ClaveSegura2026")
