from datetime import timedelta, datetime
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import (
    verify_password, get_password_hash, create_access_token, 
    get_current_user
)
from app.core.config import settings
from app.models.entities import Usuario, Rol, PerfilPostulante, RegistroAuditoria
from app.services.notification_service import send_or_queue_notification
from app.schemas.pydantic_models import LoginRequest, TokenResponse, RegisterRequest, UserOut, UserDetailOut
from app.services.validaciones import validar_password, validar_cedula
from app.services import seguridad

router = APIRouter(prefix="/auth", tags=["Autenticación"])

MAX_INTENTOS_LOGIN = 5
MINUTOS_BLOQUEO = seguridad.MINUTOS_BLOQUEO


class CambioPassword(BaseModel):
    password_actual: str
    password_nueva: str


class OlvideClave(BaseModel):
    email: str


# Para que nadie llene de avisos al administrador
MINUTOS_ENTRE_SOLICITUDES = 30      # misma cuenta: un solo aviso en este tiempo
SOLICITUDES_POR_IP = 5              # máximo de solicitudes desde una misma IP
MINUTOS_VENTANA_IP = 15

@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    correo = credentials.email.lower()
    user = db.query(Usuario).filter(Usuario.email == correo).first()
    if not user:
        seguridad.login_fallido(db, request, correo, motivo="Correo no registrado")
        raise HTTPException(status_code=401, detail="Correo electrónico o contraseña incorrectos.")

    if user.estado != "ACTIVO":
        seguridad.login_fallido(db, request, correo, user, motivo=f"Cuenta en estado {user.estado}")
        raise HTTPException(status_code=403, detail=f"La cuenta se encuentra en estado '{user.estado}'. Contacte al administrador.")

    ahora = datetime.now()
    if user.fecha_bloqueo and ahora < user.fecha_bloqueo + timedelta(minutes=MINUTOS_BLOQUEO):
        faltan = int((user.fecha_bloqueo + timedelta(minutes=MINUTOS_BLOQUEO) - ahora).total_seconds() // 60) + 1
        seguridad.login_fallido(db, request, correo, user, motivo="Intento con la cuenta bloqueada")
        raise HTTPException(
            status_code=423,
            detail=f"Cuenta bloqueada por {MAX_INTENTOS_LOGIN} intentos fallidos. Intente de nuevo en {faltan} minuto(s)."
        )

    if not verify_password(credentials.password, user.password_hash):
        user.intentos_fallidos = (user.intentos_fallidos or 0) + 1
        intento = user.intentos_fallidos
        if user.intentos_fallidos >= MAX_INTENTOS_LOGIN:
            user.intentos_fallidos = 0
            user.fecha_bloqueo = ahora
            db.commit()
            seguridad.login_fallido(db, request, correo, user, intento=intento)
            seguridad.cuenta_bloqueada(db, user, request, intento)
            raise HTTPException(
                status_code=423,
                detail=f"Contraseña incorrecta. La cuenta quedó bloqueada por {MINUTOS_BLOQUEO} minutos."
            )
        quedan = MAX_INTENTOS_LOGIN - user.intentos_fallidos
        db.commit()
        seguridad.login_fallido(db, request, correo, user, intento=intento)
        raise HTTPException(
            status_code=401,
            detail=f"Correo electrónico o contraseña incorrectos. Le quedan {quedan} intento(s) antes del bloqueo."
        )

    user.intentos_fallidos = 0
    user.fecha_bloqueo = None
    db.commit()

    # Generar JWT Token
    access_token = create_access_token(data={"sub": str(user.id), "rol": user.rol.codigo, "email": user.email})

    # Establecer Cookie HttpOnly segura
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=settings.COOKIE_SECURE or settings.FORZAR_HTTPS  # True en cuanto el sitio use HTTPS
    )

    # Auditoría: IP, navegador y aviso si entra desde un lugar que la cuenta no había usado
    seguridad.login_exitoso(db, user, request)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/register", response_model=UserOut)
def register(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if data.sitio_web:
        seguridad.registrar(db, "REGISTRO_BOT", request, None, {"correo": data.email})
        db.commit()
        raise HTTPException(status_code=400, detail="No se pudo completar el registro.")
    if not data.acepta_datos:
        raise HTTPException(status_code=400, detail="Debe aceptar la política de tratamiento de datos personales para registrarse.")
    validar_password(data.password)
    data.cedula = validar_cedula(data.cedula)
    # Validar duplicados
    if db.query(Usuario).filter(Usuario.email == data.email.lower()).first():
        raise HTTPException(status_code=400, detail="El correo electrónico ya se encuentra registrado.")
    if db.query(Usuario).filter(Usuario.cedula == data.cedula).first():
        raise HTTPException(status_code=400, detail="La cédula de identidad ya se encuentra registrada.")

    rol_postulante = db.query(Rol).filter(Rol.codigo == "POSTULANTE").first()
    if not rol_postulante:
        raise HTTPException(status_code=500, detail="Rol POSTULANTE no configurado en la base de datos.")

    nuevo_usuario = Usuario(
        email=data.email.lower(),
        password_hash=get_password_hash(data.password),
        nombre_completo=data.nombre_completo,
        cedula=data.cedula,
        telefono=data.telefono,
        rol_id=rol_postulante.id,
        estado="ACTIVO",
        acepto_datos_en=datetime.now()
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)

    # Crear perfil del postulante
    perfil = PerfilPostulante(
        usuario_id=nuevo_usuario.id,
        direccion=data.direccion,
        ciudad=data.ciudad,
        titulo_tercer_nivel=data.titulo_tercer_nivel,
        universidad_origen=data.universidad_origen
    )
    db.add(perfil)
    db.add(RegistroAuditoria(
        usuario_id=nuevo_usuario.id,
        accion="REGISTRO",
        entidad="USUARIO",
        entidad_id=str(nuevo_usuario.id)
    ))
    db.commit()

    send_or_queue_notification(
        db=db,
        destinatario=nuevo_usuario,
        tipo_evento="REGISTRO_EXITOSO",
        asunto="UIDE: Registro exitoso en APP - Maestría",
        cuerpo_html=(
            f"<p>Estimado(a) <strong>{nuevo_usuario.nombre_completo}</strong>,</p>"
            "<p>Su cuenta de postulante fue creada correctamente. "
            "Ingrese a la plataforma para inscribirse en una convocatoria de maestría.</p>"
        )
    )

    return nuevo_usuario

@router.post("/olvide-clave")
def olvide_clave(data: OlvideClave, request: Request, db: Session = Depends(get_db)):
    """
    Quien olvidó su contraseña la pide aquí. No se manda un enlace por correo: se avisa a los administradores
    (campana) y uno de ellos la restablece en Usuarios y entrega la contraseña temporal por un canal seguro.
    La respuesta es la misma exista o no el correo, para no revelar qué cuentas existen.
    """
    respuesta = {"mensaje": "Si el correo está registrado, el administrador ya recibió tu solicitud. "
                            "Te entregará una contraseña temporal por un canal seguro y deberás cambiarla al entrar."}
    correo = (data.email or "").strip().lower()
    ip = seguridad.ip_cliente(request)
    ahora = datetime.now()

    desde_ip = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == "SOLICITUD_CLAVE", RegistroAuditoria.ip_origen == ip,
        RegistroAuditoria.fecha_creacion >= ahora - timedelta(minutes=MINUTOS_VENTANA_IP),
    ).count()
    if desde_ip >= SOLICITUDES_POR_IP:
        raise HTTPException(status_code=429, detail="Hiciste varias solicitudes seguidas. Espera unos minutos e inténtalo de nuevo.")

    user = db.query(Usuario).filter(Usuario.email == correo).first()
    if not user:
        seguridad.registrar(db, "SOLICITUD_CLAVE", request, None, {"correo": correo, "existe": False})
        db.commit()
        return respuesta

    reciente = db.query(RegistroAuditoria).filter(
        RegistroAuditoria.accion == "SOLICITUD_CLAVE", RegistroAuditoria.usuario_id == user.id,
        RegistroAuditoria.fecha_creacion >= ahora - timedelta(minutes=MINUTOS_ENTRE_SOLICITUDES),
    ).first()
    seguridad.registrar(db, "SOLICITUD_CLAVE", request, user.id, {"correo": correo, "existe": True, "repetida": bool(reciente)})
    db.commit()
    if reciente:
        return respuesta

    rol = user.rol.nombre if user.rol is not None and getattr(user.rol, "nombre", None) else ""
    estado = "" if user.estado == "ACTIVO" else f" Su cuenta está en estado {user.estado}."
    seguridad._avisar_admins(
        db, "CLAVE_SOLICITUD", f"UIDE: {user.nombre_completo} pidió restablecer su contraseña",
        f"<p><strong>{user.nombre_completo}</strong> ({user.email}{', ' + rol if rol else ''}) olvidó su contraseña.{estado}</p>"
        "<p>En <strong>Usuarios</strong> use el botón de la llave para ponerle una contraseña temporal y entréguesela por un canal seguro. "
        "Deberá cambiarla al entrar.</p>",
    )
    return respuesta


@router.post("/logout")
def logout(response: Response, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    response.delete_cookie("access_token")
    db.add(RegistroAuditoria(
        usuario_id=current_user.id,
        accion="LOGOUT",
        entidad="USUARIO",
        entidad_id=str(current_user.id)
    ))
    db.commit()
    return {"message": "Sesión cerrada correctamente."}

@router.post("/cambiar-password")
def change_password(data: CambioPassword, current_user: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Solo se usa para la clave inicial: quien recibió su contraseña del administrador la cambia al
    entrar por primera vez. Después, un cambio se pide al administrador.
    """
    if not current_user.debe_cambiar_password:
        raise HTTPException(status_code=403, detail="Para cambiar su contraseña, solicítelo al administrador.")
    if not verify_password(data.password_actual, current_user.password_hash):
        raise HTTPException(status_code=400, detail="La contraseña actual no es correcta.")
    validar_password(data.password_nueva)
    if data.password_nueva == data.password_actual:
        raise HTTPException(status_code=400, detail="La nueva contraseña debe ser distinta de la actual.")
    current_user.password_hash = get_password_hash(data.password_nueva)
    current_user.debe_cambiar_password = False
    db.add(RegistroAuditoria(usuario_id=current_user.id, accion="CAMBIO_PASSWORD_INICIAL", entidad="USUARIO", entidad_id=str(current_user.id)))
    db.commit()
    return {"mensaje": "Contraseña actualizada."}


@router.get("/me", response_model=UserDetailOut)
def get_me(current_user: Usuario = Depends(get_current_user)):
    return current_user
