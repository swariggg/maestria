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
