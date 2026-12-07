"""
Seguridad y auditoría (solo administrador).

- /auditoria/seguridad: lo que hay que mirar (cuentas bloqueadas, IPs sospechosas, accesos denegados,
  inicios de sesión desde un lugar nuevo) y la lista de eventos de seguridad.
- /auditoria/cambios: cambios de usuarios, permisos, contraseñas y parámetros, con el antes y el después.
- /auditoria: bitácora completa con filtros, para cuando se necesita evidencia de una auditoría.
"""
from datetime import date, datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import Usuario, RegistroAuditoria
from app.services import seguridad

router = APIRouter(prefix="/auditoria", tags=["Seguridad y auditoría"])


@router.get("/seguridad")
def panel_seguridad(
    dias: int = Query(7, ge=1, le=90),
    current_user: Usuario = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return seguridad.panel_seguridad(db, dias)


@router.get("/cambios")
def cambios_sensibles(
    dias: int = Query(30, ge=1, le=365),
    current_user: Usuario = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return seguridad.cambios_sensibles(db, dias)


@router.get("")
def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    accion: Optional[str] = None,
    usuario: Optional[str] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    current_user: Usuario = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    q = db.query(RegistroAuditoria)
    if accion:
        q = q.filter(RegistroAuditoria.accion == accion.upper())
    if usuario:
        patron = f"%{usuario.strip()}%"
        q = q.outerjoin(Usuario, RegistroAuditoria.usuario_id == Usuario.id).filter(
            or_(Usuario.nombre_completo.ilike(patron), Usuario.email.ilike(patron))
        )
    if desde:
        q = q.filter(RegistroAuditoria.fecha_creacion >= datetime.combine(desde, datetime.min.time()))
    if hasta:
        q = q.filter(RegistroAuditoria.fecha_creacion < datetime.combine(hasta + timedelta(days=1), datetime.min.time()))
    total = q.count()
    filas = q.order_by(RegistroAuditoria.fecha_creacion.desc(), RegistroAuditoria.id.desc()).offset(offset).limit(limit).all()
    acciones = [a for (a,) in db.query(RegistroAuditoria.accion).distinct().order_by(RegistroAuditoria.accion).all()]
    return {
        "total": total,
        "acciones": [{"codigo": a, "nombre": seguridad.etiqueta(a)} for a in acciones],
        "registros": [{
            "id": r.id,
            "fecha_creacion": r.fecha_creacion,
            "usuario_nombre": r.usuario.nombre_completo if r.usuario else "Sistema / sin sesión",
            "accion": r.accion,
            "accion_nombre": seguridad.etiqueta(r.accion),
            "entidad": r.entidad,
            "entidad_id": r.entidad_id,
            "ip_origen": r.ip_origen,
        } for r in filas],
    }
