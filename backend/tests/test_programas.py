"""
Programas de maestría: editar y desactivar.

- Solo el administrador y el coordinador asignado al programa pueden editarlo o desactivarlo.
- El código no cambia (identifica al programa en reportes y certificados).
- No se desactiva un programa con convocatorias abiertas o en curso.
- Un programa inactivo no recibe convocatorias nuevas ni puede abrir una, y no se lista a los tutores.
- Cada cambio queda en la bitácora.
"""
from app.models import entities as m
from conftest import API, login


def _cerrar_convocatoria(db, conv_id):
    conv = db.get(m.Convocatoria, conv_id)
    conv.estado = "FINALIZADA"
    db.commit()


def test_el_coordinador_edita_su_programa_y_queda_en_la_bitacora(client, escenario, db):
    h = login(client, escenario.coord_ia)
    r = client.put(f"{API}/programas/{escenario.prog_ia}",
                   json={"nombre": "Maestría en Inteligencia Artificial Aplicada", "descripcion": "Nueva malla 2027"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["nombre"] == "Maestría en Inteligencia Artificial Aplicada"
    assert r.json()["codigo"] == "MIA"
    registro = db.query(m.RegistroAuditoria).filter(m.RegistroAuditoria.accion == "EDITAR_PROGRAMA").one()
    assert "Maestría en Inteligencia Artificial" in registro.datos_anteriores_json


def test_un_coordinador_no_edita_ni_desactiva_un_programa_ajeno(client, escenario):
    h = login(client, escenario.coord_ciber)
    assert client.put(f"{API}/programas/{escenario.prog_ia}", json={"nombre": "Otro nombre"}, headers=h).status_code == 403
    assert client.patch(f"{API}/programas/{escenario.prog_ia}/estado", json={"estado": "INACTIVO"}, headers=h).status_code == 403


def test_tutor_no_puede_editar_programas(client, escenario):
    h = login(client, escenario.tutor_ia)
    assert client.put(f"{API}/programas/{escenario.prog_ia}", json={"nombre": "Otro nombre"}, headers=h).status_code == 403


def test_no_se_desactiva_con_una_convocatoria_abierta(client, escenario):
    h = login(client, escenario.coord_ia)
    r = client.patch(f"{API}/programas/{escenario.prog_ia}/estado", json={"estado": "INACTIVO"}, headers=h)
    assert r.status_code == 400
    assert "Ciérrelas primero" in r.json()["detail"]


def test_programa_inactivo_no_recibe_convocatorias_y_se_puede_reactivar(client, escenario, db):
    _cerrar_convocatoria(db, escenario.conv_ia)
    h = login(client, escenario.admin)
    r = client.patch(f"{API}/programas/{escenario.prog_ia}/estado", json={"estado": "INACTIVO"}, headers=h)
    assert r.status_code == 200 and r.json()["estado"] == "INACTIVO"

    nueva = {"programa_id": escenario.prog_ia, "codigo": "MIA-2028", "nombre": "Convocatoria 2028",
             "fecha_apertura": "2028-01-01", "fecha_cierre": "2028-02-01",
             "fecha_inicio_preparatorio": "2028-02-05", "fecha_fin_preparatorio": "2028-04-01"}
    r = client.post(f"{API}/programas/convocatorias", json=nueva, headers=h)
    assert r.status_code == 400 and "desactivado" in r.json()["detail"]

    # El tutor ya no lo ve en su lista; el administrador sí
    ht = login(client, escenario.tutor_ia)
    assert escenario.prog_ia not in [p["id"] for p in client.get(f"{API}/programas", headers=ht).json()]
    assert escenario.prog_ia in [p["id"] for p in client.get(f"{API}/programas", headers=h).json()]

    r = client.patch(f"{API}/programas/{escenario.prog_ia}/estado", json={"estado": "ACTIVO"}, headers=h)
    assert r.status_code == 200 and r.json()["estado"] == "ACTIVO"
    acciones = [a for (a,) in db.query(m.RegistroAuditoria.accion).filter(m.RegistroAuditoria.entidad == "PROGRAMA")]
    assert "DESACTIVAR_PROGRAMA" in acciones and "ACTIVAR_PROGRAMA" in acciones


def test_estado_invalido_se_rechaza(client, escenario):
    h = login(client, escenario.admin)
    assert client.patch(f"{API}/programas/{escenario.prog_ia}/estado", json={"estado": "BORRADO"}, headers=h).status_code == 400
