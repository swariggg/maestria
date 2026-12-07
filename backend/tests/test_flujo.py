"""
Flujo completo del postulante, tal como lo vive cada rol, y las reglas del proceso.

Cada prueba cuenta una historia: qué hace la persona, qué responde la app y qué aviso
llega a la campana de quien corresponde.
"""
from datetime import date, datetime, timedelta

from app.models import entities as m
from conftest import API, avisos, calificar, cedula_valida, crear_postulante, entregar, inscribir, login


def test_flujo_completo_desde_el_registro_hasta_aprobar_el_preparatorio(client, escenario, db):
    # 1. La persona crea su cuenta y la app le da la bienvenida en la campana
    datos = {
        "email": "ana.torres@gmail.com", "password": "ClaveSegura2026", "nombre_completo": "Ana Lucía Torres Vega",
        "cedula": cedula_valida(900), "telefono": "0991234567", "acepta_datos": True,
    }
    r = client.post(f"{API}/auth/register", json=datos)
    assert r.status_code == 200, r.text
    h = login(client, "ana.torres@gmail.com", "ClaveSegura2026")
    assert "REGISTRO_EXITOSO" in avisos(client, h)

    # 2. Con el perfil incompleto no puede inscribirse, y la app le dice qué le falta
    r = client.post(f"{API}/inscripciones", json={"convocatoria_id": escenario.conv_ia}, headers=h)
    assert r.status_code == 400
    assert "Complete su perfil" in r.json()["detail"] and "fecha de nacimiento" in r.json()["detail"]

    # 3. Completa su perfil (ciudad de la lista de Ecuador)
    perfil = {
        "fecha_nacimiento": "1995-08-20", "telefono": "0991234567", "direccion": "Av. Amazonas N34",
        "ciudad": "Quito", "titulo_tercer_nivel": "Ingeniería en Software", "universidad_origen": "UIDE",
        "contacto_emergencia": "Rosa Vega", "telefono_emergencia": "0987776655",
    }
    r = client.put(f"{API}/perfil", json=perfil, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["ciudad"] == "Quito"

    # 4. Ve las dos convocatorias abiertas y se inscribe en la de IA
    r = client.get(f"{API}/inscripciones/convocatorias-abiertas", headers=h)
    abiertas = {c["id"]: c for c in r.json()}
    assert set(abiertas) == {escenario.conv_ia, escenario.conv_ciber}
    assert abiertas[escenario.conv_ia]["puede_inscribirse"] is True
    r = client.post(f"{API}/inscripciones", json={"convocatoria_id": escenario.conv_ia}, headers=h)
    assert r.status_code == 200, r.text
    inscripcion = r.json()
    insc_id = inscripcion["id"]
    assert inscripcion["estado_proceso"] == "EN_CURSO"          # la convocatoria no pide documentos
    assert inscripcion["cursos"] == ["Fundamentos de Matemática para IA"]
    assert "INSCRIPCION_CONFIRMADA" in avisos(client, h)

    # 5. Su tablero muestra las dos actividades del curso, pendientes
    r = client.get(f"{API}/tablero", headers=h)
    tablero = r.json()
    assert [a["titulo"] for a in tablero["actividades"]] == ["Taller 1: Álgebra lineal", "Prueba 1: Probabilidad"]
    assert {a["estado"] for a in tablero["actividades"]} == {"PENDIENTE"}

    # 6. Entrega el Taller 1; el tutor recibe el aviso de que hay algo por revisar
    r = entregar(client, h, insc_id, escenario.taller, "taller1.pdf")
    assert r.status_code == 200, r.text
    version_1 = r.json()["version_id"]
    assert r.json()["intentos_restantes"] == 2
    ht = login(client, escenario.tutor_ia)
    assert "ENTREGA_POR_REVISAR" in avisos(client, ht)

    # 7. El tutor pide una corrección; el postulante lo ve en la campana y en su tablero
    r = calificar(client, ht, version_1, 2, "REQUIERE_CORRECCION", observaciones="Falta justificar el paso 3.")
    assert r.status_code == 200, r.text
    assert "EVIDENCIA_EVALUADA" in avisos(client, h)
    estados = {a["titulo"]: a["estado"] for a in client.get(f"{API}/tablero", headers=h).json()["actividades"]}
    assert estados["Taller 1: Álgebra lineal"] == "POR_CORREGIR"

    # 8. Sube la corrección y el tutor la aprueba con 4/4
    r = entregar(client, h, insc_id, escenario.taller, "taller1_corregido.pdf")
    assert r.status_code == 200, r.text
    assert r.json()["numero_version"] == 2
    assert calificar(client, ht, r.json()["version_id"], 4).status_code == 200

    # 9. Entrega la Prueba 1 y saca 5/6: nota del curso 9/10 = 90 sobre 100, curso aprobado
    r = entregar(client, h, insc_id, escenario.prueba, "prueba1.pdf")
    assert calificar(client, ht, r.json()["version_id"], 5).status_code == 200
    avance = client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()
    curso = avance["cursos"][0]
    assert curso["nota_final"] == 90.0
    assert curso["estado_aprobacion"] == "APROBADO"
    assert curso["certificado_estado"] == "PENDIENTE"              # falta que el tutor lo verifique
    assert avance["porcentaje"] == 100.0
    assert avance["porcentaje_maestria"] == 0.0
    assert avance["estado_proceso"] == "EN_CURSO"                   # sin certificado verificado no aprueba
    assert "CERTIFICADO_EMITIDO" in avisos(client, h)
    assert "CERTIFICADO_POR_VERIFICAR" in avisos(client, ht)

    # 10. El tutor verifica el certificado: el postulante aprueba el preparatorio
    pendientes = client.get(f"{API}/certificados/pendientes", headers=ht).json()
    assert [p["inscripcion_id"] for p in pendientes] == [insc_id]
    r = client.patch(f"{API}/certificados/{pendientes[0]['asignacion_id']}/revision", json={"aprobar": True}, headers=ht)
    assert r.status_code == 200, r.text
    avance = client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()
    assert avance["estado_proceso"] == "APROBADO"
    assert avance["porcentaje_maestria"] == 100.0
    assert {"CERTIFICADO_REVISADO", "PROCESO_APROBADO"} <= set(avisos(client, h))

    # 11. Con el proceso cerrado ya no se aceptan más entregas
    r = entregar(client, h, insc_id, escenario.taller, "otra.pdf")
    assert r.status_code == 400
    assert "cerrada" in r.json()["detail"]

    # 12. Todo quedó en la bitácora
    acciones = {a for (a,) in db.query(m.RegistroAuditoria.accion).all()}
    assert {"REGISTRO", "LOGIN", "ACTUALIZAR_PERFIL", "INSCRIPCION", "UPLOAD_EVIDENCIA",
            "EVALUAR_EVIDENCIA", "VERIFICAR_CERTIFICADO", "CAMBIO_ESTADO_INSCRIPCION"} <= acciones


def test_un_postulante_solo_puede_estar_en_una_maestria(client, escenario, db):
    h, _ = inscribir(client, db, "solo.una@gmail.com", escenario.conv_ia)
    r = client.post(f"{API}/inscripciones", json={"convocatoria_id": escenario.conv_ciber}, headers=h)
    assert r.status_code == 400
    assert "solo puede estar en una maestría" in r.json()["detail"]
    # La lista de convocatorias le explica por qué no puede elegir la otra
    otra = [c for c in client.get(f"{API}/inscripciones/convocatorias-abiertas", headers=h).json()
            if c["id"] == escenario.conv_ciber][0]
    assert otra["puede_inscribirse"] is False


def test_no_puede_inscribirse_dos_veces_en_la_misma_convocatoria(client, escenario, db):
    h, _ = inscribir(client, db, "repetido@gmail.com", escenario.conv_ia)
    r = client.post(f"{API}/inscripciones", json={"convocatoria_id": escenario.conv_ia}, headers=h)
    assert r.status_code == 400
    assert "Ya se encuentra inscrito" in r.json()["detail"]


def test_documentacion_pendiente_no_frena_las_actividades_pero_si_la_aprobacion(client, escenario, db):
    db.add(m.RequisitoConvocatoria(convocatoria_id=escenario.conv_ia, nombre="Título de tercer nivel",
                                   es_obligatorio=True, formato_permitido="pdf"))
    db.commit()
    requisito_id = db.query(m.RequisitoConvocatoria.id).scalar()

    h, insc_id = inscribir(client, db, "docs.pendientes@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    assert client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()["estado_proceso"] == "DOCUMENTACION_PENDIENTE"

    # Avanza en el curso con normalidad y el tutor verifica el certificado...
    for actividad, puntos in ((escenario.taller, 4), (escenario.prueba, 6)):
        r = entregar(client, h, insc_id, actividad)
        assert r.status_code == 200, r.text
        assert calificar(client, ht, r.json()["version_id"], puntos).status_code == 200
    asignacion = client.get(f"{API}/certificados/pendientes", headers=ht).json()[0]["asignacion_id"]
    assert client.patch(f"{API}/certificados/{asignacion}/revision", json={"aprobar": True}, headers=ht).status_code == 200

    # ...pero sin el documento obligatorio no aprueba
    assert client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()["estado_proceso"] == "DOCUMENTACION_PENDIENTE"

    # Sube el título; al aprobarlo coordinación, el proceso queda aprobado
    r = client.post(f"{API}/documentos/upload", data={"inscripcion_id": insc_id, "requisito_id": requisito_id},
                    files={"file": ("titulo.pdf", b"%PDF-1.4 titulo", "application/pdf")}, headers=h)
    assert r.status_code == 200, r.text
    hc = login(client, escenario.coord_ia)
    r = client.patch(f"{API}/documentos/{r.json()['documento_id']}/revision",
                     json={"estado_revision": "APROBADO"}, headers=hc)
    assert r.status_code == 200, r.text
    assert r.json()["documentacion_completa"] is True
    assert r.json()["estado_proceso"] == "APROBADO"
    assert "PROCESO_APROBADO" in avisos(client, h)


def test_curso_con_nota_menor_a_70_no_se_aprueba_ni_emite_certificado(client, escenario, db):
    h, insc_id = inscribir(client, db, "nota.baja@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    for actividad, puntos in ((escenario.taller, 2), (escenario.prueba, 3)):   # 5/10 = 50
        r = entregar(client, h, insc_id, actividad)
        assert calificar(client, ht, r.json()["version_id"], puntos).status_code == 200
    curso = client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()["cursos"][0]
    assert curso["nota_final"] == 50.0
    assert curso["estado_aprobacion"] == "PENDIENTE"
    assert curso["certificado_estado"] is None


def test_la_calificacion_no_puede_superar_los_puntos_de_la_actividad(client, escenario, db):
    h, insc_id = inscribir(client, db, "puntos@gmail.com", escenario.conv_ia)
    version = entregar(client, h, insc_id, escenario.taller).json()["version_id"]
    r = calificar(client, login(client, escenario.tutor_ia), version, 5)      # el taller vale 4
    assert r.status_code == 400
    assert "entre 0 y la ponderación" in r.json()["detail"]


def test_solo_el_tutor_del_curso_califica(client, escenario, db):
    h, insc_id = inscribir(client, db, "tutor.correcto@gmail.com", escenario.conv_ia)
    version = entregar(client, h, insc_id, escenario.taller).json()["version_id"]
    # El coordinador no califica un curso que ya tiene tutor
    r = calificar(client, login(client, escenario.coord_ia), version, 4)
    assert r.status_code == 403
    assert "solo él o ella puede calificar" in r.json()["detail"]
    # El tutor de otra maestría ni siquiera ve al postulante
    assert calificar(client, login(client, escenario.tutor_ciber), version, 4).status_code == 403


def test_no_se_aceptan_entregas_tardias_salvo_la_correccion_pedida(client, escenario, db):
    h, insc_id = inscribir(client, db, "tarde@gmail.com", escenario.conv_ia)
    r = entregar(client, h, insc_id, escenario.taller)
    calificar(client, login(client, escenario.tutor_ia), r.json()["version_id"], 1, "REQUIERE_CORRECCION",
              observaciones="Rehacer el ejercicio 2.")

    # Vencen las dos actividades
    for act in db.query(m.ActividadCurso).filter(m.ActividadCurso.curso_id == escenario.curso_ia):
        act.fecha_limite = datetime.now() - timedelta(hours=1)
    db.commit()

    r = entregar(client, h, insc_id, escenario.prueba)
    assert r.status_code == 400
    assert "No se aceptan entregas tardías" in r.json()["detail"]
    # La corrección que pidió el tutor sí se recibe, marcada como tardía
    r = entregar(client, h, insc_id, escenario.taller, "correccion.pdf")
    assert r.status_code == 200, r.text
    assert r.json()["es_tardia"] is True


def test_agotar_los_intentos_de_una_actividad_obligatoria_cierra_el_proceso(client, escenario, db):
    db.query(m.ActividadCurso).filter(m.ActividadCurso.id == escenario.taller).update({"max_reenvios": 2})
    db.commit()
    h, insc_id = inscribir(client, db, "intentos@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    for _ in range(2):
        r = entregar(client, h, insc_id, escenario.taller)
        assert r.status_code == 200, r.text
        assert calificar(client, ht, r.json()["version_id"], 1, "REQUIERE_CORRECCION", observaciones="Incompleto").status_code == 200

    avance = client.get(f"{API}/inscripciones/{insc_id}/avance", headers=h).json()
    assert avance["estado_proceso"] == "NO_APROBADO"
    assert "PROCESO_NO_APROBADO" in avisos(client, h)
    assert entregar(client, h, insc_id, escenario.taller).status_code == 400


def test_archivo_con_formato_no_permitido_se_rechaza_y_no_cuenta_como_intento(client, escenario, db):
    h, insc_id = inscribir(client, db, "formato@gmail.com", escenario.conv_ia)
    r = client.post(f"{API}/evidencias/upload", data={"actividad_id": escenario.taller, "inscripcion_id": insc_id},
                    files={"file": ("virus.exe", b"MZ...", "application/octet-stream")}, headers=h)
    assert r.status_code == 400
    assert "Formato no permitido" in r.json()["detail"]
    assert db.query(m.EntregaEvidencia).count() == 0


def test_convocatoria_cerrada_ya_no_recibe_evidencias_pero_se_terminan_de_calificar(client, escenario, db):
    h, insc_id = inscribir(client, db, "cierre@gmail.com", escenario.conv_ia)
    version = entregar(client, h, insc_id, escenario.taller).json()["version_id"]
    hc = login(client, escenario.coord_ia)
    for estado in ("EN_CURSO", "CERRADA"):
        r = client.patch(f"{API}/programas/convocatorias/{escenario.conv_ia}/estado", json={"estado": estado}, headers=hc)
        assert r.status_code == 200, r.text

    r = entregar(client, h, insc_id, escenario.prueba)
    assert r.status_code == 400
    assert "cerrada" in r.json()["detail"]
    assert calificar(client, login(client, escenario.tutor_ia), version, 4).status_code == 200


def test_la_convocatoria_no_se_abre_si_un_curso_no_tiene_tutor(client, escenario, db):
    conv = db.get(m.Convocatoria, escenario.conv_ia)
    conv.estado = "PLANIFICADA"
    db.get(m.CursoPreparatorio, escenario.curso_ia).tutor_id = None
    db.commit()
    hc = login(client, escenario.coord_ia)
    r = client.patch(f"{API}/programas/convocatorias/{escenario.conv_ia}/estado", json={"estado": "ABIERTA"}, headers=hc)
    assert r.status_code == 400
    assert "Cada curso necesita un tutor" in r.json()["detail"]


def test_las_actividades_no_pueden_pasar_los_puntos_del_curso(client, escenario, db):
    ht = login(client, escenario.tutor_ia)
    ahora = datetime.now()
    r = client.post(f"{API}/cursos/actividades", headers=ht, json={
        "curso_id": escenario.curso_ia, "titulo": "Proyecto extra", "tipo": "PROYECTO", "ponderacion": 1,
        "fecha_apertura": ahora.isoformat(), "fecha_limite": (ahora + timedelta(days=5)).isoformat(),
    })
    assert r.status_code == 400                       # 4 + 6 ya suman los 10 puntos del curso
    assert "Quedan 0 puntos por asignar" in r.json()["detail"]


def test_el_registro_valida_cedula_clave_y_consentimiento(client, escenario):
    base = {"email": "nuevo@gmail.com", "password": "Clave2026x", "nombre_completo": "Nuevo Postulante",
            "cedula": cedula_valida(901), "acepta_datos": True}
    assert client.post(f"{API}/auth/register", json={**base, "cedula": "1234567890"}).json()["detail"].startswith("La cédula no es válida")
    assert "al menos una letra y un número" in client.post(f"{API}/auth/register", json={**base, "password": "solamenteletras"}).json()["detail"]
    assert "tratamiento de datos" in client.post(f"{API}/auth/register", json={**base, "acepta_datos": False}).json()["detail"]
    assert client.post(f"{API}/auth/register", json=base).status_code == 200
    assert "ya se encuentra registrado" in client.post(f"{API}/auth/register", json=base).json()["detail"]


def test_un_menor_de_edad_no_completa_el_perfil(client, escenario, db):
    crear_postulante(db, "menor@gmail.com", perfil_completo=False)
    h = login(client, "menor@gmail.com")
    hace_15_anios = (date.today() - timedelta(days=15 * 365)).isoformat()
    r = client.put(f"{API}/perfil", json={"fecha_nacimiento": hace_15_anios}, headers=h)
    assert r.status_code == 400
    assert "al menos 18 años" in r.json()["detail"]


def test_la_campana_cuenta_los_avisos_sin_leer_y_los_marca_como_leidos(client, escenario, db):
    h, _ = inscribir(client, db, "campana@gmail.com", escenario.conv_ia)
    campana = client.get(f"{API}/notificaciones", headers=h).json()
    assert campana["no_leidas"] == 1 and campana["avisos"][0]["tipo"] == "INSCRIPCION_CONFIRMADA"
    assert campana["avisos"][0]["destino"] == "enrollment"          # al hacer clic lleva a su inscripción
    assert client.post(f"{API}/notificaciones/leer-todas", headers=h).json()["marcadas"] == 1
    assert client.get(f"{API}/notificaciones", headers=h).json()["no_leidas"] == 0
