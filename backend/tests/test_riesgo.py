"""
Semáforo de riesgo, alertas y recordatorios.

- Rojo (ALTO): 7 días o más sin avanzar, 2 contactos seguidos sin respuesta o una actividad vencida sin entregar.
- Amarillo (MEDIO): una actividad sin entregar que vence en 5 días o menos, bajo avance o un compromiso incumplido.
- Verde (BAJO): al día.
Las alertas se abren solas cuando aparece la condición y se cierran solas cuando desaparece.
"""
from datetime import date, datetime, timedelta

from app.models import entities as m
from app.services.notification_service import check_and_send_deadline_reminders
from app.services.risk_engine import evaluate_applicant_risk
from conftest import API, avisos, calificar, entregar, inscribir, login


def _alertas_abiertas(db, insc_id):
    return sorted(a.tipo_alerta for a in db.query(m.AlertaRiesgo).filter(
        m.AlertaRiesgo.inscripcion_id == insc_id, m.AlertaRiesgo.resuelta == False))  # noqa: E712


def test_postulante_al_dia_queda_en_verde(client, escenario, db):
    _, insc_id = inscribir(client, db, "aldia@gmail.com", escenario.conv_ia)
    resultado = evaluate_applicant_risk(db, insc_id)
    assert resultado["nivel_riesgo"] == "BAJO"
    assert _alertas_abiertas(db, insc_id) == []


def test_siete_dias_sin_avanzar_es_riesgo_alto_y_avisa_al_tutor(client, escenario, db):
    _, insc_id = inscribir(client, db, "inactivo@gmail.com", escenario.conv_ia)
    insc = db.get(m.Inscripcion, insc_id)
    insc.fecha_ultimo_avance = datetime.now() - timedelta(days=8)
    db.commit()

    resultado = evaluate_applicant_risk(db, insc_id)
    assert resultado["nivel_riesgo"] == "ALTO"
    assert "Inactividad prolongada de 8 días" in resultado["motivo_riesgo"]
    assert _alertas_abiertas(db, insc_id) == ["INACTIVIDAD"]
    assert "ALERTA_RIESGO" in avisos(client, login(client, escenario.tutor_ia))

    # Volver a evaluar no duplica la alerta
    evaluate_applicant_risk(db, insc_id)
    assert _alertas_abiertas(db, insc_id) == ["INACTIVIDAD"]


def test_la_alerta_se_cierra_sola_cuando_el_postulante_vuelve_a_entregar(client, escenario, db):
    h, insc_id = inscribir(client, db, "vuelve@gmail.com", escenario.conv_ia)
    db.get(m.Inscripcion, insc_id).fecha_ultimo_avance = datetime.now() - timedelta(days=10)
    db.commit()
    evaluate_applicant_risk(db, insc_id)
    assert _alertas_abiertas(db, insc_id) == ["INACTIVIDAD"]

    assert entregar(client, h, insc_id, escenario.taller).status_code == 200   # la entrega reevalúa el riesgo
    db.expire_all()
    assert _alertas_abiertas(db, insc_id) == []
    assert db.get(m.Inscripcion, insc_id).nivel_riesgo == "BAJO"
    cerrada = db.query(m.AlertaRiesgo).filter(m.AlertaRiesgo.inscripcion_id == insc_id).one()
    assert "Resuelta automáticamente" in cerrada.accion_tomada


def test_dos_contactos_seguidos_sin_respuesta_es_riesgo_alto(client, escenario, db):
    _, insc_id = inscribir(client, db, "noresponde@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    for dias in (3, 1):
        r = client.post(f"{API}/seguimientos", headers=ht, json={
            "inscripcion_id": insc_id, "fecha_contacto": (datetime.now() - timedelta(days=dias)).isoformat(),
            "tipo_contacto": "WHATSAPP", "dato_contacto": "0987654321", "motivo": "Recordar el Taller 1",
            "accion_realizada": "Mensaje por WhatsApp", "resultado": "Sin respuesta", "hubo_respuesta": False,
        })
        assert r.status_code == 200, r.text
    db.expire_all()
    insc = db.get(m.Inscripcion, insc_id)
    assert insc.nivel_riesgo == "ALTO"
    assert "CONTACTO_SIN_RESPUESTA" in _alertas_abiertas(db, insc_id)


def test_actividad_por_vencer_pinta_amarillo_sin_abrir_alerta(client, escenario, db):
    _, insc_id = inscribir(client, db, "porvencer@gmail.com", escenario.conv_ia)
    # Al final del día para que "en 3 días" no dependa de la hora a la que se corran las pruebas
    db.get(m.ActividadCurso, escenario.taller).fecha_limite = (datetime.now() + timedelta(days=3)).replace(hour=23, minute=59)
    db.commit()
    resultado = evaluate_applicant_risk(db, insc_id)
    assert resultado["nivel_riesgo"] == "MEDIO"
    assert "vence en 3 días" in resultado["motivo_riesgo"]
    assert _alertas_abiertas(db, insc_id) == []


def test_actividad_vencida_sin_entregar_es_riesgo_alto(client, escenario, db):
    _, insc_id = inscribir(client, db, "vencida@gmail.com", escenario.conv_ia)
    db.get(m.ActividadCurso, escenario.taller).fecha_limite = datetime.now() - timedelta(hours=2)
    db.commit()
    resultado = evaluate_applicant_risk(db, insc_id)
    assert resultado["nivel_riesgo"] == "ALTO"
    assert _alertas_abiertas(db, insc_id) == ["SIN_EVIDENCIA"]
    assert "Taller 1: Álgebra lineal" in resultado["motivo_riesgo"]


def test_compromiso_incumplido_es_riesgo_medio(client, escenario, db):
    _, insc_id = inscribir(client, db, "compromiso@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    r = client.post(f"{API}/seguimientos", headers=ht, json={
        "inscripcion_id": insc_id, "fecha_contacto": datetime.now().isoformat(), "tipo_contacto": "TEAMS",
        "motivo": "Planificar entregas", "accion_realizada": "Reunión por Teams", "resultado": "Se acordó una fecha",
        "hubo_respuesta": True, "compromisos": [{"descripcion": "Enviar avance del taller",
                                                 "fecha_compromiso": (date.today() - timedelta(days=1)).isoformat()}],
    })
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(m.Inscripcion, insc_id).nivel_riesgo == "MEDIO"
    assert _alertas_abiertas(db, insc_id) == ["COMPROMISO_VENCIDO"]


def test_al_aprobar_el_preparatorio_se_cierran_todas_las_alertas(client, escenario, db):
    h, insc_id = inscribir(client, db, "cierra.alertas@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    # Queda una alerta manual abierta (por ejemplo, una derivación)
    db.add(m.AlertaRiesgo(inscripcion_id=insc_id, tipo_alerta="REPROBACION", nivel_riesgo="MEDIO", motivo_detallado="Revisión manual"))
    db.commit()
    for actividad, puntos in ((escenario.taller, 4), (escenario.prueba, 6)):
        calificar(client, ht, entregar(client, h, insc_id, actividad).json()["version_id"], puntos)
    asignacion = client.get(f"{API}/certificados/pendientes", headers=ht).json()[0]["asignacion_id"]
    client.patch(f"{API}/certificados/{asignacion}/revision", json={"aprobar": True}, headers=ht)
    db.expire_all()
    assert db.get(m.Inscripcion, insc_id).estado_proceso == "APROBADO"
    assert _alertas_abiertas(db, insc_id) == []


def test_el_administrador_cambia_los_dias_de_inactividad_y_la_regla_lo_respeta(client, escenario, db):
    _, insc_id = inscribir(client, db, "parametro@gmail.com", escenario.conv_ia)
    db.get(m.Inscripcion, insc_id).fecha_ultimo_avance = datetime.now() - timedelta(days=4)
    db.commit()
    assert evaluate_applicant_risk(db, insc_id)["nivel_riesgo"] == "BAJO"      # 4 días < 7

    ha = login(client, escenario.admin)
    r = client.put(f"{API}/configuracion", json={"valores": {"DIAS_INACTIVIDAD_RIESGO": "3"}}, headers=ha)
    assert r.status_code == 200, r.text
    assert evaluate_applicant_risk(db, insc_id)["nivel_riesgo"] == "ALTO"      # 4 días >= 3
    # Un valor fuera de rango se rechaza con un mensaje claro
    r = client.put(f"{API}/configuracion", json={"valores": {"DIAS_INACTIVIDAD_RIESGO": "0"}}, headers=ha)
    assert r.status_code == 400
    assert "Debe estar entre 1 y 90" in r.json()["detail"]


def test_recordatorio_de_vencimiento_llega_una_sola_vez_y_no_a_quien_ya_entrego(client, escenario, db):
    h1, insc_1 = inscribir(client, db, "recordar@gmail.com", escenario.conv_ia, "Quien no ha entregado")
    h2, insc_2 = inscribir(client, db, "yaentrego@gmail.com", escenario.conv_ia, "Quien ya entregó")
    assert entregar(client, h2, insc_2, escenario.taller).status_code == 200
    # El taller vence en 5 días (uno de los días de recordatorio: 15, 10, 5, 3 y 1)
    db.get(m.ActividadCurso, escenario.taller).fecha_limite = datetime.now() + timedelta(days=5, hours=3)
    db.commit()

    primera = check_and_send_deadline_reminders(db)
    assert primera["recordatorios_enviados"] == 1
    tipo = f"RECORDATORIO_VENCIMIENTO_{escenario.taller}_5D"
    assert tipo in avisos(client, h1)
    assert tipo not in avisos(client, h2)

    # La tarea diaria puede correr varias veces el mismo día sin repetir el aviso
    assert check_and_send_deadline_reminders(db)["recordatorios_enviados"] == 0
