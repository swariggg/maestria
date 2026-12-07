"""Pruebas que no necesitan SQL Server: datos del equipo que se conecta y textos de los PDF."""
from app.services.seguridad import navegador, ubicacion, etiqueta
from app.services.pdf_estilo import humano, FUENTE


def test_navegador_y_sistema():
    assert navegador("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36") == "Chrome en Windows"
    assert navegador("Mozilla/5.0 (Windows NT 10.0) Chrome/131.0 Safari/537.36 Edg/131.0") == "Edge en Windows"
    assert navegador("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Version/17.0 Mobile Safari/604.1") == "Safari en iOS"
    assert navegador("python-httpx/0.27") == "Programa (no navegador)"
    assert navegador("") == "Desconocido"


def test_ubicacion_red_local():
    assert ubicacion("127.0.0.1") == "Red local"
    assert ubicacion("192.168.1.20") == "Red local"
    assert ubicacion("no-es-ip") is None


def test_etiquetas_en_espanol():
    assert etiqueta("LOGIN_FALLIDO") == "Inicio de sesión fallido"
    assert etiqueta("ALGO_NUEVO") == "Algo nuevo"


def test_textos_del_pdf():
    assert humano("REQUIERE_CORRECCION") == "Requiere corrección"
    assert humano("EN_PROCESO") == "En proceso"
    assert humano(None) == "-"
    assert FUENTE in ("TNR", "Times-Roman")


# ---------- Reglas de seguridad, probadas como las vive el administrador ----------

from app.models import entities as m  # noqa: E402
from conftest import API, avisos, inscribir, login  # noqa: E402


def _intento(client, correo, clave="ClaveEquivocada1", ip=None):
    from fastapi.testclient import TestClient
    from app.main import app
    cliente = TestClient(app, client=(ip, 50000)) if ip else client
    return cliente.post(f"{API}/auth/login", json={"email": correo, "password": clave})


def test_cinco_claves_equivocadas_bloquean_la_cuenta_y_avisan_al_administrador(client, escenario, db):
    for n in range(1, 5):
        r = _intento(client, escenario.tutor_ia)
        assert r.status_code == 401
        assert f"Le quedan {5 - n} intento(s)" in r.json()["detail"]
    r = _intento(client, escenario.tutor_ia)
    assert r.status_code == 423
    assert "bloqueada por 15 minutos" in r.json()["detail"]
    # Bloqueada: ni con la clave correcta entra
    assert _intento(client, escenario.tutor_ia, "Demo2026!").status_code == 423

    ha = login(client, escenario.admin)
    assert "SEGURIDAD_CUENTA_BLOQUEADA" in avisos(client, ha)
    panel = client.get(f"{API}/auditoria/seguridad", headers=ha).json()
    bloqueo = [a for a in panel["atencion"] if a["tipo"] == "CUENTA_BLOQUEADA"]
    assert len(bloqueo) == 1 and bloqueo[0]["puede_desbloquear"] is True
    assert panel["resumen"]["intentos_fallidos"] == 6 and panel["resumen"]["cuentas_bloqueadas"] == 1

    # El administrador la desbloquea y la persona vuelve a entrar
    r = client.post(f"{API}/usuarios/{bloqueo[0]['usuario_id']}/desbloquear", headers=ha)
    assert r.status_code == 200, r.text
    assert _intento(client, escenario.tutor_ia, "Demo2026!").status_code == 200


def test_probar_tres_cuentas_desde_una_misma_ip_avisa_de_posible_ataque(client, escenario, db):
    for correo in ("no.existe@uide.edu.ec", escenario.coord_ia, escenario.tutor_ciber):
        assert _intento(client, correo, ip="200.105.10.20").status_code == 401
    ha = login(client, escenario.admin)
    assert "SEGURIDAD_ATAQUE_POSIBLE" in avisos(client, ha)
    panel = client.get(f"{API}/auditoria/seguridad", headers=ha).json()
    sospechosa = [a for a in panel["atencion"] if a["tipo"] == "IP_SOSPECHOSA"]
    assert len(sospechosa) == 1
    assert "200.105.10.20" in sospechosa[0]["titulo"] and "1 con correos que no existen" in sospechosa[0]["detalle"]


def test_entrar_desde_un_equipo_nuevo_avisa_a_la_persona(client, escenario, db):
    chrome = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"
    iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Version/17.0 Mobile Safari/604.1"
    h = login(client, escenario.coord_ia, ip="190.12.1.1", navegador=chrome)       # primer ingreso: no avisa
    login(client, escenario.coord_ia, ip="190.12.1.1", navegador=chrome)           # mismo equipo: no avisa
    assert "CUENTA_ACCESO_NUEVO" not in avisos(client, h)
    login(client, escenario.coord_ia, ip="45.6.7.8", navegador=iphone)             # otra red y otro navegador
    assert "CUENTA_ACCESO_NUEVO" in avisos(client, h)
    panel = client.get(f"{API}/auditoria/seguridad", headers=login(client, escenario.admin)).json()
    nuevo = [a for a in panel["atencion"] if a["tipo"] == "LUGAR_NUEVO"]
    assert len(nuevo) == 1 and "Safari en iOS" in nuevo[0]["detalle"]


def test_quien_insiste_en_ver_datos_ajenos_aparece_en_seguridad(client, escenario, db):
    h, _ = inscribir(client, db, "insistente@gmail.com", escenario.conv_ia, "Postulante Insistente")
    for ruta in ("/usuarios", "/auditoria", "/configuracion"):
        assert client.get(f"{API}{ruta}", headers=h).status_code == 403
    panel = client.get(f"{API}/auditoria/seguridad", headers=login(client, escenario.admin)).json()
    denegados = [a for a in panel["atencion"] if a["tipo"] == "ACCESOS_DENEGADOS"]
    assert len(denegados) == 1
    assert "Postulante Insistente" in denegados[0]["titulo"] and "3 veces" in denegados[0]["detalle"]


def test_los_cambios_de_administracion_guardan_el_antes_y_el_despues(client, escenario, db):
    ha = login(client, escenario.admin)
    r = client.put(f"{API}/configuracion", json={"valores": {"DIAS_INACTIVIDAD_RIESGO": "10"}}, headers=ha)
    assert r.status_code == 200, r.text
    cambios = client.get(f"{API}/auditoria/cambios", headers=ha).json()
    assert cambios, "el cambio de parámetro debe aparecer"
    assert cambios[0]["responsable"] == "Administración General"
    assert "DIAS_INACTIVIDAD_RIESGO" in str(cambios[0]["despues"]) and "10" in str(cambios[0]["despues"])


def test_la_bitacora_completa_se_puede_filtrar(client, escenario, db):
    ha = login(client, escenario.admin)
    _intento(client, escenario.coord_ia)
    r = client.get(f"{API}/auditoria", params={"accion": "LOGIN_FALLIDO"}, headers=ha)
    assert r.status_code == 200, r.text
    filas = r.json()["registros"]
    assert len(filas) == 1 and filas[0]["accion"] == "LOGIN_FALLIDO"
    assert filas[0]["accion_nombre"] == "Inicio de sesión fallido"
