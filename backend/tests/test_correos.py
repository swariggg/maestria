"""
Correos: cada aviso queda en la campana y, con ENVIAR_CORREOS=true, también sale por correo (en Docker, a Mailpit).
Aquí el servidor de correo es falso: se guarda lo que la app habría enviado.
"""
import smtplib

import pytest

from app.core.config import settings
from app.models import entities as m
from app.services import notification_service
from app.services.notification_service import reintentar_correos_pendientes
from conftest import API, cedula_valida, inscribir


class ServidorFalso:
    enviados = []
    caido = False
    uso_tls = False

    def __init__(self, servidor, puerto, timeout=None):
        if ServidorFalso.caido:
            raise ConnectionRefusedError("servidor de correo apagado")
        self.destino = (servidor, puerto)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        ServidorFalso.uso_tls = True

    def login(self, usuario, clave):
        raise AssertionError("Mailpit no pide usuario ni clave")

    def sendmail(self, remitente, destinatarios, mensaje):
        ServidorFalso.enviados.append((self.destino, remitente, destinatarios, mensaje))


@pytest.fixture
def correo_encendido(monkeypatch):
    ServidorFalso.enviados, ServidorFalso.caido, ServidorFalso.uso_tls = [], False, False
    monkeypatch.setattr(notification_service.smtplib, "SMTP", ServidorFalso)
    for clave, valor in {"ENVIAR_CORREOS": True, "SMTP_TEST_MODE": False, "SMTP_SERVER": "mailpit",
                         "SMTP_PORT": 1025, "SMTP_TLS": False, "SMTP_USER": "", "SMTP_PASSWORD": ""}.items():
        monkeypatch.setattr(settings, clave, valor)
    return ServidorFalso


def _registrar(client, email, n):
    datos = {"email": email, "password": "Clave2026x", "nombre_completo": "Postulante Correo",
             "cedula": cedula_valida(n), "acepta_datos": True}
    assert client.post(f"{API}/auth/register", json=datos).status_code == 200


def test_el_registro_y_la_inscripcion_salen_por_correo_y_quedan_en_la_campana(client, escenario, db, correo_encendido):
    h, _ = inscribir(client, db, "correo1@gmail.com", escenario.conv_ia)
    destinos = [d for _, _, d, _ in correo_encendido.enviados]
    assert ["correo1@gmail.com"] in destinos
    assert all(dest == ("mailpit", 1025) for dest, *_ in correo_encendido.enviados)
    assert not correo_encendido.uso_tls
    # La campana sigue mostrando el aviso aunque ya salió por correo
    campana = client.get(f"{API}/notificaciones", headers=h).json()
    assert campana["no_leidas"] >= 1
    usuario = db.query(m.Usuario).filter(m.Usuario.email == "correo1@gmail.com").one()
    estados = {n.estado for n in db.query(m.NotificacionCola).filter(m.NotificacionCola.destinatario_id == usuario.id)}
    assert estados == {"ENVIADO"}


def test_si_el_servidor_de_correo_esta_caido_se_reintenta_despues(client, escenario, db, correo_encendido):
    correo_encendido.caido = True
    _registrar(client, "correo2@gmail.com", 902)  # el registro no falla aunque el correo no salga
    usuario = db.query(m.Usuario).filter(m.Usuario.email == "correo2@gmail.com").one()
    notif = db.query(m.NotificacionCola).filter(m.NotificacionCola.destinatario_id == usuario.id).one()
    assert notif.estado == "PENDIENTE" and notif.intentos == 1

    correo_encendido.caido = False
    resultado = reintentar_correos_pendientes(db)
    assert resultado["enviados"] >= 1
    db.refresh(notif)
    assert notif.estado == "ENVIADO"
    assert [i.exito for i in db.query(m.RegistroIntentoEnvio).filter(m.RegistroIntentoEnvio.notificacion_id == notif.id)] == [False, True]


def test_con_los_correos_apagados_el_aviso_queda_solo_en_la_app(client, escenario, db, monkeypatch):
    monkeypatch.setattr(settings, "ENVIAR_CORREOS", False)
    monkeypatch.setattr(notification_service.smtplib, "SMTP", lambda *a, **k: pytest.fail("no debía conectarse"))
    _registrar(client, "correo3@gmail.com", 903)
    usuario = db.query(m.Usuario).filter(m.Usuario.email == "correo3@gmail.com").one()
    assert db.query(m.NotificacionCola).filter(m.NotificacionCola.destinatario_id == usuario.id).one().estado == "EN_APP"
