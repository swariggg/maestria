"""
Piezas básicas: contraseñas, sesión (token), cédula y que ninguna ruta quede abierta sin querer.
No necesitan escenario.
"""
import re
from datetime import timedelta

import pytest
from fastapi import HTTPException

from app.core.security import create_access_token, decode_access_token, get_password_hash, verify_password
from app.services import parametros
from app.services.validaciones import cedula_valida, validar_password
from conftest import API, cedula_valida as generar_cedula


def test_la_contrasena_se_guarda_cifrada_y_solo_la_correcta_entra():
    cifrada = get_password_hash("ClaveSegura2026")
    assert cifrada != "ClaveSegura2026" and cifrada.startswith("$2")
    assert verify_password("ClaveSegura2026", cifrada) is True
    assert verify_password("claveSegura2026", cifrada) is False


def test_la_contrasena_necesita_ocho_caracteres_con_letra_y_numero():
    validar_password("Clave2026")
    for mala in ("Corta1", "solamenteletras", "1234567890"):
        with pytest.raises(HTTPException):
            validar_password(mala)


def test_el_token_de_sesion_guarda_quien_es_y_su_rol():
    token = create_access_token({"sub": "42", "rol": "TUTOR"})
    datos = decode_access_token(token)
    assert datos["sub"] == "42" and datos["rol"] == "TUTOR"


def test_un_token_vencido_o_alterado_no_sirve():
    vencido = create_access_token({"sub": "1"}, expires_delta=timedelta(seconds=-1))
    assert decode_access_token(vencido) is None
    alterado = create_access_token({"sub": "1"})[:-3] + "abc"
    assert decode_access_token(alterado) is None


def test_cedula_ecuatoriana():
    assert cedula_valida("1710034065") is True           # dígito verificador correcto
    assert cedula_valida("1710034066") is False          # dígito verificador incorrecto
    assert cedula_valida("2510034065") is False          # provincia 25 no existe
    assert cedula_valida("1780034065") is False          # tercer dígito 8 no es persona natural
    assert cedula_valida("171003406") is False           # 9 dígitos
    assert all(cedula_valida(generar_cedula(n)) for n in range(1, 200))


def test_los_parametros_rechazan_valores_fuera_de_rango():
    assert parametros.validar_valor("DIAS_RECORDATORIO", "1, 5,15,5") == "15,5,1"
    with pytest.raises(ValueError):
        parametros.validar_valor("DIAS_INACTIVIDAD_RIESGO", "abc")
    with pytest.raises(ValueError):
        parametros.validar_valor("DIAS_RECORDATORIO", "0,5")


# Rutas que se pueden usar sin iniciar sesión, a propósito
RUTAS_PUBLICAS = {
    ("GET", "/"),
    ("GET", "/api/v1/health"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/olvide-clave"),                          # pedir que el administrador restablezca la contraseña
    ("GET", "/api/v1/reportes/certificado/verificar/{codigo}"),   # verificar un certificado impreso
}


def test_ninguna_ruta_queda_abierta_sin_iniciar_sesion(client):
    from app.main import app
    abiertas, revisadas = [], 0
    for ruta, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            if (metodo.upper(), ruta) in RUTAS_PUBLICAS:
                continue
            revisadas += 1
            r = client.request(metodo.upper(), re.sub(r"\{[^}]+\}", "1", ruta))
            if r.status_code != 401:
                abiertas.append(f"{metodo.upper()} {ruta} -> {r.status_code}")
    assert revisadas > 80
    assert abiertas == [], "Rutas que responden sin sesión: " + "; ".join(abiertas)


def test_la_api_responde(client):
    assert client.get(f"{API}/health").json()["status"] == "healthy"
