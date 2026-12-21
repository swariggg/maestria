"""El panel del postulante trae lo necesario para abrir cada actividad pendiente directo desde el dashboard."""
from conftest import API, inscribir


def test_pendientes_y_calendario_traen_ids_para_abrir_la_actividad(client, escenario, db):
    h, insc_id = inscribir(client, db, "panel@gmail.com", escenario.conv_ia)
    r = client.get(f"{API}/dashboard/stats", headers=h)
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos["proximos_vencimientos"], "el postulante inscrito debe ver sus actividades"
    for item in datos["proximos_vencimientos"]:
        assert item["actividad_id"] and item["curso_id"]
        assert item["inscripcion_id"] == insc_id
    entregas = [e for e in datos["calendario"] if e["tipo"] == "ACTIVIDAD"]
    assert entregas
    for e in entregas:
        assert e["actividad_id"] and e["curso_id"] and e["inscripcion_id"] == insc_id

    # Los ids sirven para abrir la actividad: el curso la lista y la entrega es del postulante
    primero = datos["proximos_vencimientos"][0]
    lista = client.get(f"{API}/cursos/{primero['curso_id']}/actividades", headers=h)
    assert lista.status_code == 200
    assert primero["actividad_id"] in [a["id"] for a in lista.json()]
    entrega = client.get(f"{API}/evidencias/actividad/{primero['actividad_id']}/entrega",
                         params={"inscripcion_id": insc_id}, headers=h)
    assert entrega.status_code == 200, entrega.text


def test_graficos_del_dashboard_salen_de_los_datos_y_respetan_el_alcance(client, escenario, db):
    """Por programa, avance de 25 en 25, actividades, cumplimiento de fechas y seguimientos por tutor."""
    from datetime import datetime, timedelta
    from app.models import entities as m
    from conftest import calificar, entregar, login

    h1, insc1 = inscribir(client, db, "graf1@gmail.com", escenario.conv_ia)
    _, insc2 = inscribir(client, db, "graf2@gmail.com", escenario.conv_ia)
    inscribir(client, db, "graf3@gmail.com", escenario.conv_ciber)

    # graf1 entrega el taller a tiempo y el tutor lo aprueba
    version = entregar(client, h1, insc1, escenario.taller).json()["version_id"]
    ht = login(client, escenario.tutor_ia)
    assert calificar(client, ht, version, 4).status_code == 200
    # El tutor registra un contacto sin respuesta con graf2
    assert client.post(f"{API}/seguimientos", headers=ht, json={
        "inscripcion_id": insc2, "fecha_contacto": datetime.now().isoformat(), "tipo_contacto": "TELEFONO",
        "dato_contacto": "0987654321", "motivo": "Recordar el taller", "accion_realizada": "Llamada",
        "resultado": "No contestó", "hubo_respuesta": False}).status_code == 200
    # La prueba de IA ya venció sin que nadie la entregue
    prueba = db.get(m.ActividadCurso, escenario.prueba)
    prueba.fecha_apertura = datetime.now() - timedelta(days=10)
    prueba.fecha_limite = datetime.now() - timedelta(days=1)
    db.commit()

    g = client.get(f"{API}/dashboard/stats", headers=login(client, escenario.admin)).json()["graficos"]
    assert {p["codigo"]: p["total"] for p in g["por_programa"]} == {"MCS": 1, "MIA": 2}
    assert [t["tramo"] for t in g["avance_tramos"]] == ["0–24 %", "25–49 %", "50–74 %", "75–100 %"]
    assert sum(t["postulantes"] for t in g["avance_tramos"]) == 3
    taller = next(a for a in g["actividades"] if a["actividad_id"] == escenario.taller)
    assert (taller["postulantes"], taller["completadas"], taller["por_entregar"]) == (2, 1, 1)
    vencida = next(a for a in g["actividades"] if a["actividad_id"] == escenario.prueba)
    assert vencida["vencidas"] == 2
    assert g["cumplimiento_fechas"]["a_tiempo"] == 1 and g["cumplimiento_fechas"]["sin_entregar"] == 2
    assert g["seguimientos_por_tutor"] == [{"tutor_id": escenario.tutor_ia_id, "tutor": g["seguimientos_por_tutor"][0]["tutor"],
                                            "total": 1, "con_respuesta": 0, "sin_respuesta": 1}]

    # El coordinador de Ciberseguridad solo ve su programa; el tutor de IA, solo su curso
    gc = client.get(f"{API}/dashboard/stats", headers=login(client, escenario.coord_ciber)).json()["graficos"]
    assert [p["codigo"] for p in gc["por_programa"]] == ["MCS"]
    assert gc["seguimientos_por_tutor"] == []
    gt = client.get(f"{API}/dashboard/stats", headers=ht).json()["graficos"]
    assert {a["actividad_id"] for a in gt["actividades"]} == {escenario.taller, escenario.prueba}
