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
    SECRET_KEY: str = "uide_super_secret_jwt_key_preparatorios_posgrados_2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Ubicación de los inicios de sesión (opcional): ruta al archivo GeoLite2-City.mmdb de MaxMind.
    # Vacío = la sección Seguridad compara IP y navegador, sin ciudad.
    GEOIP_DB_PATH: str = ""

    # Storage
    STORAGE_DIR: str = str(BASE_DIR.parent / "storage" / "private")
    MAX_UPLOAD_SIZE_MB: int = 50

    # SMTP Notifications
    # Mientras no haya conexión con Outlook, los avisos solo se ven dentro de la app (campana)
    ENVIAR_CORREOS: bool = False
    SMTP_TEST_MODE: bool = True
    SMTP_SERVER: str = "smtp.uide.edu.ec"
    SMTP_PORT: int = 587
    SMTP_USER: str = "notificaciones@uide.edu.ec"
    SMTP_PASSWORD: str = "test_password"
    SMTP_FROM: str = "maestrias.admision@uide.edu.ec"

    # Business Rules
    DIAS_INACTIVIDAD_RIESGO: int = 7
    INTENTOS_SIN_RESPUESTA_ALERTA: int = 2
    # Riesgo MEDIO si el avance real va este número de puntos (o más) por debajo del esperado
    MARGEN_BAJO_AVANCE: int = 25
    TIMEZONE: str = "America/Guayaquil"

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
