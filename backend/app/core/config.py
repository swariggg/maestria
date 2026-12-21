import os
from pathlib import Path
from urllib.parse import quote_plus
from pydantic import model_validator
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "APP - Maestría UIDE"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = (
        "mssql+pyodbc:///?odbc_connect=DRIVER%3D%7BODBC+Driver+18+for+SQL+Server%7D%3B"
        "Server%3Dlocalhost%3BDatabase%3Dapp_maestria%3B"
        "Trusted_Connection%3Dyes%3BTrustServerCertificate%3Dyes%3B"
    )

    # Conexión con usuario y contraseña de SQL Server (la usa Docker). Si DB_SERVIDOR tiene valor,
    # se arma DATABASE_URL con estos datos; si está vacío, se usa DATABASE_URL tal cual.
    DB_SERVIDOR: str = ""
    DB_NOMBRE: str = "app_maestria"
    DB_USUARIO: str = ""
    DB_CLAVE: str = ""

    # JWT Security
    # Vacía (lo normal): el sistema crea una clave aleatoria la primera vez y la guarda en la carpeta
    # privada de archivos (.secret_key, fuera de Git). Puede fijarse con la variable SECRET_KEY.
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Storage
    STORAGE_DIR: str = str(BASE_DIR.parent / "storage" / "private")
    MAX_UPLOAD_SIZE_MB: int = 50

    # Correos. Los avisos siempre quedan en la campana; con ENVIAR_CORREOS=true también salen por correo.
    # En Docker se envían a Mailpit (bandeja de prueba en http://localhost:8025). Para el correo real de la
    # UIDE basta cambiar SMTP_SERVER, SMTP_PORT, SMTP_TLS, SMTP_USER, SMTP_PASSWORD y SMTP_FROM.
    ENVIAR_CORREOS: bool = False
    SMTP_TEST_MODE: bool = True          # true: no se conecta a ningún servidor, solo marca el correo como enviado
    SMTP_TLS: bool = True                # STARTTLS antes de enviar (Mailpit no lo usa: false)
    SMTP_SERVER: str = "smtp.uide.edu.ec"
    SMTP_PORT: int = 587
    SMTP_USER: str = "notificaciones@uide.edu.ec"
    SMTP_PASSWORD: str = "test_password"
    SMTP_FROM: str = "maestrias.admision@uide.edu.ec"

    # Cookies, HTTPS y protección de la API
    COOKIE_SECURE: bool = False          # True cuando el sitio se sirva por HTTPS
    FORZAR_HTTPS: bool = False           # True: redirige http a https y envía HSTS (detrás de un proxy con TLS)
    MOSTRAR_DOCS: bool = False           # /docs y /openapi.json solo si se activa (o en desarrollo)
    ORIGENES_PERMITIDOS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    RATE_LIMIT_ACTIVO: bool = True
    LIMITE_GENERAL_POR_MIN: int = 300    # peticiones por minuto y por IP
    LIMITE_AUTH_POR_MIN: int = 20        # login, registro y clave olvidada, por minuto y por IP

    # Business Rules
    DIAS_INACTIVIDAD_RIESGO: int = 7
    INTENTOS_SIN_RESPUESTA_ALERTA: int = 2
    # Riesgo MEDIO si el avance real va este número de puntos (o más) por debajo del esperado
    MARGEN_BAJO_AVANCE: int = 25
    TIMEZONE: str = "America/Guayaquil"

    @model_validator(mode="after")
    def _clave_de_sesion(self):
        # Valores de ejemplo que alguna vez estuvieron en el código o en los archivos .example: no sirven como clave
        conocidas = {"uide_super_secret_jwt_key_preparatorios_posgrados_2026",
                     "cambie-esta-clave-en-el-servidor-real",
                     "cambiar_por_una_clave_secreta_robusta_en_produccion"}
        if self.SECRET_KEY and self.SECRET_KEY not in conocidas and len(self.SECRET_KEY) >= 24:
            return self
        import secrets
        os.makedirs(self.STORAGE_DIR, exist_ok=True)
        ruta = os.path.join(self.STORAGE_DIR, ".secret_key")
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                self.SECRET_KEY = f.read().strip()
        if len(self.SECRET_KEY) < 24 or self.SECRET_KEY in conocidas:
            self.SECRET_KEY = secrets.token_urlsafe(64)
            fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(self.SECRET_KEY)
        return self

    @model_validator(mode="after")
    def _url_desde_partes(self):
        if self.DB_SERVIDOR:
            clave = self.DB_CLAVE.replace("}", "}}")
            conexion = (
                "DRIVER={ODBC Driver 18 for SQL Server};"
                f"Server={self.DB_SERVIDOR};Database={self.DB_NOMBRE};"
                f"UID={self.DB_USUARIO};PWD={{{clave}}};"
                "Encrypt=yes;TrustServerCertificate=yes;"
            )
            self.DATABASE_URL = "mssql+pyodbc:///?odbc_connect=" + quote_plus(conexion)
        return self

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"
        extra = "allow"

settings = Settings()

# Garantizar directorios privados
os.makedirs(os.path.join(settings.STORAGE_DIR, "evidencias"), exist_ok=True)
os.makedirs(os.path.join(settings.STORAGE_DIR, "documentos"), exist_ok=True)
os.makedirs(os.path.join(settings.STORAGE_DIR, "materiales"), exist_ok=True)
os.makedirs(os.path.join(settings.STORAGE_DIR, "fotos"), exist_ok=True)
