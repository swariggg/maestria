"""Contraseña olvidada: no hay correos, así que se avisa al administrador para que la restablezca."""
from fastapi.testclient import TestClient
from conftest import API, CLAVE, crear_postulante, login, avisos


def _pedir(client, correo, ip=None):
    cliente = TestClient(client.app, client=(ip, 50000)) if ip else client
    return cliente.post(f"{API}/auth/olvide-clave", json={"email": correo})


def test_la_solicitud_llega_al_administrador_con_enlace_a_usuarios(client, db, escenario):
    crear_postulante(db, "olvidadiza@correo.ec", "Elena Olvidadiza")
    r = _pedir(client, "olvidadiza@correo.ec")
    assert r.status_code == 200, r.text

    h = login(client, escenario.admin)
    avisos_admin = client.get(f"{API}/notificaciones", headers=h).json()["avisos"]
    solicitud = [a for a in avisos_admin if a["tipo"] == "CLAVE_SOLICITUD"]
    assert len(solicitud) == 1
    assert "Elena Olvidadiza" in solicitud[0]["titulo"]
    assert "olvidadiza@correo.ec" in solicitud[0]["texto"]
    assert solicitud[0]["destino"] == "users"           # al tocar el aviso se abre Usuarios


def test_la_respuesta_no_revela_si_el_correo_existe(client, db, escenario):
    crear_postulante(db, "existe@correo.ec")
    con = _pedir(client, "existe@correo.ec").json()
    sin = _pedir(client, "no.existe@correo.ec").json()
    assert con == sin
    # y a un correo inexistente nadie le avisa al administrador
    h = login(client, escenario.admin)
    assert avisos(client, h).count("CLAVE_SOLICITUD") == 1


def test_pedirlo_varias_veces_avisa_una_sola_vez(client, db, escenario):
    crear_postulante(db, "insistente@correo.ec")
    for _ in range(3):
        assert _pedir(client, "insistente@correo.ec").status_code == 200
    h = login(client, escenario.admin)
    assert avisos(client, h).count("CLAVE_SOLICITUD") == 1


def test_una_misma_ip_no_puede_llenar_de_avisos_al_administrador(client, db, escenario):
    for i in range(5):
        assert _pedir(client, f"nadie{i}@correo.ec", ip="190.1.1.1").status_code == 200
    r = _pedir(client, "otro@correo.ec", ip="190.1.1.1")
    assert r.status_code == 429
    # otra red sí puede
    assert _pedir(client, "otro@correo.ec", ip="190.2.2.2").status_code == 200


def test_el_administrador_restablece_y_la_persona_entra_con_la_clave_temporal(client, db, escenario):
    uid_correo = "recupera@correo.ec"
    crear_postulante(db, uid_correo, "Rosa Recupera")
    _pedir(client, uid_correo)

    h_admin = login(client, escenario.admin)
    usuarios = client.get(f"{API}/usuarios", headers=h_admin).json()
    uid = next(u["id"] for u in usuarios if u["email"] == uid_correo)
    r = client.post(f"{API}/usuarios/{uid}/password", json={"password": "Temporal2026!"}, headers=h_admin)
    assert r.status_code == 200, r.text

    r = client.post(f"{API}/auth/login", json={"email": uid_correo, "password": "Temporal2026!"})
    assert r.status_code == 200
    assert r.json()["user"]["debe_cambiar_password"] is True       # la cambia al entrar
    client.cookies.clear()
    assert client.post(f"{API}/auth/login", json={"email": uid_correo, "password": CLAVE}).status_code == 401


def test_la_solicitud_queda_en_la_bitacora(client, db, escenario):
    crear_postulante(db, "bitacora@correo.ec")
    _pedir(client, "bitacora@correo.ec")
    h = login(client, escenario.admin)
    r = client.get(f"{API}/auditoria", headers=h, params={"accion": "SOLICITUD_CLAVE"})
    assert r.status_code == 200, r.text
    registros = r.json()["registros"]
    assert registros and registros[0]["accion_nombre"] == "Pidió restablecer su contraseña"
