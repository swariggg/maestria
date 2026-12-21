"""
Datos de los gráficos del dashboard (administrador, coordinador y tutor).

Todo se calcula en el momento con lo que hay en la base, para las inscripciones que el usuario puede ver:
- por_programa: postulantes de cada programa (en marcha, aprobados y cerrados).
- avance_tramos: postulantes en marcha según su % de avance, de 25 en 25.
- actividades: por actividad, cuántos postulantes la tienen aprobada, en revisión, por corregir,
  por entregar dentro del plazo y vencida sin entregar.
- cumplimiento_fechas: de las entregas cuyo plazo ya llegó, cuántas fueron a tiempo, tarde o no se entregaron.
- seguimientos_por_tutor: seguimientos registrados por cada tutor, con y sin respuesta del postulante.
"""
from collections import OrderedDict
from datetime import datetime
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.models.entities import (
    Inscripcion, EntregaEvidencia, SeguimientoPostulante, Usuario
)
from app.services.estado_actividades import estado_actividad
from app.services.progress_service import calcular_avance, asignaciones_del_postulante, inscripcion_cerrada

TRAMOS = [("0–24 %", 0, 25), ("25–49 %", 25, 50), ("50–74 %", 50, 75), ("75–100 %", 75, 101)]

# Estado de la actividad (estado_actividades) -> columna del gráfico
COLUMNA = {
    "APROBADA": "completadas",
    "EN_REVISION": "en_revision",
    "POR_CORREGIR": "por_corregir",
    "RECHAZADA": "por_corregir",
    "PENDIENTE": "por_entregar",
    "PROXIMA": "por_entregar",
    "VENCIDA": "vencidas",
}


def datos_graficos(db: Session, inscripciones: Iterable[Inscripcion], solo_tutor_id: Optional[int] = None,
                   ahora: datetime = None) -> dict:
    ahora = ahora or datetime.now()
    inscripciones = list(inscripciones)

    # 1. Postulantes por programa
    por_programa = OrderedDict()
    for i in sorted(inscripciones, key=lambda x: x.convocatoria.programa.codigo):
        prog = i.convocatoria.programa
        fila = por_programa.setdefault(prog.id, {"codigo": prog.codigo, "nombre": prog.nombre,
                                                 "en_marcha": 0, "aprobados": 0, "cerrados": 0, "total": 0})
        fila["total"] += 1
        if i.estado_proceso == "APROBADO":
            fila["aprobados"] += 1
        elif inscripcion_cerrada(i):
            fila["cerrados"] += 1
        else:
            fila["en_marcha"] += 1

    # 2. Avance de 25 en 25 (solo procesos en marcha)
    tramos = [{"tramo": t, "desde": a, "hasta": min(b, 100), "postulantes": 0} for t, a, b in TRAMOS]
    for i in inscripciones:
        if inscripcion_cerrada(i):
            continue
        pct = calcular_avance(db, i)["porcentaje"]
        for t, (_, a, b) in zip(tramos, TRAMOS):
            if a <= pct < b:
                t["postulantes"] += 1
                break

    # 3 y 4. Actividades y cumplimiento de fechas
    actividades = OrderedDict()
    fechas = {"a_tiempo": 0, "tarde": 0, "sin_entregar": 0, "en_plazo": 0}
    for i in inscripciones:
        if i.estado_proceso == "RETIRADO":
            continue
        for asig in asignaciones_del_postulante(db, i):
            curso = asig.curso
            if solo_tutor_id is not None and curso.tutor_id != solo_tutor_id:
                continue
            entregas = {e.actividad_id: e for e in db.query(EntregaEvidencia).filter(
                EntregaEvidencia.asignacion_curso_id == asig.id).all()}
            for act in curso.actividades:
                if act.estado != "ACTIVO":
                    continue
                entrega = entregas.get(act.id)
                fila = actividades.setdefault(act.id, {
                    "actividad_id": act.id, "titulo": act.titulo, "curso": curso.codigo, "tipo": act.tipo,
                    "fecha_limite": act.fecha_limite.strftime("%Y-%m-%d"), "postulantes": 0,
                    "completadas": 0, "en_revision": 0, "por_corregir": 0, "por_entregar": 0, "vencidas": 0,
                })
                fila["postulantes"] += 1
                fila[COLUMNA[estado_actividad(act, entrega, ahora)]] += 1

                primera = entrega.versiones[0] if entrega and entrega.versiones else None
                if primera:
                    fechas["tarde" if primera.es_tardia else "a_tiempo"] += 1
                elif ahora > act.fecha_limite:
                    fechas["sin_entregar"] += 1
                else:
                    fechas["en_plazo"] += 1

    lista_act = sorted(actividades.values(), key=lambda a: (a["fecha_limite"], a["curso"], a["titulo"]))
    totales = {k: sum(a[k] for a in lista_act) for k in ("completadas", "en_revision", "por_corregir", "por_entregar", "vencidas")}
    con_plazo = fechas["a_tiempo"] + fechas["tarde"] + fechas["sin_entregar"]
    fechas["porcentaje_a_tiempo"] = round(100 * fechas["a_tiempo"] / con_plazo, 1) if con_plazo else None

    # 5. Seguimientos por tutor
    ids = [i.id for i in inscripciones]
    consulta = db.query(SeguimientoPostulante).filter(SeguimientoPostulante.inscripcion_id.in_(ids)) if ids else None
    if consulta is not None and solo_tutor_id is not None:
        consulta = consulta.filter(SeguimientoPostulante.tutor_id == solo_tutor_id)
    por_tutor = {}
    for s in (consulta.all() if consulta is not None else []):
        fila = por_tutor.setdefault(s.tutor_id, {"tutor_id": s.tutor_id, "tutor": "", "total": 0,
                                                 "con_respuesta": 0, "sin_respuesta": 0})
        fila["total"] += 1
        fila["con_respuesta" if s.hubo_respuesta else "sin_respuesta"] += 1
    for t_id, fila in por_tutor.items():
        u = db.get(Usuario, t_id)
        fila["tutor"] = u.nombre_completo if u else f"Tutor {t_id}"

    return {
        "por_programa": list(por_programa.values()),
        "avance_tramos": tramos,
        "actividades": lista_act,
        "actividades_totales": totales,
        "cumplimiento_fechas": fechas,
        "seguimientos_por_tutor": sorted(por_tutor.values(), key=lambda f: (-f["total"], f["tutor"])),
    }
