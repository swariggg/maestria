"""
Quién puede ver y hacer qué.

Regla general: el administrador ve todo; el coordinador, sus maestrías; el tutor, a los postulantes
de sus cursos; y el postulante, solo lo suyo. Cada intento de salirse de eso responde 403 y queda
registrado para la sección Seguridad.
"""
from app.models import entities as m
from conftest import API, entregar, inscribir, login


def _dos_postulantes(client, db, escenario):
    """Uno en IA y otro en Ciberseguridad."""
    h_ia, insc_ia = inscribir(client, db, "ia@gmail.com", escenario.conv_ia, "Postulante de IA")
    h_cs, insc_cs = inscribir(client, db, "ciber@gmail.com", escenario.conv_ciber, "Postulante de Ciber")
    return h_ia, insc_ia, h_cs, insc_cs


def test_sin_sesion_no_se_ve_nada(client, escenario):
    for ruta in ("/postulantes", "/tablero", "/notificaciones", "/dashboard/stats", "/auditoria/seguridad"):
        assert client.get(f"{API}{ruta}").status_code == 401, ruta


def test_un_postulante_no_ve_el_avance_ni_el_reporte_de_otro(client, escenario, db):
    h_ia, insc_ia, h_cs, insc_cs = _dos_postulantes(client, db, escenario)
    assert client.get(f"{API}/inscripciones/{insc_ia}/avance", headers=h_ia).status_code == 200
    assert client.get(f"{API}/inscripciones/{insc_cs}/avance", headers=h_ia).status_code == 403
    assert client.get(f"{API}/reportes/individual/{insc_cs}/pdf", headers=h_ia).status_code == 403


def test_un_postulante_no_puede_subir_evidencias_a_nombre_de_otro(client, escenario, db):
    h_ia, insc_ia, h_cs, insc_cs = _dos_postulantes(client, db, escenario)
    r = entregar(client, h_ia, insc_cs, escenario.taller_ciber)
    assert r.status_code == 403
    assert db.query(m.EntregaEvidencia).count() == 0


def test_cada_coordinador_ve_solo_a_los_postulantes_de_su_maestria(client, escenario, db):
    _, insc_ia, _, insc_cs = _dos_postulantes(client, db, escenario)
    ids = lambda h: {p["id"] for p in client.get(f"{API}/postulantes", headers=h).json()}  # noqa: E731
    assert ids(login(client, escenario.coord_ia)) == {insc_ia}
    assert ids(login(client, escenario.coord_ciber)) == {insc_cs}
    assert ids(login(client, escenario.admin)) == {insc_ia, insc_cs}


def test_cada_tutor_ve_solo_a_los_postulantes_de_sus_cursos(client, escenario, db):
    _, insc_ia, _, insc_cs = _dos_postulantes(client, db, escenario)
    ht = login(client, escenario.tutor_ia)
    assert {p["id"] for p in client.get(f"{API}/postulantes", headers=ht).json()} == {insc_ia}
    assert client.get(f"{API}/inscripciones/{insc_cs}/avance", headers=ht).status_code == 403
    assert client.get(f"{API}/inscripciones/{insc_ia}/historial", headers=ht).status_code == 200


def test_un_coordinador_no_administra_la_maestria_de_otro(client, escenario, db):
    hc = login(client, escenario.coord_ia)
    r = client.patch(f"{API}/programas/convocatorias/{escenario.conv_ciber}/estado", json={"estado": "EN_CURSO"}, headers=hc)
    assert r.status_code == 403
    assert client.get(f"{API}/reportes/matriz/excel", params={"programa_id": escenario.prog_ciber}, headers=hc).status_code == 403


def test_solo_el_administrador_entra_a_seguridad_usuarios_y_configuracion(client, escenario, db):
    _, _, _, _ = _dos_postulantes(client, db, escenario)
    for correo in (escenario.coord_ia, escenario.tutor_ia, "ia@gmail.com"):
        h = login(client, correo)
        for ruta in ("/auditoria/seguridad", "/auditoria", "/usuarios", "/configuracion"):
            assert client.get(f"{API}{ruta}", headers=h).status_code == 403, (correo, ruta)
    ha = login(client, escenario.admin)
    for ruta in ("/auditoria/seguridad", "/auditoria", "/usuarios", "/configuracion"):
        assert client.get(f"{API}{ruta}", headers=ha).status_code == 200, ruta


def test_un_postulante_no_califica_ni_registra_seguimientos(client, escenario, db):
    h, insc_id = inscribir(client, db, "curioso@gmail.com", escenario.conv_ia)
    version = entregar(client, h, insc_id, escenario.taller).json()["version_id"]
    r = client.post(f"{API}/evaluaciones", json={"version_id": version, "puntaje_obtenido": 4, "resultado": "APROBADO"}, headers=h)
    assert r.status_code == 403
    r = client.post(f"{API}/seguimientos", headers=h, json={
        "inscripcion_id": insc_id, "fecha_contacto": "2026-12-01T10:00:00", "tipo_contacto": "WHATSAPP",
        "motivo": "x", "accion_realizada": "x", "resultado": "x"})
    assert r.status_code == 403


def test_cada_acceso_denegado_queda_en_la_bitacora_con_quien_y_donde(client, escenario, db):
    h, _ = inscribir(client, db, "intruso@gmail.com", escenario.conv_ia)
    assert client.get(f"{API}/auditoria/seguridad", headers=h).status_code == 403
    registro = db.query(m.RegistroAuditoria).filter(m.RegistroAuditoria.accion == "ACCESO_DENEGADO").one()
    usuario = db.query(m.Usuario).filter(m.Usuario.email == "intruso@gmail.com").one()
    assert registro.usuario_id == usuario.id
    assert "/auditoria/seguridad" in registro.datos_nuevos_json
