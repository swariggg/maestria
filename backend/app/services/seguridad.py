"""
Eventos de seguridad que revisa el administrador.

Qué se registra (además de la bitácora general):
- LOGIN_FALLIDO: contraseña equivocada, correo que no existe o cuenta desactivada.
- BLOQUEO_CUENTA: la cuenta llegó al máximo de intentos y quedó bloqueada unos minutos.
- ACCESO_NUEVO_LUGAR: alguien entró a una cuenta desde una ciudad, red y navegador que esa cuenta nunca había usado.
- ACCESO_DENEGADO: alguien con sesión pidió datos o acciones que su rol no permite (la app nunca
  muestra esos botones, así que casi siempre es alguien probando la API a mano).
- ATAQUE_POSIBLE: muchos intentos fallidos desde una misma IP o contra varias cuentas.

La ciudad sale de la IP solo si se configura una base GeoLite2 (GEOIP_DB_PATH en .env). Sin ella,
"lugar nuevo" se decide por IP y navegador. En la red local siempre dice "Red local".
"""
import ipaddress
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import RegistroAuditoria, Usuario, Rol

LOGIN = "LOGIN"
LOGIN_FALLIDO = "LOGIN_FALLIDO"
BLOQUEO = "BLOQUEO_CUENTA"
ACCESO_NUEVO = "ACCESO_NUEVO_LUGAR"
ACCESO_DENEGADO = "ACCESO_DENEGADO"
ATAQUE = "ATAQUE_POSIBLE"
EVENTOS_SEGURIDAD = [LOGIN_FALLIDO, BLOQUEO, ACCESO_NUEVO, ACCESO_DENEGADO, ATAQUE]

# Cambios hechos por el administrador o que tocan contraseñas y permisos
CAMBIOS_SENSIBLES = [
    "CREAR_USUARIO", "ACTUALIZAR_USUARIO", "CAMBIAR_ESTADO_USUARIO", "RESTABLECER_CONTRASENA",
    "ASIGNAR_PROGRAMAS", "ACTUALIZAR_CONFIGURACION", "DESBLOQUEAR_CUENTA", "CAMBIO_PASSWORD_INICIAL",
]

# Umbrales (últimas 24 horas)
FALLOS_MISMA_IP = 10        # intentos fallidos desde una misma IP
CUENTAS_MISMA_IP = 3        # cuentas distintas probadas desde una misma IP
DENEGADOS_POR_USUARIO = 3   # accesos denegados de un mismo usuario
MINUTOS_BLOQUEO = 15        # igual que en auth.py

ETIQUETAS = {
    "LOGIN": "Inicio de sesión", "LOGOUT": "Cierre de sesión", "LOGIN_FALLIDO": "Inicio de sesión fallido",
    "BLOQUEO_CUENTA": "Cuenta bloqueada", "ACCESO_NUEVO_LUGAR": "Acceso desde un lugar nuevo",
    "ACCESO_DENEGADO": "Acceso denegado", "ATAQUE_POSIBLE": "Posible ataque de contraseñas",
    "DESBLOQUEAR_CUENTA": "Cuenta desbloqueada", "REGISTRO": "Registro de postulante",
    "CREAR_USUARIO": "Usuario creado", "ACTUALIZAR_USUARIO": "Usuario editado",
    "CAMBIAR_ESTADO_USUARIO": "Cuenta activada o desactivada", "RESTABLECER_CONTRASENA": "Contraseña restablecida",
    "ASIGNAR_PROGRAMAS": "Programas asignados", "ACTUALIZAR_CONFIGURACION": "Parámetros cambiados",
    "CAMBIO_PASSWORD_INICIAL": "Cambio de contraseña inicial",
    "SOLICITUD_CLAVE": "Pidió restablecer su contraseña",
}


def etiqueta(accion: str) -> str:
    return ETIQUETAS.get(accion) or (accion or "").replace("_", " ").capitalize()


# ---------- Datos del equipo que se conecta ----------

def ip_cliente(request) -> Optional[str]:
    """IP de quien hace la petición. Detrás de un proxy, arranque el servidor con --proxy-headers."""
    return request.client.host if request is not None and request.client else None


def navegador(user_agent: str) -> str:
    ua = user_agent or ""
    if not ua:
        return "Desconocido"
    if "Edg/" in ua:
        nav = "Edge"
    elif "OPR/" in ua or "Opera" in ua:
        nav = "Opera"
    elif "Firefox/" in ua:
        nav = "Firefox"
    elif "Chrome/" in ua:
        nav = "Chrome"
    elif "Safari/" in ua:
        nav = "Safari"
    elif re.search(r"python|curl|httpx|postman|insomnia", ua, re.I):
        nav = "Programa (no navegador)"
    else:
        nav = "Otro navegador"
    if "Windows" in ua:
        so = "Windows"
    elif "Android" in ua:
        so = "Android"
    elif "iPhone" in ua or "iPad" in ua:
        so = "iOS"
    elif "Mac OS" in ua:
        so = "Mac"
    elif "Linux" in ua:
        so = "Linux"
    else:
        return nav
    return f"{nav} en {so}"


_lector = None


def _lector_geoip():
    global _lector
    if _lector is None:
        _lector = False
        ruta = getattr(settings, "GEOIP_DB_PATH", "") or ""
        if ruta and os.path.exists(ruta):
            try:
                import geoip2.database  # opcional: uv pip install geoip2
                _lector = geoip2.database.Reader(ruta)
            except Exception:
                _lector = False
    return _lector or None


def ubicacion(ip: Optional[str]) -> Optional[str]:
    if not ip:
        return None
    try:
        direccion = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if direccion.is_private or direccion.is_loopback:
        return "Red local"
    lector = _lector_geoip()
    if not lector:
        return None
    try:
        r = lector.city(ip)
        return ", ".join(p for p in (r.city.name, r.country.name) if p) or None
    except Exception:
        return None


def _datos(registro: RegistroAuditoria) -> dict:
    try:
        return json.loads(registro.datos_nuevos_json or "{}") or {}
    except (ValueError, TypeError):
        return {}


# ---------- Registro de eventos ----------

def registrar(db: Session, accion: str, request=None, usuario_id: int = None, detalle: dict = None,
              entidad: str = "USUARIO", entidad_id: str = None) -> RegistroAuditoria:
    """Agrega el evento a la bitácora con IP, navegador y ubicación. No hace commit."""
    datos = dict(detalle or {})
    ip = ip_cliente(request)
    if request is not None:
        datos.setdefault("navegador", navegador(request.headers.get("user-agent", "")))
        lugar = ubicacion(ip)
        if lugar:
            datos.setdefault("ubicacion", lugar)
    registro = RegistroAuditoria(
        usuario_id=usuario_id, accion=accion, entidad=entidad,
        entidad_id=entidad_id if entidad_id is not None else (str(usuario_id) if usuario_id else None),
        datos_nuevos_json=json.dumps(datos, ensure_ascii=False, default=str) if datos else None,
        ip_origen=ip, fecha_creacion=datetime.now(),
    )
    db.add(registro)
    return registro


def _administradores(db: Session):
    return db.query(Usuario).join(Rol).filter(Rol.codigo == "ADMIN", Usuario.estado == "ACTIVO").all()


def _avisar_admins(db: Session, tipo: str, asunto: str, cuerpo: str):
    from app.services.notification_service import send_or_queue_notification
    for admin in _administradores(db):
        send_or_queue_notification(db, admin, tipo, asunto, cuerpo)


def es_lugar_nuevo(db: Session, usuario_id: int, ip: Optional[str], nav: str, lugar: Optional[str]) -> bool:
    """
    Compara con los inicios de sesión de los últimos 180 días. El primer inicio de sesión nunca cuenta
    como nuevo. Con ciudad conocida, basta una ciudad distinta; sin ciudad, deben cambiar la IP y el navegador.
    """
    previos = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == LOGIN,
        RegistroAuditoria.usuario_id == usuario_id,
        RegistroAuditoria.fecha_creacion >= datetime.now() - timedelta(days=180),
    ).order_by(RegistroAuditoria.fecha_creacion.desc()).limit(200).all()
    if not previos:
        return False
    if lugar and lugar != "Red local":
        conocidos = {_datos(p).get("ubicacion") for p in previos} - {None, "Red local"}
        if conocidos:
            return lugar not in conocidos
    ips = {p.ip_origen for p in previos}
    navegadores = {_datos(p).get("navegador") for p in previos}
    return ip not in ips and nav not in navegadores


def login_exitoso(db: Session, user: Usuario, request):
    ip = ip_cliente(request)
    nav = navegador(request.headers.get("user-agent", "") if request is not None else "")
    lugar = ubicacion(ip)
    nuevo = es_lugar_nuevo(db, user.id, ip, nav, lugar)
    registrar(db, LOGIN, request, user.id)
    if nuevo:
        registrar(db, ACCESO_NUEVO, request, user.id)
        db.commit()
        from app.services.notification_service import send_or_queue_notification
        donde = ", ".join(x for x in (lugar, nav, f"IP {ip}" if ip else None) if x)
        send_or_queue_notification(
            db, user, "CUENTA_ACCESO_NUEVO", "UIDE: Nuevo inicio de sesión en su cuenta",
            f"<p>Se inició sesión en su cuenta desde un lugar que no había usado antes ({donde}).</p>"
            "<p>Si fue usted, no tiene que hacer nada. Si no fue usted, pida al administrador que cambie su contraseña.</p>",
        )
    else:
        db.commit()


def login_fallido(db: Session, request, correo: str, user: Usuario = None, motivo: str = "Contraseña incorrecta",
                  intento: int = None):
    detalle = {"correo": correo, "motivo": motivo}
    if intento:
        detalle["intento"] = intento
    registrar(db, LOGIN_FALLIDO, request, user.id if user else None, detalle)
    db.commit()
    _revisar_ip(db, ip_cliente(request))


def cuenta_bloqueada(db: Session, user: Usuario, request, intentos: int):
    registrar(db, BLOQUEO, request, user.id, {"correo": user.email, "intentos": intentos, "minutos": MINUTOS_BLOQUEO})
    db.commit()
    _avisar_admins(
        db, "SEGURIDAD_CUENTA_BLOQUEADA", f"UIDE: Cuenta bloqueada ({user.nombre_completo})",
        f"<p>La cuenta de <strong>{user.nombre_completo}</strong> ({user.email}) se bloqueó por {intentos} intentos "
        f"fallidos seguidos desde la IP {ip_cliente(request) or 'desconocida'}. Se desbloquea sola en {MINUTOS_BLOQUEO} minutos "
        "o puede desbloquearla en Seguridad.</p>",
    )


def _revisar_ip(db: Session, ip: Optional[str]):
    """Si una IP acumula muchos fallos o prueba varias cuentas, avisa una vez al día a los administradores."""
    if not ip:
        return
    desde = datetime.now() - timedelta(hours=24)
    fallos = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == LOGIN_FALLIDO, RegistroAuditoria.ip_origen == ip,
        RegistroAuditoria.fecha_creacion >= desde,
    ).all()
    cuentas = {(_datos(f).get("correo") or "").lower() for f in fallos} - {""}
    if len(fallos) < FALLOS_MISMA_IP and len(cuentas) < CUENTAS_MISMA_IP:
        return
    ya_avisado = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == ATAQUE, RegistroAuditoria.ip_origen == ip,
        RegistroAuditoria.fecha_creacion >= desde,
    ).first()
    if ya_avisado:
        return
    db.add(RegistroAuditoria(
        accion=ATAQUE, entidad="IP", entidad_id=ip[:50], ip_origen=ip, fecha_creacion=datetime.now(),
        datos_nuevos_json=json.dumps({"intentos": len(fallos), "cuentas": sorted(cuentas)[:20]}, ensure_ascii=False),
    ))
    db.commit()
    _avisar_admins(
        db, "SEGURIDAD_ATAQUE_POSIBLE", "UIDE: Muchos intentos fallidos desde una misma IP",
        f"<p>Desde la IP <strong>{ip}</strong> hubo {len(fallos)} intentos fallidos de inicio de sesión "
        f"contra {len(cuentas)} cuenta(s) en las últimas 24 horas. Revise la sección Seguridad.</p>",
    )


# Respuestas 403 que no son intentos de entrar donde no corresponde
_DENEGADOS_IGNORADOS = ("Debe cambiar su contraseña inicial", "Para cambiar su contraseña")


def acceso_denegado(request, detalle: str):
    """Se llama desde el manejador de errores 403 de main.py. Nunca debe romper la respuesta."""
    if any(str(detalle or "").startswith(t) for t in _DENEGADOS_IGNORADOS):
        return
    from app.core.database import SessionLocal
    from app.core.security import decode_access_token
    token = None
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth[7:]
    elif request.cookies.get("access_token"):
        token = request.cookies["access_token"].removeprefix("Bearer ")
    payload = decode_access_token(token) if token else None
    usuario_id = int(payload["sub"]) if payload and str(payload.get("sub", "")).isdigit() else None
    db = SessionLocal()
    try:
        registrar(db, ACCESO_DENEGADO, request, usuario_id,
                  {"ruta": f"{request.method} {request.url.path}", "motivo": str(detalle or "")[:300]},
                  entidad="RUTA", entidad_id=request.url.path[:50])
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


# ---------- Panel del administrador ----------

def _evento_out(r: RegistroAuditoria) -> dict:
    d = _datos(r)
    return {
        "id": r.id,
        "fecha": r.fecha_creacion,
        "accion": r.accion,
        "tipo": etiqueta(r.accion),
        "usuario_id": r.usuario_id,
        "usuario": r.usuario.nombre_completo if r.usuario else None,
        "correo": d.get("correo") or (r.usuario.email if r.usuario else None),
        "ip": r.ip_origen,
        "navegador": d.get("navegador"),
        "ubicacion": d.get("ubicacion"),
        "detalle": _detalle(r.accion, d),
    }


def _detalle(accion: str, d: dict) -> str:
    if accion == LOGIN_FALLIDO:
        txt = d.get("motivo") or "Contraseña incorrecta"
        return f"{txt} (intento {d['intento']} de 5)" if d.get("intento") else txt
    if accion == BLOQUEO:
        return f"{d.get('intentos', 5)} intentos fallidos; bloqueada {d.get('minutos', MINUTOS_BLOQUEO)} minutos"
    if accion == ACCESO_DENEGADO:
        return f"{d.get('ruta', '')}: {d.get('motivo', '')}".strip(": ")
    if accion == ATAQUE:
        return f"{d.get('intentos', 0)} intentos contra {len(d.get('cuentas', []))} cuenta(s)"
    if accion == ACCESO_NUEVO:
        return "Ciudad, red o navegador que la cuenta no había usado"
    return ""


def panel_seguridad(db: Session, dias: int = 7) -> dict:
    ahora = datetime.now()
    desde = ahora - timedelta(days=dias)
    hace_24h = ahora - timedelta(hours=24)

    eventos = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion.in_(EVENTOS_SEGURIDAD),
        RegistroAuditoria.fecha_creacion >= desde,
    ).order_by(RegistroAuditoria.fecha_creacion.desc()).limit(500).all()

    def contar(acciones, desde_):
        return db.query(RegistroAuditoria).filter(
            RegistroAuditoria.accion.in_(acciones), RegistroAuditoria.fecha_creacion >= desde_
        ).count()

    resumen = {
        "inicios_sesion": contar([LOGIN], desde),
        "intentos_fallidos": contar([LOGIN_FALLIDO], desde),
        "cuentas_bloqueadas": contar([BLOQUEO], desde),
        "accesos_nuevos": contar([ACCESO_NUEVO], desde),
        "accesos_denegados": contar([ACCESO_DENEGADO], desde),
        "cambios_sensibles": contar(CAMBIOS_SENSIBLES, desde),
    }

    atencion = []

    # 1. Cuentas bloqueadas ahora mismo
    bloqueadas = db.query(Usuario).filter(
        (Usuario.estado == "BLOQUEADO") | (Usuario.fecha_bloqueo >= ahora - timedelta(minutes=MINUTOS_BLOQUEO))
    ).all()
    for u in bloqueadas:
        if u.estado == "BLOQUEADO":
            cuando = "Bloqueada por el administrador; no se desbloquea sola."
        else:
            hasta = u.fecha_bloqueo + timedelta(minutes=MINUTOS_BLOQUEO)
            cuando = f"Por intentos fallidos. Se desbloquea sola a las {hasta:%H:%M}."
        atencion.append({"nivel": "ALTO", "tipo": "CUENTA_BLOQUEADA", "titulo": f"Cuenta bloqueada: {u.nombre_completo}",
                         "detalle": f"{u.email}. {cuando}", "usuario_id": u.id, "puede_desbloquear": True})

    # 2. IPs con muchos fallos o que prueban varias cuentas
    por_ip = defaultdict(list)
    for f in db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == LOGIN_FALLIDO, RegistroAuditoria.fecha_creacion >= hace_24h
    ).all():
        por_ip[f.ip_origen or "desconocida"].append(f)
    for ip, fallos in por_ip.items():
        cuentas = {(_datos(f).get("correo") or "").lower() for f in fallos} - {""}
        inexistentes = sum(1 for f in fallos if f.usuario_id is None)
        if len(fallos) >= FALLOS_MISMA_IP or len(cuentas) >= CUENTAS_MISMA_IP:
            extra = f", {inexistentes} con correos que no existen" if inexistentes else ""
            atencion.append({"nivel": "ALTO", "tipo": "IP_SOSPECHOSA", "titulo": f"Muchos intentos fallidos desde la IP {ip}",
                             "detalle": f"{len(fallos)} intentos contra {len(cuentas)} cuenta(s) en las últimas 24 horas{extra}."})

    # 3. Usuarios que intentan entrar donde su rol no permite
    por_usuario = defaultdict(list)
    for d in db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == ACCESO_DENEGADO, RegistroAuditoria.fecha_creacion >= hace_24h,
        RegistroAuditoria.usuario_id.isnot(None),
    ).all():
        por_usuario[d.usuario_id].append(d)
    for uid, denegados in por_usuario.items():
        if len(denegados) >= DENEGADOS_POR_USUARIO:
            u = denegados[0].usuario
            rutas = sorted({_datos(d).get("ruta", "") for d in denegados})[:3]
            atencion.append({"nivel": "MEDIO", "tipo": "ACCESOS_DENEGADOS",
                             "titulo": f"{u.nombre_completo if u else 'Usuario'} intentó entrar a datos que no le corresponden",
                             "detalle": f"{len(denegados)} veces en las últimas 24 horas. Ej.: {'; '.join(rutas)}", "usuario_id": uid})

    # 4. Inicios de sesión desde un lugar nuevo (últimos 7 días)
    for e in [x for x in eventos if x.accion == ACCESO_NUEVO and x.fecha_creacion >= ahora - timedelta(days=7)][:10]:
        d = _datos(e)
        donde = ", ".join(x for x in (d.get("ubicacion"), d.get("navegador"), f"IP {e.ip_origen}" if e.ip_origen else None) if x)
        atencion.append({"nivel": "MEDIO", "tipo": "LUGAR_NUEVO",
                         "titulo": f"Inicio de sesión desde un lugar nuevo: {e.usuario.nombre_completo if e.usuario else 'Usuario'}",
                         "detalle": f"{e.fecha_creacion:%d/%m/%Y %H:%M} · {donde}", "usuario_id": e.usuario_id})

    return {"dias": dias, "resumen": resumen, "atencion": atencion, "eventos": [_evento_out(e) for e in eventos]}


def cambios_sensibles(db: Session, dias: int = 30) -> list:
    desde = datetime.now() - timedelta(days=dias)
    filas = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion.in_(CAMBIOS_SENSIBLES), RegistroAuditoria.fecha_creacion >= desde,
    ).order_by(RegistroAuditoria.fecha_creacion.desc()).limit(300).all()
    ids = {int(r.entidad_id) for r in filas if r.entidad == "USUARIO" and (r.entidad_id or "").isdigit()}
    nombres = {u.id: u.nombre_completo for u in db.query(Usuario).filter(Usuario.id.in_(ids)).all()} if ids else {}
    salida = []
    for r in filas:
        def cargar(t):
            try:
                return json.loads(t) if t else None
            except (ValueError, TypeError):
                return None
        objetivo = None
        if r.entidad == "USUARIO" and (r.entidad_id or "").isdigit():
            objetivo = nombres.get(int(r.entidad_id))
        elif r.entidad_id:
            objetivo = r.entidad_id
        salida.append({
            "id": r.id, "fecha": r.fecha_creacion, "accion": r.accion, "tipo": etiqueta(r.accion),
            "responsable": r.usuario.nombre_completo if r.usuario else "Sistema",
            "sobre": objetivo, "antes": cargar(r.datos_anteriores_json), "despues": cargar(r.datos_nuevos_json),
            "ip": r.ip_origen,
        })
    return salida
