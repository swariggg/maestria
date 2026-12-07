import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_roles, verify_applicant_access
from app.models.entities import (
    Usuario, VersionEvidencia, EntregaEvidencia, EvaluacionEvidencia, 
    AsignacionCurso, ActividadCurso, RegistroAuditoria, CriterioEvaluacion, PuntajeCriterio
)
from app.schemas.pydantic_models import EvaluationCreate, EvaluationOut
from app.services.risk_engine import evaluate_applicant_risk
from app.services.process_emails import (
    correo_evidencia_evaluada, correo_proceso_aprobado, correo_no_aprobado_por_intentos, correo_certificado_emitido
)
from app.services.progress_service import (
    actualizar_estado_inscripcion, inscripcion_cerrada, CONV_PERMITE_CALIFICAR, mensaje_convocatoria,
    marcar_no_aprobado_por_intentos
)
from app.api.v1.groups import grupo_de_asignacion, asignaciones_del_grupo

RESULTADOS = ["APROBADO", "REQUIERE_CORRECCION", "RECHAZADO"]


def _validar_evaluador(db: Session, user: Usuario, curso) -> None:
    """Califica el tutor del curso. El coordinador o el admin solo cuando el curso todavía no tiene tutor."""
    if curso.tutor_id:
        if user.id != curso.tutor_id:
            raise HTTPException(
                status_code=403,
                detail=f"El tutor de {curso.nombre} es {curso.tutor.nombre_completo}; solo él o ella puede calificar."
            )
    elif user.rol.codigo == "TUTOR":
        raise HTTPException(status_code=403, detail="No es el tutor de este curso.")


def _puntaje_con_rubrica(db: Session, actividad: ActividadCurso, data: EvaluationCreate):
    """Con criterios, la nota es la suma de los puntajes por criterio. Sin criterios, la nota directa."""
    criterios = db.query(CriterioEvaluacion).filter(CriterioEvaluacion.actividad_id == actividad.id).all()
    if not criterios:
        if data.puntaje_obtenido is None:
            raise HTTPException(status_code=400, detail="Indique la calificación.")
        return float(data.puntaje_obtenido), []
    por_id = {c.id: c for c in criterios}
    recibidos = {p.criterio_id: p.puntaje for p in data.puntajes}
    faltan = [c.criterio for c in criterios if c.id not in recibidos]
    extra = [i for i in recibidos if i not in por_id]
    if faltan or extra:
        raise HTTPException(status_code=400, detail="Califique cada criterio de la rúbrica." + (f" Faltan: {', '.join(faltan)}." if faltan else ""))
    for cid, pts in recibidos.items():
        maximo = float(por_id[cid].puntaje_maximo)
        if pts < 0 or pts > maximo:
            raise HTTPException(status_code=400, detail=f"'{por_id[cid].criterio}' admite de 0 a {maximo:g} puntos.")
    return round(sum(recibidos.values()), 2), [(cid, pts) for cid, pts in recibidos.items()]


def _puntajes_out(evaluacion) -> list:
    return [
        {"criterio_id": p.criterio_id, "criterio": p.criterio.criterio, "puntaje": float(p.puntaje),
         "puntaje_maximo": float(p.criterio.puntaje_maximo)}
        for p in evaluacion.puntajes
    ]

def _versiones_del_grupo(db: Session, version: VersionEvidencia, grupo) -> list:
    """
    Las copias de esta misma entrega grupal en los demás integrantes (mismo archivo guardado).
    Solo cuentan las que todavía se pueden calificar: inscripción vigente y convocatoria que lo permite.
    """
    otras = []
    ids = [a.id for a in asignaciones_del_grupo(grupo) if a.id != version.entrega.asignacion_curso_id]
    if not ids:
        return otras
    copias = db.query(VersionEvidencia).join(EntregaEvidencia, EntregaEvidencia.id == VersionEvidencia.entrega_id).filter(
        EntregaEvidencia.asignacion_curso_id.in_(ids),
        EntregaEvidencia.actividad_id == version.entrega.actividad_id,
        VersionEvidencia.ruta_privada == version.ruta_privada,
    ).all()
    for c in copias:
        insc = c.entrega.asignacion_curso.inscripcion
        if inscripcion_cerrada(insc) or insc.convocatoria.estado not in CONV_PERMITE_CALIFICAR:
            continue
        if c.id != max(v.id for v in c.entrega.versiones):
            continue
        otras.append(c)
    return otras


def _guardar_evaluacion(db: Session, evaluador: Usuario, version: VersionEvidencia, resultado: str, puntaje: float,
                        puntajes: list, observaciones, recomendaciones, motivo: str = None):
    """Crea o actualiza la evaluación de una versión y su puntaje por criterio; devuelve (evaluación, datos anteriores)."""
    evaluacion = db.query(EvaluacionEvidencia).filter(EvaluacionEvidencia.version_id == version.id).first()
    anterior = None
    if not evaluacion:
        evaluacion = EvaluacionEvidencia(version_id=version.id, evaluador_id=evaluador.id)
        db.add(evaluacion)
    else:
        anterior = {"nota": float(evaluacion.puntaje_obtenido), "resultado": evaluacion.resultado}
        evaluacion.evaluador_id = evaluador.id
        evaluacion.motivo_recalificacion = motivo
        db.query(PuntajeCriterio).filter(PuntajeCriterio.evaluacion_id == evaluacion.id).delete()
    evaluacion.puntaje_obtenido = puntaje
    evaluacion.resultado = resultado
    evaluacion.observaciones = observaciones
    evaluacion.recomendaciones = recomendaciones
    evaluacion.fecha_evaluacion = datetime.now()
    db.flush()
    for cid, pts in puntajes:
        db.add(PuntajeCriterio(evaluacion_id=evaluacion.id, criterio_id=cid, puntaje=pts))
    entrega = version.entrega
    entrega.estado_entrega = resultado
    entrega.actualizada_en = datetime.now()
    db.flush()
    return evaluacion, anterior


router = APIRouter(prefix="/evaluaciones", tags=["Evaluaciones y Calificaciones"])

@router.post("", response_model=EvaluationOut)
def evaluate_evidence_version(
    data: EvaluationCreate,
    current_user: Usuario = Depends(require_roles("ADMIN", "COORDINADOR", "TUTOR")),
    db: Session = Depends(get_db)
):
    version = db.query(VersionEvidencia).filter(VersionEvidencia.id == data.version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Versión de evidencia no encontrada.")

    entrega = version.entrega
    asig_curso = entrega.asignacion_curso
    inscripcion = asig_curso.inscripcion

    # Validar permisos
    if not verify_applicant_access(current_user, inscripcion.postulante_id, db):
        raise HTTPException(status_code=403, detail="No tiene autorización para evaluar a este postulante.")

    if inscripcion_cerrada(inscripcion):
        raise HTTPException(status_code=400, detail=f"La inscripción está cerrada ({inscripcion.estado_proceso}); ya no admite calificaciones.")
    if inscripcion.convocatoria.estado not in CONV_PERMITE_CALIFICAR:
        raise HTTPException(status_code=400, detail=f"{mensaje_convocatoria(inscripcion.convocatoria)} No se pueden registrar calificaciones.")

    _validar_evaluador(db, current_user, asig_curso.curso)
    if data.resultado not in RESULTADOS:
        raise HTTPException(status_code=400, detail=f"Resultado inválido. Use: {', '.join(RESULTADOS)}.")
    if version.id != max(v.id for v in entrega.versiones):
        raise HTTPException(status_code=400, detail="Solo se califica la última versión enviada.")

    actividad = entrega.actividad
    puntaje, puntajes = _puntaje_con_rubrica(db, actividad, data)
    if puntaje < 0 or puntaje > float(actividad.ponderacion):
        raise HTTPException(
            status_code=400,
            detail=f"La calificación ({puntaje:g}) debe estar entre 0 y la ponderación de la actividad ({float(actividad.ponderacion):g})."
        )

    # Recalificar: solo quien calificó, y explicando por qué
    previa = db.query(EvaluacionEvidencia).filter(EvaluacionEvidencia.version_id == version.id).first()
    motivo = None
    if previa:
        if previa.evaluador_id != current_user.id:
            raise HTTPException(status_code=403, detail=f"Solo {previa.evaluador.nombre_completo}, que calificó esta versión, puede recalificarla.")
        motivo = (data.motivo_recalificacion or "").strip()
        if len(motivo) < 5:
            raise HTTPException(status_code=400, detail="Para cambiar una calificación escriba el motivo.")

    # Actividad grupal: la misma nota, observaciones y rúbrica quedan en cada integrante del grupo
    grupo = grupo_de_asignacion(db, asig_curso.id) if actividad.es_grupal else None
    companeras = _versiones_del_grupo(db, version, grupo) if grupo else []

    # (inscripción, evaluación, ¿acaba de aprobar el proceso?, motivo de no aprobación, certificados nuevos, datos anteriores)
    resultados = []
    for v in [version] + companeras:
        insc = v.entrega.asignacion_curso.inscripcion
        ev, ant = _guardar_evaluacion(
            db, current_user, v, data.resultado, puntaje, puntajes, data.observaciones, data.recomendaciones, motivo
        )
        # Recalcular nota y aprobación del curso, y con ello el estado de la inscripción
        aprobo = actualizar_estado_inscripcion(db, insc, current_user.id)
        # Si agotó los intentos de una actividad obligatoria sin aprobarla, el proceso termina
        no_aprobado = None if aprobo else marcar_no_aprobado_por_intentos(db, insc, current_user.id)
        nuevos = [a.id for a in insc.__dict__.pop("_certificados_nuevos", [])]
        resultados.append((insc, ev, aprobo, no_aprobado, nuevos, ant))

    db.commit()

    # Auditoría (una por evaluación guardada)
    for insc, ev, _, _, _, anterior in resultados:
        db.refresh(ev)
        datos = {"nota": puntaje, "resultado": data.resultado, "motivo": motivo if anterior else None}
        if grupo:
            datos["grupo"] = grupo.nombre
        db.add(RegistroAuditoria(
            usuario_id=current_user.id,
            accion="RECALIFICAR_EVIDENCIA" if anterior else "EVALUAR_EVIDENCIA",
            entidad="EVALUACION_EVIDENCIA",
            entidad_id=str(ev.id),
            datos_anteriores_json=json.dumps(anterior) if anterior else None,
            datos_nuevos_json=json.dumps(datos, ensure_ascii=False)
        ))
    db.commit()

    # Una evidencia aprobada o rechazada cambia el riesgo del postulante
    for insc, ev, aprobo, no_aprobado, nuevos, _ in resultados:
        evaluate_applicant_risk(db, insc.id)
        db.refresh(ev)
        correo_evidencia_evaluada(db, insc, ev, grupo.nombre if grupo else None)
        for asig_id in nuevos:
            correo_certificado_emitido(db, db.get(AsignacionCurso, asig_id))
        if aprobo:
            correo_proceso_aprobado(db, insc)
        if no_aprobado:
            correo_no_aprobado_por_intentos(db, insc, no_aprobado)
    evaluacion = resultados[0][1]
    db.refresh(evaluacion)

    return EvaluationOut(
        id=evaluacion.id,
        version_id=evaluacion.version_id,
        evaluador_id=evaluacion.evaluador_id,
        evaluador_nombre=current_user.nombre_completo,
        puntaje_obtenido=float(evaluacion.puntaje_obtenido),
        resultado=evaluacion.resultado,
        observaciones=evaluacion.observaciones,
        recomendaciones=evaluacion.recomendaciones,
        fecha_evaluacion=evaluacion.fecha_evaluacion,
        puntajes=_puntajes_out(evaluacion),
    )
