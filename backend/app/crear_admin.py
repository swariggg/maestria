"""
Crea el primer administrador de una base sin datos de prueba (por ejemplo, la de un servidor).

Con Docker:   docker compose exec backend python -m app.crear_admin
Sin Docker:   python -m app.crear_admin      (desde la carpeta backend)

Pide el correo, el nombre, la cédula y la contraseña. La contraseña no se muestra al escribirla
ni se guarda en ningún archivo: solo queda su versión cifrada en la base.
"""
import getpass
import sys
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.entities import Usuario, Rol, RegistroAuditoria
from app.services.validaciones import validar_password, validar_cedula


def crear_admin(db: Session, email: str, nombre: str, cedula: str, password: str) -> Usuario:
    """Crea la cuenta de administrador. Lanza ValueError con un mensaje claro si algo no sirve."""
    email = (email or "").strip().lower()
    nombre = (nombre or "").strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Escriba un correo válido.")
    if len(nombre) < 3:
        raise ValueError("Escriba el nombre completo.")
    try:
        cedula = validar_cedula(cedula)
        validar_password(password)
    except HTTPException as e:
        raise ValueError(e.detail)
    rol = db.query(Rol).filter(Rol.codigo == "ADMIN").first()
    if not rol:
        raise ValueError("Falta el rol ADMIN: la base todavía no tiene los datos iniciales (revise que docker-init terminó).")
    if db.query(Usuario).filter(Usuario.email == email).first():
        raise ValueError("Ya existe un usuario con ese correo.")
    if db.query(Usuario).filter(Usuario.cedula == cedula).first():
        raise ValueError("Ya existe un usuario con esa cédula.")

    admin = Usuario(email=email, password_hash=get_password_hash(password), nombre_completo=nombre,
                    cedula=cedula, rol_id=rol.id, estado="ACTIVO", debe_cambiar_password=False)
    db.add(admin)
    db.flush()
    db.add(RegistroAuditoria(usuario_id=admin.id, accion="CREAR_USUARIO", entidad="USUARIO", entidad_id=str(admin.id),
                             datos_nuevos_json='{"rol": "ADMIN", "origen": "crear_admin"}', fecha_creacion=datetime.now()))
    db.commit()
    db.refresh(admin)
    return admin


def main() -> int:
    from app.core.database import SessionLocal
    print("Crear el primer administrador de la APP Maestría\n")
    email = input("Correo: ")
    nombre = input("Nombre completo: ")
    cedula = input("Cédula (10 dígitos): ")
    clave = getpass.getpass("Contraseña (mínimo 8, con letras y números): ")
    if clave != getpass.getpass("Repita la contraseña: "):
        print("\nLas contraseñas no coinciden.")
        return 1
    db = SessionLocal()
    try:
        admin = crear_admin(db, email, nombre, cedula, clave)
    except ValueError as e:
        print(f"\nNo se creó el administrador: {e}")
        return 1
    finally:
        db.close()
    print(f"\nListo. {admin.nombre_completo} ya puede iniciar sesión con {admin.email}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
