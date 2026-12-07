"""
Reportes: informe individual (PDF), matriz consolidada (Excel y PDF) y trazabilidad (Excel y PDF).

Se revisa que el archivo sea válido, que lleve el estilo de la UIDE (logo y letra Times) y que
cada rol reciba solo los postulantes que le corresponden.
"""
import io

import openpyxl

from conftest import API, calificar, entregar, inscribir, login


def _excel(respuesta):
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.content.startswith(b"PK\x03\x04")
    return openpyxl.load_workbook(io.BytesIO(respuesta.content)).active


def _pdf(respuesta):
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.headers["content-type"] == "application/pdf"
    contenido = respuesta.content
    assert contenido.startswith(b"%PDF")
    return contenido


def _con_avance(client, db, escenario):
    """Un postulante de IA con el Taller 1 aprobado y otro de Ciberseguridad sin entregas."""
    h, insc_ia = inscribir(client, db, "reporte.ia@gmail.com", escenario.conv_ia, "Valeria Ruiz Andrade")
    calificar(client, login(client, escenario.tutor_ia), entregar(client, h, insc_ia, escenario.taller).json()["version_id"], 4)
    _, insc_cs = inscribir(client, db, "reporte.cs@gmail.com", escenario.conv_ciber, "Diego Salazar Mora")
    return insc_ia, insc_cs


def test_informe_individual_en_pdf_con_logo_y_letra_times(client, escenario, db):
    insc_ia, _ = _con_avance(client, db, escenario)
    pdf = _pdf(client.get(f"{API}/reportes/individual/{insc_ia}/pdf", headers=login(client, escenario.coord_ia)))
    assert b"/Subtype /Image" in pdf                    # logo de la UIDE
    assert b"Times" in pdf or b"TNR" in pdf             # Times New Roman (o Times si el equipo no la tiene)
    assert len(pdf) > 5000


def test_el_postulante_descarga_su_propio_informe(client, escenario, db):
    h, insc_id = inscribir(client, db, "mio@gmail.com", escenario.conv_ia)
    _pdf(client.get(f"{API}/reportes/individual/{insc_id}/pdf", headers=h))


def test_matriz_en_excel_trae_una_fila_por_postulante_con_su_avance(client, escenario, db):
    _con_avance(client, db, escenario)
    hoja = _excel(client.get(f"{API}/reportes/matriz/excel", headers=login(client, escenario.admin)))
    encabezados = [c.value for c in hoja[4]]
    assert encabezados[:2] == ["Postulante", "Cédula"] and "Nivel de Riesgo" in encabezados
    filas = {fila[0]: dict(zip(encabezados, fila)) for fila in hoja.iter_rows(min_row=5, values_only=True) if fila[0]}
    assert set(filas) == {"Valeria Ruiz Andrade", "Diego Salazar Mora"}
    assert filas["Valeria Ruiz Andrade"]["Programa"] == "MIA"
    assert filas["Valeria Ruiz Andrade"]["Actividades Pendientes"] == 1        # aprobó 1 de 2


def test_el_coordinador_solo_exporta_su_maestria(client, escenario, db):
    _con_avance(client, db, escenario)
    hoja = _excel(client.get(f"{API}/reportes/matriz/excel", headers=login(client, escenario.coord_ciber)))
    nombres = [fila[0] for fila in hoja.iter_rows(min_row=5, values_only=True) if fila[0]]
    assert nombres == ["Diego Salazar Mora"]


def test_el_tutor_solo_ve_a_sus_postulantes_en_la_matriz(client, escenario, db):
    _con_avance(client, db, escenario)
    hoja = _excel(client.get(f"{API}/reportes/matriz/excel", headers=login(client, escenario.tutor_ia)))
    nombres = [fila[0] for fila in hoja.iter_rows(min_row=5, values_only=True) if fila[0]]
    assert nombres == ["Valeria Ruiz Andrade"]


def test_matriz_en_pdf(client, escenario, db):
    _con_avance(client, db, escenario)
    pdf = _pdf(client.get(f"{API}/reportes/matriz/pdf", headers=login(client, escenario.coord_ia)))
    assert b"/Subtype /Image" in pdf


def test_trazabilidad_en_excel_y_pdf_muestra_cada_contacto_del_tutor(client, escenario, db):
    insc_ia, _ = _con_avance(client, db, escenario)
    r = client.post(f"{API}/seguimientos", headers=login(client, escenario.tutor_ia), json={
        "inscripcion_id": insc_ia, "fecha_contacto": "2026-12-01T10:30:00", "tipo_contacto": "TELEFONO",
        "dato_contacto": "0987654321", "motivo": "Revisar la Prueba 1", "accion_realizada": "Llamada telefónica",
        "resultado": "Se comprometió a entregar el lunes", "hubo_respuesta": True})
    assert r.status_code == 200, r.text
    hc = login(client, escenario.coord_ia)
    hoja = _excel(client.get(f"{API}/reportes/trazabilidad/excel", params={"inscripcion_id": insc_ia}, headers=hc))
    texto = " ".join(str(v) for fila in hoja.iter_rows(values_only=True) for v in fila if v)
    assert "Valeria Ruiz Andrade" in texto
    assert "Revisar la Prueba 1" in texto and "Se comprometió a entregar el lunes" in texto
    _pdf(client.get(f"{API}/reportes/trazabilidad/pdf", params={"inscripcion_id": insc_ia}, headers=hc))
    # Formato desconocido
    assert client.get(f"{API}/reportes/trazabilidad/word", headers=hc).status_code == 400


def test_certificado_del_curso_en_pdf(client, escenario, db):
    h, insc_id = inscribir(client, db, "certificado@gmail.com", escenario.conv_ia)
    ht = login(client, escenario.tutor_ia)
    for actividad, puntos in ((escenario.taller, 4), (escenario.prueba, 6)):
        calificar(client, ht, entregar(client, h, insc_id, actividad).json()["version_id"], puntos)
    asignacion = client.get(f"{API}/certificados/inscripcion/{insc_id}", headers=h).json()["cursos"][0]["asignacion_id"]
    _pdf(client.get(f"{API}/certificados/{asignacion}/pdf", headers=h))


def test_cada_reporte_generado_queda_en_la_bitacora(client, escenario, db):
    from app.models.entities import RegistroAuditoria
    insc_ia, _ = _con_avance(client, db, escenario)
    ha = login(client, escenario.admin)
    client.get(f"{API}/reportes/individual/{insc_ia}/pdf", headers=ha)
    client.get(f"{API}/reportes/matriz/excel", headers=ha)
    acciones = {a for (a,) in db.query(RegistroAuditoria.accion).all()}
    assert {"GENERAR_REPORTE_PDF", "GENERAR_MATRIZ_EXCEL"} <= acciones
