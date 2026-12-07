"""Protecciones de la API: encabezados, límite de peticiones, contenido de archivos, bots y clave de sesión."""
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.proteccion import limitador
from app.services.archivos import verificar_contenido, mime_seguro
from tests.conftest import CLAVE


def test_encabezados_de_seguridad(client):
    r = client.get("/api/v1/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_limite_de_inicio_de_sesion(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ACTIVO", True)
    monkeypatch.setattr(settings, "LIMITE_AUTH_POR_MIN", 3)
    limitador.reiniciar()
    codigos = [client.post("/api/v1/auth/login", json={"email": "nadie@uide.edu.ec", "password": "x"}).status_code
               for _ in range(5)]
    limitador.reiniciar()
    assert codigos[:3] == [401, 401, 401]
    assert codigos[3:] == [429, 429]


def test_https_obligatorio(client, monkeypatch):
    monkeypatch.setattr(settings, "FORZAR_HTTPS", True)
    r = client.get("/api/v1/auth/me", follow_redirects=False)
    assert r.status_code == 308 and r.headers["location"].startswith("https://")
    r = client.get("/api/v1/health", follow_redirects=False)
    assert r.status_code == 200 and "max-age" in r.headers["strict-transport-security"]
    r = client.get("/api/v1/auth/me", headers={"x-forwarded-proto": "https"}, follow_redirects=False)
    assert r.status_code == 401  # ya por https: sigue la autenticación normal


def test_documentacion_oculta_en_produccion():
    from app.main import app
    assert settings.ENVIRONMENT != "development" or app.docs_url == "/docs"


def test_contenido_de_archivos():
    verificar_contenido("pdf", b"%PDF-1.7 hola")
    verificar_contenido("png", b"\x89PNG\r\n\x1a\n" + b"0" * 20)
    for ext, contenido in [("pdf", b"MZ\x90\x00 programa"), ("png", b"<html>"), ("docx", b"no soy un zip"), ("zip", b"texto")]:
        with pytest.raises(HTTPException) as e:
            verificar_contenido(ext, contenido)
        assert e.value.status_code == 400
    with pytest.raises(HTTPException):
        verificar_contenido("html", b"<script>alert(1)</script>")
    with pytest.raises(HTTPException):
        verificar_contenido("svg", b"<svg onload=alert(1)>")
    assert mime_seguro("pdf") == "application/pdf" and mime_seguro("xyz") == "application/octet-stream"


def test_clave_de_sesion_propia():
    assert len(settings.SECRET_KEY) >= 24
    assert "uide_super_secret" not in settings.SECRET_KEY


def test_campo_trampa_de_bots(client):
    datos = {"email": "bot@ejemplo.com", "password": "Clave1234", "nombre_completo": "Un Bot", "cedula": "1710034065",
             "acepta_datos": True, "sitio_web": "http://spam.example"}
    r = client.post("/api/v1/auth/register", json=datos)
    assert r.status_code == 400
