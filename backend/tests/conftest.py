"""
Preparación de las pruebas automáticas.

Cada prueba trabaja sobre una base de datos nueva y vacía (SQLite, en una carpeta temporal),
con un escenario pequeño y conocido: dos maestrías, sus coordinadores y tutores, y una
convocatoria abierta en cada una. Así las pruebas no dependen de los datos de demostración,
no tocan la base de SQL Server y siempre dan el mismo resultado, sin importar la fecha.

Para correrlas contra SQL Server: cree una base VACÍA cuyo nombre contenga "prueba"
(por ejemplo app_maestria_pruebas) y ponga su conexión en la variable TEST_DATABASE_URL.
"""
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from types import SimpleNamespace

# --- 1. Configuración ANTES de importar la app (la app lee la configuración al importarse) ---
_CARPETA = tempfile.mkdtemp(prefix="maestria_pruebas_")
_URL = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_CARPETA}/pruebas.db"
if os.environ.get("TEST_DATABASE_URL") and "prueba" not in _URL.lower() and "test" not in _URL.lower():
    sys.exit("TEST_DATABASE_URL debe apuntar a una base de pruebas (su nombre debe contener 'prueba'). "
             "Las pruebas borran y vuelven a crear todas las tablas.")
os.environ["DATABASE_URL"] = _URL
os.environ["DB_SERVIDOR"] = ""            # que Docker no cambie la conexión de las pruebas
os.environ["STORAGE_DIR"] = os.path.join(_CARPETA, "archivos")
os.environ["ENVIAR_CORREOS"] = "false"
os.environ["RATE_LIMIT_ACTIVO"] = "false"   # las pruebas inician sesión muchas veces desde la misma IP; test_proteccion lo enciende

from sqlalchemy import BigInteger  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402


@compiles(BigInteger, "sqlite")
def _bigint_en_sqlite(tipo, compilador, **kw):
    # En SQLite solo "INTEGER PRIMARY KEY" numera solo; en SQL Server sigue siendo BIGINT
    return "INTEGER"


import bcrypt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, engine, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import entities as m  # noqa: E402

API = "/api/v1"
CLAVE = "Demo2026!"
_HASH = {}


def hash_clave(clave: str = CLAVE) -> str:
    """
    bcrypt es lento a propósito (la app usa costo 12). En las pruebas se usa costo 4 para las cuentas
    del escenario: la app las verifica igual, solo que más rápido.
    """
    if clave not in _HASH:
        _HASH[clave] = bcrypt.hashpw(clave.encode("utf-8"), bcrypt.gensalt(rounds=4)).decode("utf-8")
    return _HASH[clave]


def cedula_valida(n: int, provincia: int = 17) -> str:
    """Cédula ecuatoriana válida (provincia, tercer dígito menor que 6 y dígito verificador)."""
    base = f"{provincia:02d}0{n:06d}"
    suma = 0
    for i, ch in enumerate(base):
        valor = int(ch) * (2 if i % 2 == 0 else 1)
        suma += valor - 9 if valor > 9 else valor
    return base + str((10 - suma % 10) % 10)


# --- 2. Base de datos nueva para cada prueba ---

@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    sesion = SessionLocal()
    try:
        yield sesion
    finally:
        sesion.close()


@pytest.fixture()
def client(db):
    # Sin "with": no arranca el programador de tareas diarias (las pruebas lo llaman a mano)
    return TestClient(app)


def login(client: TestClient, email: str, clave: str = CLAVE, ip: str = None, navegador: str = None) -> dict:
    """Inicia sesión y devuelve el encabezado con el token. No deja la cookie, así cada llamada dice quién es."""
    encabezados = {"User-Agent": navegador} if navegador else {}
    cliente = TestClient(app, client=(ip, 50000)) if ip else client
    r = cliente.post(f"{API}/auth/login", json={"email": email, "password": clave}, headers=encabezados)
    assert r.status_code == 200, r.text
    cliente.cookies.clear()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def avisos(client: TestClient, headers: dict) -> list:
    """Tipos de los avisos que la persona tiene en la campana."""
    r = client.get(f"{API}/notificaciones", headers=headers)
    assert r.status_code == 200, r.text
    return [a["tipo"] for a in r.json()["avisos"]]


def archivo_pdf(nombre: str = "entrega.pdf", contenido: bytes = b"%PDF-1.4 evidencia de prueba") -> dict:
    return {"file": (nombre, contenido, "application/pdf")}


# --- 3. Escenario: dos maestrías con su gente ---

@pytest.fixture()
def escenario(db):
    """
    Maestría en Inteligencia Artificial (IA) y Maestría en Ciberseguridad (CIBER).
    Cada una con su coordinador, un curso con tutor y una convocatoria ABIERTA.
    El curso de IA vale 10 puntos: Taller 1 (4 pts, vence en 12 días) y Prueba 1 (6 pts, vence en 20 días).
    """
    ahora = datetime.now()
    hoy = date.today()
    roles = {c: m.Rol(codigo=c, nombre=c.title()) for c in ("ADMIN", "COORDINADOR", "TUTOR", "POSTULANTE")}
    db.add_all(roles.values())
    db.flush()

    def usuario(email, nombre, n, rol):
        u = m.Usuario(email=email, password_hash=hash_clave(), nombre_completo=nombre, cedula=cedula_valida(n),
                      telefono="0991234567", rol_id=roles[rol].id, estado="ACTIVO")
        db.add(u)
        db.flush()
        return u

    admin = usuario("admin@uide.edu.ec", "Administración General", 1, "ADMIN")
    coord_ia = usuario("coordinador.ia@uide.edu.ec", "María Coordinadora IA", 2, "COORDINADOR")
    coord_ciber = usuario("coordinador.ciber@uide.edu.ec", "Pedro Coordinador Ciber", 3, "COORDINADOR")
    tutor_ia = usuario("tutor.ia@uide.edu.ec", "Carlos Tutor IA", 4, "TUTOR")
    tutor_ciber = usuario("tutor.ciber@uide.edu.ec", "Lucía Tutora Ciber", 5, "TUTOR")
    for t in (tutor_ia, tutor_ciber):
        db.add(m.Tutor(usuario_id=t.id, especialidad="Docencia"))

    def maestria(codigo, nombre, coordinador, tutor, curso_codigo, curso_nombre):
        prog = m.Programa(codigo=codigo, nombre=nombre)
        db.add(prog)
        db.flush()
        db.add(m.CoordinadorPrograma(programa_id=prog.id, coordinador_id=coordinador.id))
        db.add(m.TutorPrograma(tutor_id=tutor.id, programa_id=prog.id))
        conv = m.Convocatoria(
            programa_id=prog.id, codigo=f"{codigo}-2027-1", nombre=f"Convocatoria 2027-I {codigo}",
            fecha_apertura=hoy - timedelta(days=10), fecha_cierre=hoy + timedelta(days=20),
            fecha_inicio_preparatorio=hoy - timedelta(days=5), fecha_fin_preparatorio=hoy + timedelta(days=60),
            estado="ABIERTA", cupo_maximo=30,
        )
        db.add(conv)
        db.flush()
        curso = m.CursoPreparatorio(convocatoria_id=conv.id, codigo=curso_codigo, nombre=curso_nombre,
                                    tutor_id=tutor.id, nota_minima=70, ponderacion_total=10)
        db.add(curso)
        db.flush()
        return prog, conv, curso

    prog_ia, conv_ia, curso_ia = maestria("MIA", "Maestría en Inteligencia Artificial", coord_ia, tutor_ia,
                                          "PRE-IA-01", "Fundamentos de Matemática para IA")
    prog_ciber, conv_ciber, curso_ciber = maestria("MCS", "Maestría en Ciberseguridad", coord_ciber, tutor_ciber,
                                                   "PRE-CS-01", "Redes y Seguridad Básica")

    def actividad(curso, titulo, puntos, dias_para_vencer, **extra):
        a = m.ActividadCurso(curso_id=curso.id, titulo=titulo, ponderacion=puntos, tipo=extra.pop("tipo", "ASIGNACION"),
                             fecha_apertura=ahora - timedelta(days=1),
                             fecha_limite=ahora + timedelta(days=dias_para_vencer), **extra)
        db.add(a)
        db.flush()
        return a

    taller = actividad(curso_ia, "Taller 1: Álgebra lineal", 4, 12)
    prueba = actividad(curso_ia, "Prueba 1: Probabilidad", 6, 20, tipo="PRUEBA")
    taller_ciber = actividad(curso_ciber, "Taller 1: Modelo OSI", 10, 12)
    db.commit()

    return SimpleNamespace(
        admin=admin.email, coord_ia=coord_ia.email, coord_ciber=coord_ciber.email,
        tutor_ia=tutor_ia.email, tutor_ciber=tutor_ciber.email,
        admin_id=admin.id, tutor_ia_id=tutor_ia.id,
        prog_ia=prog_ia.id, prog_ciber=prog_ciber.id,
        conv_ia=conv_ia.id, conv_ciber=conv_ciber.id,
        curso_ia=curso_ia.id, curso_ciber=curso_ciber.id,
        taller=taller.id, prueba=prueba.id, taller_ciber=taller_ciber.id,
    )


_contador = {"n": 100}


def crear_postulante(db, email: str, nombre: str = "Postulante de Prueba", perfil_completo: bool = True) -> int:
    """Postulante con su perfil (completo por defecto, listo para inscribirse). Devuelve su id."""
    _contador["n"] += 1
    rol = db.query(m.Rol).filter(m.Rol.codigo == "POSTULANTE").one()
    u = m.Usuario(email=email, password_hash=hash_clave(), nombre_completo=nombre, cedula=cedula_valida(_contador["n"]),
                  telefono="0987654321" if perfil_completo else None, rol_id=rol.id, estado="ACTIVO")
    db.add(u)
    db.flush()
    if perfil_completo:
        db.add(m.PerfilPostulante(
            usuario_id=u.id, direccion="Av. Simón Bolívar", ciudad="Quito", titulo_tercer_nivel="Ingeniería en Sistemas",
            universidad_origen="UIDE", contacto_emergencia="Ana Pérez", telefono_emergencia="0991112233",
            fecha_nacimiento=date(1996, 5, 14),
        ))
    else:
        db.add(m.PerfilPostulante(usuario_id=u.id))
    db.commit()
    return u.id


def inscribir(client: TestClient, db, email: str, convocatoria_id: int, nombre: str = "Postulante de Prueba"):
    """Crea el postulante, inicia sesión y se inscribe por la API. Devuelve (encabezados, id de la inscripción)."""
    crear_postulante(db, email, nombre)
    h = login(client, email)
    r = client.post(f"{API}/inscripciones", json={"convocatoria_id": convocatoria_id}, headers=h)
    assert r.status_code == 200, r.text
    return h, r.json()["id"]


def entregar(client: TestClient, headers: dict, inscripcion_id: int, actividad_id: int, nombre: str = "entrega.pdf"):
    r = client.post(f"{API}/evidencias/upload", data={"actividad_id": actividad_id, "inscripcion_id": inscripcion_id},
                    files=archivo_pdf(nombre), headers=headers)
    return r


def calificar(client: TestClient, headers: dict, version_id: int, puntaje: float, resultado: str = "APROBADO", **extra):
    return client.post(f"{API}/evaluaciones", json={"version_id": version_id, "puntaje_obtenido": puntaje,
                                                    "resultado": resultado, **extra}, headers=headers)
