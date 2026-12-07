import os
import json
import uuid
import hashlib
from datetime import datetime
from typing import List
from app.services.archivos import verificar_contenido, mime_seguro
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, verify_applicant_access
from app.core.config import settings
from app.models.entities import (
    Usuario, ActividadCurso, AsignacionCurso, EntregaEvidencia, 
    VersionEvidencia, Inscripcion, RegistroAuditoria
)
from app.schemas.pydantic_models import EvidenceOut
from app.services.risk_engine import evaluate_applicant_risk
from app.services.process_emails import correo_evidencia_cargada, correo_evidencia_grupal
from app.api.v1.groups import grupo_de_asignacion, asignaciones_del_grupo
from app.services.progress_service import (
    asignacion_para_actividad, inscripcion_cerrada, CONV_PERMITE_ENTREGAS, mensaje_convocatoria
)

router = APIRouter(prefix="/evidencias", tags=["Evidencias y Archivos"])


def estado_envio(actividad: ActividadCurso, entrega, ahora: datetime = None, sin_grupo: bool = False) -> dict:
    """
    Si el postulante puede enviar ahora y por qué no. No hay entregas tardías: fuera de las fechas
    de la actividad solo se admite corregir una versión que el evaluador devolvió para corrección.
    """
    ahora = ahora or datetime.now()
    usados = entrega.numero_versiones if entrega else 0
    calificados = sum(1 for v in entrega.versiones if v.evaluacion) if entrega else 0
    restantes = max(actividad.max_reenvios - usados, 0)
    motivo = None
    if sin_grupo:
        motivo = "Esta es una actividad grupal: primero entre a un grupo (Mis cursos, sección Grupos)."
    elif entrega and entrega.estado_entrega == "APROBADO":
        motivo = "La evidencia ya fue aprobada."
    elif restantes == 0:
        motivo = f"Ya usó los {actividad.max_reenvios} intentos de esta actividad."
    elif ahora < actividad.fecha_apertura:
        motivo = f"La actividad abre el {actividad.fecha_apertura:%d/%m/%Y %H:%M}."
    elif ahora > actividad.fecha_limite and not (entrega and entrega.estado_entrega == "REQUIERE_CORRECCION"):
        motivo = f"El plazo venció el {actividad.fecha_limite:%d/%m/%Y %H:%M}. No se aceptan entregas tardías."
    return {
        "puede_enviar": motivo is None, "motivo_bloqueo": motivo, "max_intentos": actividad.max_reenvios,
        "intentos_usados": usados, "intentos_calificados": calificados, "intentos_restantes": restantes,
    }

def _datos_grupo(db: Session, actividad: ActividadCurso, asig: AsignacionCurso) -> dict:
    """Si la actividad es grupal: el grupo del postulante en ese curso (o None si todavía no tiene)."""
    if not actividad.es_grupal:
        return {"es_grupal": False, "grupo": None}
    g = grupo_de_asignacion(db, asig.id)
    return {"es_grupal": True, "grupo": None if not g else {
        "id": g.id, "nombre": g.nombre,
        "integrantes": [m.asignacion_curso.inscripcion.postulante.nombre_completo for m in g.miembros],
    }}


def _guardar_version(db: Session, asig: AsignacionCurso, actividad: ActividadCurso, ahora: datetime, es_tardia: bool,
                     archivo: dict) -> VersionEvidencia:
    """Crea o actualiza la entrega de una asignación y le agrega la nueva versión (sin confirmar la transacción)."""
    entrega = db.query(EntregaEvidencia).filter(
        EntregaEvidencia.asignacion_curso_id == asig.id, EntregaEvidencia.actividad_id == actividad.id
    ).first()
    if not entrega:
        entrega = EntregaEvidencia(
            asignacion_curso_id=asig.id, actividad_id=actividad.id, estado_entrega="ENTREGADO", numero_versiones=1
        )
        db.add(entrega)
        db.flush()
    else:
        entrega.numero_versiones += 1
        entrega.estado_entrega = "ENTREGADO"
        entrega.actualizada_en = ahora
    version = VersionEvidencia(
        entrega_id=entrega.id, numero_version=entrega.numero_versiones, es_tardia=es_tardia, fecha_entrega=ahora, **archivo
    )
    db.add(version)
    asig.inscripcion.fecha_ultimo_avance = ahora
    db.flush()
    return version


@router.get("/actividad/{actividad_id}/entrega")
def get_applicant_evidence(
    actividad_id: int, 
    inscripcion_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    inscripcion = db.query(Inscripcion).filter(Inscripcion.id == inscripcion_id).first()
    if not inscripcion:
        raise HTTPException(status_code=404, detail="Inscripción no encontrada.")

    if not verify_applicant_access(current_user, inscripcion.postulante_id, db):
        raise HTTPException(status_code=403, detail="No tiene autorización para consultar esta evidencia.")

    actividad = db.query(ActividadCurso).filter(ActividadCurso.id == actividad_id).first()
    if not actividad:
        raise HTTPException(status_code=404, detail="Actividad no encontrada.")

    # La entrega se busca en el curso al que pertenece la actividad
    asig_curso = asignacion_para_actividad(db, inscripcion, actividad)
    if not asig_curso:
        raise HTTPException(status_code=404, detail="La actividad no pertenece a los cursos asignados al postulante.")

    entrega = db.query(EntregaEvidencia).filter(
        EntregaEvidencia.asignacion_curso_id == asig_curso.id,
        EntregaEvidencia.actividad_id == actividad_id
    ).first()

    datos_grupo = _datos_grupo(db, actividad, asig_curso)
    sin_grupo = datos_grupo["es_grupal"] and datos_grupo["grupo"] is None and current_user.rol.codigo == "POSTULANTE"

    if not entrega:
        return {"estado_entrega": "PENDIENTE", "numero_versiones": 0, "versiones": [],
                **estado_envio(actividad, None, sin_grupo=sin_grupo), **datos_grupo}

    versiones = []
    for v in entrega.versiones:
        eval_data = None
        if v.evaluacion:
            eval_data = {
                "id": v.evaluacion.id,
                "puntaje_obtenido": float(v.evaluacion.puntaje_obtenido),
                "resultado": v.evaluacion.resultado,
                "observaciones": v.evaluacion.observaciones,
                "recomendaciones": v.evaluacion.recomendaciones,
                "evaluador_id": v.evaluacion.evaluador_id,
                "evaluador_nombre": v.evaluacion.evaluador.nombre_completo,
                "fecha_evaluacion": v.evaluacion.fecha_evaluacion,
                "motivo_recalificacion": v.evaluacion.motivo_recalificacion,
                "puntajes": [
                    {"criterio_id": p.criterio_id, "criterio": p.criterio.criterio, "puntaje": float(p.puntaje),
                     "puntaje_maximo": float(p.criterio.puntaje_maximo)}
                    for p in v.evaluacion.puntajes
                ],
            }
        versiones.append({
            "id": v.id,
            "numero_version": v.numero_version,
            "nombre_archivo_original": v.nombre_archivo_original,
            "tamano_bytes": v.tamano_bytes,
            "es_tardia": v.es_tardia,
            "fecha_entrega": v.fecha_entrega,
            "evaluacion": eval_data
        })

    return {
        "id": entrega.id,
        "actividad_id": actividad_id,
        "actividad_titulo": entrega.actividad.titulo,
        "estado_entrega": entrega.estado_entrega,
        "numero_versiones": entrega.numero_versiones,
        "versiones": versiones,
        **estado_envio(actividad, entrega, sin_grupo=sin_grupo),
        **datos_grupo,
    }

@router.post("/upload")
async def upload_evidence(
    actividad_id: int = Form(...),
    inscripcion_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    inscripcion = db.query(Inscripcion).filter(Inscripcion.id == inscripcion_id).first()
    if not inscripcion:
        raise HTTPException(status_code=404, detail="Inscripción no encontrada.")

    # Solo el postulante propietario o el admin pueden subir la evidencia
    if current_user.rol.codigo != "ADMIN" and current_user.id != inscripcion.postulante_id:
        raise HTTPException(status_code=403, detail="Solo el postulante autorizado puede cargar sus evidencias.")

    if inscripcion_cerrada(inscripcion):
        raise HTTPException(status_code=400, detail=f"La inscripción está cerrada ({inscripcion.estado_proceso}); ya no admite nuevas evidencias.")
    if inscripcion.convocatoria.estado not in CONV_PERMITE_ENTREGAS:
        raise HTTPException(status_code=400, detail=f"{mensaje_convocatoria(inscripcion.convocatoria)} No se pueden cargar evidencias.")

    actividad = db.query(ActividadCurso).filter(ActividadCurso.id == actividad_id).first()
    if not actividad or actividad.estado != "ACTIVO":
        raise HTTPException(status_code=404, detail="Actividad no encontrada.")

    # La evidencia se liga al curso de la actividad, no al primer curso del postulante
    asig_curso = asignacion_para_actividad(db, inscripcion, actividad)
    if not asig_curso:
        raise HTTPException(status_code=400, detail="La actividad no pertenece a los cursos asignados al postulante.")

    # Actividad grupal: la entrega la hace un integrante y le llega a todo el grupo
    grupo = grupo_de_asignacion(db, asig_curso.id) if actividad.es_grupal else None

    entrega = db.query(EntregaEvidencia).filter(
        EntregaEvidencia.asignacion_curso_id == asig_curso.id,
        EntregaEvidencia.actividad_id == actividad.id
    ).first()

    envio = estado_envio(actividad, entrega, sin_grupo=bool(actividad.es_grupal and not grupo))
    if not envio["puede_enviar"]:
        raise HTTPException(status_code=400, detail=envio["motivo_bloqueo"])

    # Validar extensión
    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    permitidas = [e.strip().lower() for e in actividad.extensiones_permitidas.split(",")]
    if ext not in permitidas:
        raise HTTPException(
            status_code=400, 
            detail=f"Formato no permitido (. {ext}). Se admiten: {actividad.extensiones_permitidas}"
        )

    # Leer contenido
    content = await file.read()
    tamano_bytes = len(content)
    max_bytes = actividad.tamano_max_mb * 1024 * 1024
    if tamano_bytes > max_bytes:
        raise HTTPException(
            status_code=400, 
            detail=f"El archivo supera el tamaño máximo permitido de {actividad.tamano_max_mb} MB."
        )

    verificar_contenido(ext, content)

    # Calcular Hash SHA-256
    sha256_hash = hashlib.sha256(content).hexdigest()

    # Guardar en almacenamiento privado seguro (solo después de pasar todas las validaciones)
    secure_filename = f"ev_{uuid.uuid4().hex[:12]}_{sha256_hash[:8]}.{ext}"
    private_path = os.path.join(settings.STORAGE_DIR, "evidencias", secure_filename)
    with open(private_path, "wb") as f:
        f.write(content)

    ahora = datetime.now()
    es_tardia = ahora > actividad.fecha_limite
    archivo = dict(
        nombre_archivo_original=file.filename, nombre_archivo_seguro=secure_filename, ruta_privada=private_path,
        tamano_bytes=tamano_bytes, mime_type=mime_seguro(ext), hash_sha256=sha256_hash,
    )

    version = _guardar_version(db, asig_curso, actividad, ahora, es_tardia, archivo)
    nueva_version_num = version.numero_version

    # En una actividad grupal la misma entrega (el mismo archivo) queda en cada compañero que todavía puede recibirla
    copias = []  # (inscripcion, version) de los compañeros
    if grupo:
        for otra in asignaciones_del_grupo(grupo):
            if otra.id == asig_curso.id:
                continue
            insc_otra = otra.inscripcion
            if inscripcion_cerrada(insc_otra) or insc_otra.convocatoria.estado not in CONV_PERMITE_ENTREGAS:
                continue
            previa = db.query(EntregaEvidencia).filter(
                EntregaEvidencia.asignacion_curso_id == otra.id, EntregaEvidencia.actividad_id == actividad.id
            ).first()
            if previa and (previa.estado_entrega == "APROBADO" or previa.numero_versiones >= actividad.max_reenvios):
                continue
            copias.append((insc_otra, _guardar_version(db, otra, actividad, ahora, es_tardia, archivo)))

    # Registrar auditoría (una por versión creada)
    def _datos_auditoria(v):
        d = {"version": v.numero_version, "archivo": file.filename, "es_tardia": es_tardia}
        if grupo:
            d["grupo"] = grupo.nombre
        return json.dumps(d, ensure_ascii=False)

    db.add(RegistroAuditoria(
        usuario_id=current_user.id, accion="UPLOAD_EVIDENCIA", entidad="VERSION_EVIDENCIA",
        entidad_id=str(version.id), datos_nuevos_json=_datos_auditoria(version)
    ))
    for _, v in copias:
        db.add(RegistroAuditoria(
            usuario_id=current_user.id, accion="UPLOAD_EVIDENCIA", entidad="VERSION_EVIDENCIA",
            entidad_id=str(v.id), datos_nuevos_json=_datos_auditoria(v)
        ))
    db.commit()

    # La entrega puede cerrar alertas de inactividad o de actividad vencida
    evaluate_applicant_risk(db, inscripcion.id)
    db.refresh(version)
    correo_evidencia_cargada(db, inscripcion, version)
    for insc_otra, v in copias:
        evaluate_applicant_risk(db, insc_otra.id)
        db.refresh(v)
        correo_evidencia_grupal(db, insc_otra, inscripcion.postulante, grupo.nombre, v)

    return {
        "mensaje": "Evidencia cargada con éxito." if not grupo else
                   f"Evidencia cargada con éxito para todo el grupo «{grupo.nombre}».",
        "version_id": version.id,
        "numero_version": nueva_version_num,
        "es_tardia": es_tardia,
        "intentos_restantes": max(actividad.max_reenvios - nueva_version_num, 0),
        "companeros_con_copia": len(copias),
    }

@router.get("/version/{version_id}/download")
def download_evidence(
    version_id: int, 
    current_user: Usuario = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    version = db.query(VersionEvidencia).filter(VersionEvidencia.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Archivo de versión no encontrado.")

    entrega = version.entrega
    asig_curso = entrega.asignacion_curso
    inscripcion = asig_curso.inscripcion

    # Verificación de alcance de seguridad (ABAC)
    if not verify_applicant_access(current_user, inscripcion.postulante_id, db):
        raise HTTPException(status_code=403, detail="No tiene autorización para descargar este documento privado.")

    if not os.path.exists(version.ruta_privada):
        raise HTTPException(status_code=404, detail="El archivo físico no se encuentra en el almacenamiento privado.")

    # Registrar auditoría de descarga
    db.add(RegistroAuditoria(
        usuario_id=current_user.id,
        accion="DESCARGA_ARCHIVO",
        entidad="VERSION_EVIDENCIA",
        entidad_id=str(version.id)
    ))
    db.commit()

    return FileResponse(
        path=version.ruta_privada,
        filename=version.nombre_archivo_original,
        media_type=mime_seguro(os.path.splitext(version.ruta_privada)[1].lstrip('.'))
    )
