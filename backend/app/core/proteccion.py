"""
Protecciones de la API: encabezados de seguridad, redirección a HTTPS y límite de peticiones por IP.

El límite se guarda en la memoria del proceso: sirve para un solo servidor (el caso de este proyecto).
Si algún día se corren varios backends a la vez, el límite debe pasar al proxy (Nginx) o a Redis.
"""
import threading
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import settings

RUTAS_AUTH = ("/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/olvide-clave")


class LimitadorPorIP:
    """Ventana deslizante de 60 segundos por (IP, grupo)."""

    def __init__(self):
        self._golpes = defaultdict(deque)
        self._candado = threading.Lock()

    def permitir(self, clave, maximo: int, ventana: int = 60) -> bool:
        ahora = time.monotonic()
        with self._candado:
            cola = self._golpes[clave]
            while cola and ahora - cola[0] > ventana:
                cola.popleft()
            if len(cola) >= maximo:
                return False
            cola.append(ahora)
            if len(self._golpes) > 20000:  # evita que la memoria crezca sin fin
                for k in [k for k, v in self._golpes.items() if not v or ahora - v[-1] > ventana][:5000]:
                    self._golpes.pop(k, None)
            return True

    def reiniciar(self):
        with self._candado:
            self._golpes.clear()


limitador = LimitadorPorIP()


def _es_https(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").lower() == "https"


async def proteger(request: Request, call_next):
    # 1. HTTPS obligatorio (solo si se activa; el health check interno queda fuera)
    if settings.FORZAR_HTTPS and not _es_https(request) and request.url.path != "/api/v1/health":
        destino = request.url.replace(scheme="https")
        return RedirectResponse(str(destino), status_code=308)

    # 2. Límite de peticiones por IP (más estricto en inicio de sesión, registro y clave olvidada)
    if settings.RATE_LIMIT_ACTIVO and request.url.path != "/api/v1/health":
        ip = request.client.host if request.client else "desconocida"
        if request.method == "POST" and request.url.path in RUTAS_AUTH:
            permitido = limitador.permitir((ip, "auth"), settings.LIMITE_AUTH_POR_MIN)
        else:
            permitido = limitador.permitir((ip, "general"), settings.LIMITE_GENERAL_POR_MIN)
        if not permitido:
            return JSONResponse(
                status_code=429, headers={"Retry-After": "60"},
                content={"detail": "Demasiadas solicitudes seguidas. Espere un minuto e inténtelo de nuevo."},
            )

    respuesta = await call_next(request)

    # 3. Encabezados de seguridad en todas las respuestas
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    respuesta.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    respuesta.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    if request.url.path.startswith("/api/"):
        respuesta.headers.setdefault("Cache-Control", "no-store")  # datos personales: que el navegador no los guarde
        respuesta.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    if settings.FORZAR_HTTPS:
        respuesta.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return respuesta
