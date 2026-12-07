"""
Actividades grupales: los postulantes se organizan en grupos dentro de cada curso (por ejemplo de 3 personas)
y, cuando el tutor marca una actividad como grupal, la entrega se hace una vez y la nota es para todo el grupo.
"""
from app.models import entities as m
from conftest import API, avisos, calificar, entregar, inscribir, login


def _hacer_grupal(db, actividad_id: int):
    db.get(m.ActividadCurso, actividad_id).es_grupal = True
    db.commit()


def _tres_postulantes(client, escenario, db):
    """Ana, Beto y Cami, inscritos en IA. Devuelve [(encabezados, inscripcion_id)] en ese orden."""
    return [
        inscribir(client, db, f"{n}@gmail.com", escenario.conv_ia, n.title())
        for n in ("ana", "beto", "cami")
    ]


def _grupo(client, escenario, h, nombre):
    r = client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": nombre}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["grupo_id"]


def _unirse(client, h, grupo_id):
    return client.post(f"{API}/grupos/{grupo_id}/unirse", headers=h)


def _version_de(db, insc_id: int, actividad_id: int):
    """Última versión entregada por esa inscripción en esa actividad, o None."""
    return db.query(m.VersionEvidencia).join(m.EntregaEvidencia).join(m.AsignacionCurso).filter(
        m.AsignacionCurso.inscripcion_id == insc_id, m.EntregaEvidencia.actividad_id == actividad_id
    ).order_by(m.VersionEvidencia.id.desc()).first()


# ---------- Armar los grupos ----------

def test_crear_unirse_y_salir_de_un_grupo(client, escenario, db):
    (ha, _), (hb, _), (hc, _) = _tres_postulantes(client, escenario, db)
    gid = _grupo(client, escenario, ha, "Los Primos")

    r = client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=hb).json()
    assert r["integrantes_por_grupo"] == 3
    assert r["mi_grupo_id"] is None
    assert [g["nombre"] for g in r["grupos"]] == ["Los Primos"]
    assert r["grupos"][0]["cupos_libres"] == 2
    assert r["sin_grupo"] == 2                                   # el postulante solo ve cuántos faltan

    assert _unirse(client, hb, gid).status_code == 200
    r = client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=hb).json()
    assert r["mi_grupo_id"] == gid
    assert [i["nombre"] for i in r["grupos"][0]["integrantes"]] == ["Ana", "Beto"]
    assert [i["soy_yo"] for i in r["grupos"][0]["integrantes"]] == [False, True]

    # Beto cambia de idea: sale, y puede entrar a otro
    assert client.post(f"{API}/grupos/{gid}/salir", headers=hb).status_code == 200
    gid2 = _grupo(client, escenario, hb, "Los Segundos")
    assert gid2 != gid

    # Si el último integrante sale, el grupo desaparece
    assert client.post(f"{API}/grupos/{gid2}/salir", headers=hb).status_code == 200
    nombres = [g["nombre"] for g in client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=hb).json()["grupos"]]
    assert nombres == ["Los Primos"]

    # Queda en la bitácora
    acciones = {a.accion for a in db.query(m.RegistroAuditoria).filter(m.RegistroAuditoria.entidad == "GRUPO_CURSO")}
    assert {"CREAR_GRUPO", "UNIRSE_GRUPO", "SALIR_GRUPO"} <= acciones


def test_un_solo_grupo_por_curso_y_nombres_distintos(client, escenario, db):
    (ha, _), (hb, _), _ = _tres_postulantes(client, escenario, db)
    gid = _grupo(client, escenario, ha, "Los Primos")

    r = client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": "Otro"}, headers=ha)
    assert r.status_code == 400 and "Ya está en un grupo" in r.json()["detail"]
    assert _unirse(client, ha, gid).status_code == 400            # ya está dentro
    r = client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": "  los   primos "}, headers=hb)
    assert r.status_code == 400 and "Ya hay un grupo con ese nombre" in r.json()["detail"]
    r = client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": "ab"}, headers=hb)
    assert r.status_code == 422                                    # nombre muy corto


def test_el_tamano_del_grupo_lo_fija_el_parametro(client, escenario, db):
    (ha, _), (hb, _), (hc, _) = _tres_postulantes(client, escenario, db)
    gid = _grupo(client, escenario, ha, "Los Primos")
    assert _unirse(client, hb, gid).status_code == 200
    assert _unirse(client, hc, gid).status_code == 200           # con 3 de cupo todavía entran

    cuarto, _ = inscribir(client, db, "dani@gmail.com", escenario.conv_ia, "Dani")
    r = _unirse(client, cuarto, gid)
    assert r.status_code == 400 and "completo (3 integrantes)" in r.json()["detail"]
    assert client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=cuarto).json()["grupos"][0]["lleno"] is True

    # El administrador lo baja a 2: un grupo nuevo ya solo admite dos
    admin = login(client, escenario.admin)
    r = client.put(f"{API}/configuracion", json={"valores": {"INTEGRANTES_POR_GRUPO": "2"}}, headers=admin)
    assert r.status_code == 200, r.text
    gid2 = _grupo(client, escenario, cuarto, "Los Dos")
    otro, _ = inscribir(client, db, "eli@gmail.com", escenario.conv_ia, "Eli")
    otro2, _ = inscribir(client, db, "fer@gmail.com", escenario.conv_ia, "Fer")
    assert _unirse(client, otro, gid2).status_code == 200
    r = _unirse(client, otro2, gid2)
    assert r.status_code == 400 and "completo (2 integrantes)" in r.json()["detail"]
    r = client.put(f"{API}/configuracion", json={"valores": {"INTEGRANTES_POR_GRUPO": "1"}}, headers=admin)
    assert r.status_code == 400                                    # mínimo 2 personas


def test_permisos_de_los_grupos(client, escenario, db):
    (ha, _), _, _ = _tres_postulantes(client, escenario, db)
    gid = _grupo(client, escenario, ha, "Los Primos")
    ciber, _ = inscribir(client, db, "otra@gmail.com", escenario.conv_ciber, "Otra Maestría")
    tutor = login(client, escenario.tutor_ia)
    coord = login(client, escenario.coord_ia)
    tutor_otro = login(client, escenario.tutor_ciber)

    # Quien es de otra maestría no ve ni toca los grupos de este curso
    assert client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=ciber).status_code == 404
    assert client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": "Intruso"}, headers=ciber).status_code == 404
    assert _unirse(client, ciber, gid).status_code == 404
    assert client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=tutor_otro).status_code == 404

    # El tutor y el coordinador los ven (con los nombres de quienes aún no tienen grupo) pero no arman grupos
    for h in (tutor, coord):
        r = client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=h)
        assert r.status_code == 200, r.text
        assert r.json()["sin_grupo"] == ["Beto", "Cami"]
        assert client.post(f"{API}/grupos/curso/{escenario.curso_ia}", json={"nombre": "Tutores"}, headers=h).status_code == 403
        assert _unirse(client, h, gid).status_code == 403

    # Sin iniciar sesión, nada
    assert client.get(f"{API}/grupos/curso/{escenario.curso_ia}").status_code == 401


# ---------- Entregar y calificar en grupo ----------

def test_la_entrega_de_un_integrante_llega_a_todo_el_grupo(client, escenario, db):
    (ha, ia), (hb, ib), (hc, ic) = _tres_postulantes(client, escenario, db)
    _hacer_grupal(db, escenario.taller)

    # Sin grupo no se puede entregar una actividad grupal, y la pantalla lo explica
    r = entregar(client, ha, ia, escenario.taller)
    assert r.status_code == 400 and "actividad grupal" in r.json()["detail"]
    info = client.get(f"{API}/evidencias/actividad/{escenario.taller}/entrega?inscripcion_id={ia}", headers=ha).json()
    assert info["es_grupal"] is True and info["grupo"] is None and info["puede_enviar"] is False

    gid = _grupo(client, escenario, ha, "Los Primos")
    assert _unirse(client, hb, gid).status_code == 200
    info = client.get(f"{API}/evidencias/actividad/{escenario.taller}/entrega?inscripcion_id={ia}", headers=ha).json()
    assert info["puede_enviar"] is True
    assert info["grupo"] == {"id": gid, "nombre": "Los Primos", "integrantes": ["Ana", "Beto"]}

    # Ana entrega: Beto recibe la misma entrega; Cami (sin grupo) no
    r = entregar(client, ha, ia, escenario.taller, "taller_grupal.pdf")
    assert r.status_code == 200, r.text
    assert r.json()["companeros_con_copia"] == 1 and "Los Primos" in r.json()["mensaje"]
    va, vb = _version_de(db, ia, escenario.taller), _version_de(db, ib, escenario.taller)
    assert vb is not None and _version_de(db, ic, escenario.taller) is None
    assert (va.nombre_archivo_original, va.hash_sha256, va.numero_version) == (vb.nombre_archivo_original, vb.hash_sha256, 1)
    assert va.id != vb.id and va.entrega_id != vb.entrega_id
    info_b = client.get(f"{API}/evidencias/actividad/{escenario.taller}/entrega?inscripcion_id={ib}", headers=hb).json()
    assert info_b["estado_entrega"] == "ENTREGADO" and info_b["numero_versiones"] == 1

    # Beto se entera por la campana; el tutor recibe un solo aviso de entrega (no uno por integrante)
    assert "EVIDENCIA_CARGADA" in avisos(client, hb)
    ht = login(client, escenario.tutor_ia)
    r = client.get(f"{API}/notificaciones", headers=ht).json()
    assert [a["tipo"] for a in r["avisos"]].count("ENTREGA_POR_REVISAR") == 1

    # Cami no puede entregar la actividad grupal porque no tiene grupo, pero sí la individual
    assert entregar(client, hc, ic, escenario.taller).status_code == 400
    assert entregar(client, hc, ic, escenario.prueba).status_code == 200


def test_las_actividades_individuales_no_se_comparten(client, escenario, db):
    (ha, ia), (hb, ib), _ = _tres_postulantes(client, escenario, db)
    gid = _grupo(client, escenario, ha, "Los Primos")
    _unirse(client, hb, gid)
    assert entregar(client, ha, ia, escenario.prueba).status_code == 200      # la Prueba no es grupal
    assert _version_de(db, ib, escenario.prueba) is None


def test_la_nota_de_una_actividad_grupal_es_para_todo_el_grupo(client, escenario, db):
    (ha, ia), (hb, ib), (hc, ic) = _tres_postulantes(client, escenario, db)
    _hacer_grupal(db, escenario.taller)
    gid = _grupo(client, escenario, ha, "Los Primos")
    _unirse(client, hb, gid)
    ht = login(client, escenario.tutor_ia)

    # El tutor pide una corrección calificando la entrega de Beto: llega también a Ana
    entregar(client, ha, ia, escenario.taller, "v1.pdf")
    r = calificar(client, ht, _version_de(db, ib, escenario.taller).id, 2, "REQUIERE_CORRECCION", observaciones="Falta el paso 3.")
    assert r.status_code == 200, r.text
    for h, insc in ((ha, ia), (hb, ib)):
        info = client.get(f"{API}/evidencias/actividad/{escenario.taller}/entrega?inscripcion_id={insc}", headers=h).json()
        assert info["estado_entrega"] == "REQUIERE_CORRECCION"
        ev = info["versiones"][0]["evaluacion"]
        assert ev["puntaje_obtenido"] == 2 and ev["observaciones"] == "Falta el paso 3."
        assert "EVIDENCIA_EVALUADA" in avisos(client, h)

    # Beto sube la corrección y le llega a Ana; el tutor la aprueba con 4/4 para los dos
    r = entregar(client, hb, ib, escenario.taller, "v2.pdf")
    assert r.status_code == 200 and r.json()["numero_version"] == 2
    assert _version_de(db, ia, escenario.taller).numero_version == 2
    r = calificar(client, ht, _version_de(db, ia, escenario.taller).id, 4)
    assert r.status_code == 200, r.text
    for h, insc in ((ha, ia), (hb, ib)):
        avance = client.get(f"{API}/inscripciones/{insc}/avance", headers=h).json()
        assert avance["cursos"][0]["nota_final"] == 40.0                    # 4 de 10 puntos del curso

    # Quien no está en el grupo no recibe nada
    assert client.get(f"{API}/inscripciones/{ic}/avance", headers=hc).json()["cursos"][0]["nota_final"] is None

    # Recalificar cambia la nota de todo el grupo y exige el motivo
    version = _version_de(db, ia, escenario.taller)
    assert calificar(client, ht, version.id, 3).status_code == 400
    r = calificar(client, ht, version.id, 3, motivo_recalificacion="Se revisó la rúbrica.")
    assert r.status_code == 200, r.text
    for insc, h in ((ia, ha), (ib, hb)):
        assert client.get(f"{API}/inscripciones/{insc}/avance", headers=h).json()["cursos"][0]["nota_final"] == 30.0

    # Cada calificación queda en la bitácora con el nombre del grupo
    db.expire_all()
    auditoria = db.query(m.RegistroAuditoria).filter(m.RegistroAuditoria.accion == "RECALIFICAR_EVIDENCIA").all()
    assert len(auditoria) == 2 and all('"grupo": "Los Primos"' in a.datos_nuevos_json for a in auditoria)


def test_el_grupo_queda_fijo_despues_de_entregar(client, escenario, db):
    (ha, ia), (hb, ib), (hc, ic) = _tres_postulantes(client, escenario, db)
    _hacer_grupal(db, escenario.taller)
    gid = _grupo(client, escenario, ha, "Los Primos")
    _unirse(client, hb, gid)
    assert entregar(client, ha, ia, escenario.taller).status_code == 200

    r = _unirse(client, hc, gid)
    assert r.status_code == 400 and "ya entregó una actividad grupal" in r.json()["detail"]
    r = client.post(f"{API}/grupos/{gid}/salir", headers=hb)
    assert r.status_code == 400 and "ya no puede salir" in r.json()["detail"]
    grupo = client.get(f"{API}/grupos/curso/{escenario.curso_ia}", headers=hc).json()["grupos"][0]
    assert grupo["bloqueado"] is True


def test_un_companero_con_el_proceso_cerrado_no_recibe_la_entrega(client, escenario, db):
    (ha, ia), (hb, ib), _ = _tres_postulantes(client, escenario, db)
    _hacer_grupal(db, escenario.taller)
    gid = _grupo(client, escenario, ha, "Los Primos")
    _unirse(client, hb, gid)

    # Beto se retira del proceso: Ana puede seguir entregando y la copia no le llega a él
    db.get(m.Inscripcion, ib).estado_proceso = "RETIRADO"
    db.commit()
    r = entregar(client, ha, ia, escenario.taller)
    assert r.status_code == 200, r.text
    assert r.json()["companeros_con_copia"] == 0
    assert _version_de(db, ib, escenario.taller) is None

    # Y la nota solo se aplica a quien sigue vigente
    ht = login(client, escenario.tutor_ia)
    assert calificar(client, ht, r.json()["version_id"], 4).status_code == 200
    assert client.get(f"{API}/inscripciones/{ia}/avance", headers=ha).json()["cursos"][0]["nota_final"] == 40.0


# ---------- Crear la actividad ----------

def test_el_tutor_marca_la_actividad_como_grupal_y_no_puede_cambiarla_si_ya_hay_entregas(client, escenario, db):
    ht = login(client, escenario.tutor_ia)
    act = db.get(m.ActividadCurso, escenario.taller)
    cuerpo = {
        "titulo": act.titulo, "tipo": "ASIGNACION", "instrucciones": "En parejas.",
        "fecha_apertura": act.fecha_apertura.isoformat(), "fecha_limite": act.fecha_limite.isoformat(),
        "ponderacion": 4, "es_obligatorio": True, "extensiones_permitidas": "pdf", "tamano_max_mb": 5,
        "max_reenvios": 3, "es_grupal": True,
    }
    r = client.put(f"{API}/cursos/actividades/{escenario.taller}", json=cuerpo, headers=ht)
    assert r.status_code == 200, r.text
    assert r.json()["es_grupal"] is True
    lista = client.get(f"{API}/cursos/{escenario.curso_ia}/actividades", headers=ht).json()
    assert {a["titulo"]: a["es_grupal"] for a in lista} == {"Taller 1: Álgebra lineal": True, "Prueba 1: Probabilidad": False}

    (ha, ia), _, _ = _tres_postulantes(client, escenario, db)
    _grupo(client, escenario, ha, "Los Primos")
    assert entregar(client, ha, ia, escenario.taller).status_code == 200

    cuerpo["es_grupal"] = False
    r = client.put(f"{API}/cursos/actividades/{escenario.taller}", json=cuerpo, headers=ht)
    assert r.status_code == 400 and "no se puede cambiar entre individual y grupal" in r.json()["detail"]
