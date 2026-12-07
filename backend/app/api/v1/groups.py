"""
Grupos de cada curso para las actividades grupales.

Los postulantes crean un grupo o entran a uno (por ejemplo de 3 personas, parámetro INTEGRANTES_POR_GRUPO).
Cuando el tutor pone una actividad grupal, la entrega la hace cualquier integrante y la nota es para todo el grupo.
Cuando un grupo ya entregó una actividad grupal, sus integrantes quedan fijos, para que la nota no cambie de dueños.
"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, cursos_visibles
from app.models.entities import (
    Usuario, CursoPreparatorio, AsignacionCurso, GrupoCurso, MiembroGrupo, ActividadCurso, EntregaEvidencia,
    RegistroAuditoria,
)
from app.services import parametros
from app.services.progress_service import inscripcion_cerrada, CONV_PERMITE_ENTREGAS, mensaje_convocatoria

router = APIRouter(prefix="/grupos", tags=["Grupos de curso"])


class GrupoNuevo(BaseModel):
    nombre: str = Field(min_length=3, max_length=60)


# ---------- Consultas que usan también las evidencias ----------

def grupo_de_asignacion(db: Session, asignacion_id: int) -> Optional[GrupoCurso]:
    miembro = db.query(MiembroGrupo).filter(MiembroGrupo.asignacion_curso_id == asignacion_id).first()
    return miembro.grupo if miembro else None


def asignaciones_del_grupo(grupo: GrupoCurso) -> list:
    return [m.asignacion_curso for m in grupo.miembros]


def grupo_bloqueado(db: Session, grupo: GrupoCurso) -> bool:
    """Un grupo que ya entregó una actividad grupal no puede cambiar de integrantes."""
    ids = [m.asignacion_curso_id for m in grupo.miembros]
    if not ids:
        return False
    return db.query(EntregaEvidencia.id).join(ActividadCurso, ActividadCurso.id == EntregaEvidencia.actividad_id).filter(
        EntregaEvidencia.asignacion_curso_id.in_(ids), ActividadCurso.es_grupal == True  # noqa: E712
    ).first() is not None


def _auditar(db: Session, user: Usuario, accion: str, grupo: GrupoCurso, extra: dict = None):
    import json
    db.add(RegistroAuditoria(
        usuario_id=user.id, accion=accion, entidad="GRUPO_CURSO", entidad_id=str(grupo.id),
        datos_nuevos_json=json.dumps({"grupo": grupo.nombre, "curso_id": grupo.curso_id, **(extra or {})}, ensure_ascii=False),
        fecha_creacion=datetime.now(),
    ))


# ---------- Utilidades de esta ruta ----------

def _curso_visible(db: Session, user: Usuario, curso_id: int) -> CursoPreparatorio:
    curso = cursos_visibles(user, db).filter(CursoPreparatorio.id == curso_id).first()
    if not curso:
        raise HTTPException(status_code=404, detail="Curso no encontrado.")
    return curso


def _mi_asignacion(db: Session, user: Usuario, curso_id: int) -> AsignacionCurso:
    if user.rol.codigo != "POSTULANTE":
        raise HTTPException(status_code=403, detail="Solo los postulantes forman parte de los grupos.")
    from app.models.entities import Inscripcion
    asig = db.query(AsignacionCurso).join(Inscripcion, Inscripcion.id == AsignacionCurso.inscripcion_id).filter(
        Inscripcion.postulante_id == user.id, AsignacionCurso.curso_id == curso_id
    ).first()
    if not asig:
        raise HTTPException(status_code=403, detail="No tiene asignado este curso.")
    return asig


def _puede_cambiar(asig: AsignacionCurso) -> Optional[str]:
    """None si puede crear o cambiar de grupo; si no, el motivo."""
    insc = asig.inscripcion
    if inscripcion_cerrada(insc):
        return f"Su inscripción está cerrada ({insc.estado_proceso})."
    if insc.convocatoria.estado not in CONV_PERMITE_ENTREGAS:
        return mensaje_convocatoria(insc.convocatoria)
    return None


def _grupo_out(db: Session, g: GrupoCurso, tamano: int, mi_asig_id: Optional[int]) -> dict:
    return {
        "id": g.id, "nombre": g.nombre, "cupos_libres": max(tamano - len(g.miembros), 0),
        "lleno": len(g.miembros) >= tamano, "bloqueado": grupo_bloqueado(db, g),
        "es_mio": mi_asig_id is not None and any(m.asignacion_curso_id == mi_asig_id for m in g.miembros),
        "integrantes": [
            {"nombre": m.asignacion_curso.inscripcion.postulante.nombre_completo,
             "soy_yo": m.asignacion_curso_id == mi_asig_id}
            for m in g.miembros
        ],
    }


# ---------- Rutas ----------

@router.get("/curso/{curso_id}")
def grupos_del_curso(curso_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    curso = _curso_visible(db, current_user, curso_id)
    tamano = parametros.get_int(db, "INTEGRANTES_POR_GRUPO")
    mi_asig = None
    if current_user.rol.codigo == "POSTULANTE":
        mi_asig = _mi_asignacion(db, current_user, curso_id)
    grupos = db.query(GrupoCurso).filter(GrupoCurso.curso_id == curso.id).order_by(GrupoCurso.nombre.asc()).all()
    salida = [_grupo_out(db, g, tamano, mi_asig.id if mi_asig else None) for g in grupos]
    con_grupo = {m.asignacion_curso_id for g in grupos for m in g.miembros}
    sin_grupo = [
        a.inscripcion.postulante.nombre_completo
        for a in db.query(AsignacionCurso).filter(AsignacionCurso.curso_id == curso.id).all()
        if a.id not in con_grupo and not inscripcion_cerrada(a.inscripcion)
    ]
    mi_grupo = next((g for g in salida if g["es_mio"]), None)
    return {
        "curso_id": curso.id, "integrantes_por_grupo": tamano,
        "actividades_grupales": db.query(ActividadCurso).filter(
            ActividadCurso.curso_id == curso.id, ActividadCurso.es_grupal == True, ActividadCurso.estado == "ACTIVO"  # noqa: E712
        ).count(),
        "grupos": salida,
        "mi_grupo_id": mi_grupo["id"] if mi_grupo else None,
        "motivo_bloqueo": _puede_cambiar(mi_asig) if mi_asig else None,
        "sin_grupo": sin_grupo if current_user.rol.codigo != "POSTULANTE" else len(sin_grupo),
    }


@router.post("/curso/{curso_id}")
def crear_grupo(curso_id: int, data: GrupoNuevo, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    _curso_visible(db, current_user, curso_id)
    asig = _mi_asignacion(db, current_user, curso_id)
    motivo = _puede_cambiar(asig)
    if motivo:
        raise HTTPException(status_code=400, detail=motivo)
    if grupo_de_asignacion(db, asig.id):
        raise HTTPException(status_code=400, detail="Ya está en un grupo de este curso. Salga primero para crear otro.")
    nombre = " ".join(data.nombre.split())
    if any(g.nombre.lower() == nombre.lower() for g in db.query(GrupoCurso).filter(GrupoCurso.curso_id == curso_id).all()):
        raise HTTPException(status_code=400, detail="Ya hay un grupo con ese nombre en este curso.")
    grupo = GrupoCurso(curso_id=curso_id, nombre=nombre)
    db.add(grupo)
    db.flush()
    db.add(MiembroGrupo(grupo_id=grupo.id, asignacion_curso_id=asig.id))
    _auditar(db, current_user, "CREAR_GRUPO", grupo)
    db.commit()
    return {"mensaje": f"Creó el grupo «{nombre}» y entró en él.", "grupo_id": grupo.id}


@router.post("/{grupo_id}/unirse")
def unirse(grupo_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    grupo = db.get(GrupoCurso, grupo_id)
    if not grupo:
        raise HTTPException(status_code=404, detail="Grupo no encontrado.")
    _curso_visible(db, current_user, grupo.curso_id)
    asig = _mi_asignacion(db, current_user, grupo.curso_id)
    motivo = _puede_cambiar(asig)
    if motivo:
        raise HTTPException(status_code=400, detail=motivo)
    if grupo_de_asignacion(db, asig.id):
        raise HTTPException(status_code=400, detail="Ya está en un grupo de este curso. Salga primero para cambiar.")
    tamano = parametros.get_int(db, "INTEGRANTES_POR_GRUPO")
    if len(grupo.miembros) >= tamano:
        raise HTTPException(status_code=400, detail=f"El grupo ya está completo ({tamano} integrantes).")
    if grupo_bloqueado(db, grupo):
        raise HTTPException(status_code=400, detail="Este grupo ya entregó una actividad grupal; ya no admite nuevos integrantes.")
    db.add(MiembroGrupo(grupo_id=grupo.id, asignacion_curso_id=asig.id))
    _auditar(db, current_user, "UNIRSE_GRUPO", grupo)
    db.commit()
    return {"mensaje": f"Entró al grupo «{grupo.nombre}»."}


@router.post("/{grupo_id}/salir")
def salir(grupo_id: int, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    grupo = db.get(GrupoCurso, grupo_id)
    if not grupo:
        raise HTTPException(status_code=404, detail="Grupo no encontrado.")
    _curso_visible(db, current_user, grupo.curso_id)
    asig = _mi_asignacion(db, current_user, grupo.curso_id)
    miembro = next((m for m in grupo.miembros if m.asignacion_curso_id == asig.id), None)
    if not miembro:
        raise HTTPException(status_code=400, detail="No está en este grupo.")
    if grupo_bloqueado(db, grupo):
        raise HTTPException(status_code=400, detail="Su grupo ya entregó una actividad grupal; ya no puede salir. Hable con su tutor si hay un problema.")
    nombre = grupo.nombre
    db.delete(miembro)
    db.flush()
    db.refresh(grupo)
    _auditar(db, current_user, "SALIR_GRUPO", grupo)
    if not grupo.miembros:
        db.delete(grupo)  # un grupo sin integrantes desaparece
    db.commit()
    return {"mensaje": f"Salió del grupo «{nombre}»."}
