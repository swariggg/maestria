# APP Maestría UIDE

Aplicación web para los **cursos preparatorios** de las maestrías de la Universidad Internacional del Ecuador (UIDE).
Sirve para organizar los cursos, seguir el avance de cada postulante, detectar a tiempo a quien se está quedando atrás
y dejar registro de todo lo que se hizo.

- **Base de datos:** SQL Server
- **Backend (API):** Python con FastAPI
- **Frontend (pantallas):** React con Vite

---

## Quién usa la app y para qué

| Rol | Qué hace |
|---|---|
| **Postulante** | Crea su cuenta, completa su perfil, sube sus documentos, se inscribe en **una** maestría, entrega sus actividades y ve su avance. |
| **Tutor** | Tiene a cargo un curso. Califica entregas, registra cada contacto con el postulante (llamada, WhatsApp, Teams...) y verifica certificados. |
| **Coordinador** | Crea programas, convocatorias, cursos y actividades de sus maestrías. Revisa indicadores, alertas y reportes. |
| **Administrador** | Crea usuarios, restablece contraseñas, cambia parámetros y revisa la sección **Seguridad**. |

Cada aviso llega a la **campana** dentro de la app y, además, **por correo** (en Docker los correos se ven en Mailpit: http://localhost:8025). Ver [Correos](#correos).

---

## Cómo arrancar la app

Hay dos formas. Con **Docker** todo arranca con un solo comando y no hace falta instalar SQL Server, Python ni Node.
Sin Docker, cada parte se enciende por separado (útil mientras se programa).

### Opción A: con Docker

Necesitas **Docker Desktop** instalado y abierto.

1. Solo la primera vez, desde la carpeta del proyecto, copia el archivo de claves:

   ```powershell
   copy .env.docker.example .env
   ```

   Si la app va a un servidor real, mira antes la sección **Dejar la app en un servidor con Docker**: ahí se cambian `DB_CLAVE` y `SECRET_KEY` y se apagan los datos de prueba.

2. Enciende todo:

   ```powershell
   docker compose up -d --build
   ```

3. Abre http://localhost:8080

La primera vez tarda unos minutos: descarga SQL Server, crea la base y carga los datos de prueba.

| Para... | Comando |
|---|---|
| Ver qué está encendido | `docker compose ps` |
| Ver los mensajes del backend | `docker compose logs -f backend` |
| Apagar (los datos se conservan) | `docker compose down` |
| Borrar la base y empezar de cero (por ejemplo, antes de una presentación) | `docker compose down -v` y luego `docker compose up -d --build` |
| Correr las pruebas automáticas | `docker compose exec backend pytest` |

Para ver la base con SQL Server Management Studio: servidor `localhost,14330`, usuario `sa` y la clave `DB_CLAVE` del archivo `.env`.

**No son microservicios.** Es la misma app repartida en contenedores: `db` (SQL Server), `db-init` (crea las tablas
y se apaga), `backend` (FastAPI) y `frontend` (las pantallas, servidas por Nginx, que también pasa las llamadas `/api` al backend).

### Opción B: sin Docker

Necesitas tener instalado: **SQL Server** (con *ODBC Driver 18*), **Python 3.12 o superior** y **Node.js 20 o superior**.

#### 1. Crear la base de datos (solo la primera vez)

Desde la carpeta del proyecto:

```powershell
sqlcmd -S "." -C -E -f 65001 -i "database\01_create_schema.sql"
sqlcmd -S "." -C -E -f 65001 -i "database\02_seed_data.sql"
```

- El primero crea las tablas. Se puede volver a correr cuando haya cambios: agrega lo nuevo sin borrar datos.
- El segundo carga los datos de prueba.
- `-f 65001` hace que las tildes y la ñ se guarden bien.

#### 2. Encender el backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
fastapi dev
```

Las siguientes veces basta con `.\.venv\Scripts\activate` y `fastapi dev`.
La documentación de la API queda en http://127.0.0.1:8000/docs

#### 3. Encender el frontend

En otra terminal:

```powershell
cd frontend
npm install
npm run dev
```

Abre http://localhost:5173

---

## Cuentas de prueba

Solo existen si la base se creó con datos de prueba (`DATOS_DE_PRUEBA=1`, el valor normal en tu computadora). Todas usan la contraseña **`Demo2026!`**

| Rol | Correo |
|---|---|
| Administrador | `admin@uide.edu.ec` |
| Coordinador (IA) | `coordinador.ia@uide.edu.ec` |
| Coordinador (Ciberseguridad) | `coordinador.ciber@uide.edu.ec` |
| Tutor (IA) | `tutor.ia@uide.edu.ec` |
| Tutor (Ciberseguridad) | `tutor.ciber@uide.edu.ec` |
| Postulante al día | `postulante.perez@uide.edu.ec` |
| Postulante con riesgo medio | `postulante.morales@uide.edu.ec` |
| Postulante con riesgo alto | `postulante.zambrano@uide.edu.ec` |
| Postulante | `postulante.alvarado@uide.edu.ec` |

Las fechas de los datos de prueba se calculan desde el día en que se carga el script. Antes de una presentación,
vuelve a crear la base para que las fechas queden al día. Con Docker: `docker compose down -v` y `docker compose up -d --build`. Sin Docker:

```powershell
sqlcmd -S "." -C -E -Q "ALTER DATABASE [app_maestria] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [app_maestria];"
```

y repite el paso 1 de la opción B.

---

## Contraseñas: cómo se guardan y qué conviene usar

- **Las contraseñas de las personas nunca se guardan tal cual.** La app guarda solo un "hash" bcrypt (costo 12), que es de un solo
  sentido: ni el administrador ni quien lea la base pueden recuperar la contraseña, solo comprobar si una coincide.
  Es lo recomendado hoy; no hace falta cambiarlo. Quien olvida su contraseña recibe una temporal que el administrador le restablece.
- **Para tu computadora o una presentación**, dejar las cuentas con `Demo2026!` está bien: son datos de prueba (`DATOS_DE_PRUEBA=1`).
- **Para un servidor real**, no uses esas cuentas, porque `Demo2026!` está escrita aquí y en el repositorio. Pon `DATOS_DE_PRUEBA=0` en `.env`
  y crea el primer administrador con tu propia clave: `docker compose exec backend python -m app.crear_admin`
  (sin Docker: `python -m app.crear_admin` dentro de `backend`). Ese comando pide la clave sin mostrarla.
- **La clave de la base de datos**: sin Docker, la app entra a SQL Server con tu usuario de Windows, así que no hay clave que guardar.
  Con Docker se pone en `.env` (`DB_CLAVE`); cámbiala en el servidor real.
- **`SECRET_KEY`** (en `.env`) firma las sesiones. En local da igual; en el servidor pon una larga y propia.
- Los archivos que suben los postulantes se guardan en una carpeta privada del servidor con nombre aleatorio, pero **no están cifrados**
  en el disco. Si la UIDE lo exige, se cifra el disco del servidor (BitLocker o similar).

---

## Qué hay en cada sección

| Sección | Qué muestra |
|---|---|
| **Dashboard** | Indicadores: postulantes, cursos activos, aprobados, en riesgo, cumplimiento, pendientes y seguimientos. Para administración, coordinación y tutores, además: semáforo, postulantes por programa, avance de 25 en 25 %, cumplimiento de fechas (a tiempo, tarde, vencidas), seguimientos por tutor y cada actividad con cuántos postulantes la tienen completada, en revisión, por corregir, por entregar o vencida. Todo se calcula con los datos del momento y cada rol ve solo lo suyo. |
| **Mis actividades** (postulante) | Tablero de tareas (por curso o por estado) y su avance general. Al tocar una actividad se abre ahí mismo, con su descripción y el lugar para subir el archivo. |
| **Programas y cursos** | Programas (crear, editar y desactivar), convocatorias, cursos, actividades, puntos, fechas límite y materiales. Un programa desactivado no recibe convocatorias nuevas y conserva su historial; no se desactiva si tiene una convocatoria abierta o en curso. |
| **Postulantes** | Ficha de cada postulante, semáforo de riesgo e historial de seguimientos. |
| **Alertas** | Postulantes en riesgo alto o medio y el motivo. |
| **Evidencias** | Solo para tutor, coordinación y administración: eligen al postulante, ven sus entregas y las califican. |
| **Certificados** | Certificado de cada curso aprobado, que el tutor verifica. |
| **Reportes** | Informe individual (PDF), matriz consolidada (Excel y PDF) e informe de trazabilidad (Excel y PDF). |
| **Usuarios** y **Configuración** | Cuentas de coordinadores y tutores, y parámetros como días de inactividad o días de recordatorio. |
| **Seguridad** | Ver la sección siguiente. |

Los PDF llevan el logo de la UIDE, los colores de la marca y letra Times New Roman 12. Los dos certificados
(el de cada curso y el del preparatorio completo) tienen exactamente el mismo diseño: marco azul y guinda, franja de la
marca, logo, nombre, firma y código para verificarlos.
Si el equipo no tiene Times New Roman (por ejemplo un servidor Linux), se usa Times, que se ve igual.

---

## Entregar una actividad (postulante)

La actividad se abre con todo lo que hace falta, sin elegir nada en otra pantalla. Se puede abrir desde el **Dashboard**
(tocando un pendiente de "Mis Actividades y Fechas Límite" o una entrega del calendario: abre la página de la actividad,
con el botón **Volver al Dashboard**), desde **Mis actividades** (tocando la tarjeta o el botón **Entregar ahora**,
que abre la próxima que vence). Muestra:

- El título, los puntos, la fecha de entrega, el estado, los intentos usados y desde cuándo y hasta cuándo está disponible.
- **Detalles**: las instrucciones del tutor, la rúbrica (si tiene) y los formatos y el tamaño que admite.
- Si es grupal, el aviso "Recuerde que esta entrega contará para todos en su grupo...".
- Un área para **arrastrar el archivo** (o elegirlo) y el botón **Presentar tarea**. Antes de enviar revisa el formato y el tamaño.
  El botón cambia a **Enviar corrección** si el tutor la pidió, o **Enviar otro intento**.
- **Mis intentos**: cada archivo entregado con su calificación, las observaciones, la descarga y el botón **Contactar al tutor sobre esta nota**.

Si el plazo venció, el intento no se puede enviar y la actividad lo explica. Los archivos se guardan en una carpeta privada del servidor.

---

## Contraseña olvidada

No se manda un enlace por correo: se hace con un aviso al administrador, que es quien entrega la contraseña temporal:

1. En el inicio de sesión, la persona toca **¿Olvidaste tu contraseña?** y escribe su correo.
2. Todos los administradores reciben un aviso en la campana. Al tocarlo se abre **Usuarios**.
3. El administrador usa el botón de la llave, escribe una contraseña temporal y se la entrega por un canal seguro.
4. La persona entra con esa contraseña y la app le pide cambiarla.

La respuesta es la misma exista o no el correo (para no revelar quién tiene cuenta). Si alguien lo pide varias veces,
el administrador recibe un solo aviso cada 30 minutos, y desde una misma IP se aceptan 5 solicitudes cada 15 minutos.
Cada solicitud queda en la bitácora de **Seguridad**.

## Correos

Cada aviso de la app (registro, inscripción, documentos y evidencias cargados, evidencias aprobadas o devueltas,
recordatorios de 15, 10, 5, 3 y 1 días antes del vencimiento, alertas de riesgo, certificados...) queda en la **campana**
y también se envía **por correo** a la persona.

**Con Docker** los correos van a **Mailpit**, una bandeja de prueba que viene en `docker-compose.yml`. Recibe todos los
correos de la app y no los reenvía a nadie, así que se puede probar y presentar sin escribirle a personas reales.

- Abra **http://localhost:8025** para ver la bandeja (quién, asunto, el correo tal como se ve, y su código).
- Cada correo queda también en el **Historial** del postulante y en la tabla `registros_intento_envio` (cada intento, con éxito o error).
- Si el servidor de correo no responde, la acción no falla: el correo queda pendiente y la app lo reintenta cada 15 minutos (máximo 3 intentos).

**Sin Docker** (`fastapi dev`): encienda solo Mailpit con `docker compose up -d mailpit` y ponga en `backend/.env`:

```
ENVIAR_CORREOS=true
SMTP_TEST_MODE=false
SMTP_SERVER=localhost
SMTP_PORT=1025
SMTP_TLS=false
SMTP_USER=
SMTP_PASSWORD=
```

**Con el correo real de la UIDE**: en el `.env` junto a `docker-compose.yml` cambie `SMTP_SERVER`, `SMTP_PORT`, `SMTP_TLS=true`,
`SMTP_USER`, `SMTP_PASSWORD` y `SMTP_FROM` por los datos que entregue TI. Con `ENVIAR_CORREOS=false` los correos se apagan
y los avisos siguen llegando a la campana.

## Apelar una nota

El postulante no apela dentro de la app: se lo explica al tutor por sus medios de contacto. Para que sea fácil, junto a cada
calificación (en la nota de cada curso y en cada actividad calificada) hay un botón **Contactar al tutor**
que lleva directo a la tarjeta del tutor del curso, con su correo, Teams, teléfono y horario de atención.

---

## Actividades grupales

Casi no se usan, pero están listas por si se necesitan. La nota es para todo el grupo.

1. En **Programas y cursos**, al crear o editar una actividad, el tutor marca **Actividad grupal**. Esa opción ya no se puede cambiar cuando hay entregas.
2. En cada curso hay una sección **Grupos**. Los postulantes crean un grupo (le ponen nombre) o entran a uno que tenga lugar, y pueden salir. Cada grupo admite hasta 3 personas; el administrador cambia ese número en **Configuración** (`INTEGRANTES_POR_GRUPO`, de 2 a 10). Cada postulante está en un solo grupo por curso.
3. Para entregar una actividad grupal hay que estar en un grupo. Cualquier integrante sube el archivo **una sola vez** y le llega a todos: cada uno lo ve en sus actividades y recibe un aviso en la campana.
4. El tutor califica una sola vez y la **misma nota, observaciones y rúbrica** quedan en todos los integrantes. Si recalifica, cambia para todo el grupo. El avance, el semáforo y los certificados de cada persona se recalculan solos.
5. Cuando el grupo entrega su primera actividad grupal, sus integrantes quedan fijos (nadie entra ni sale), para que la nota no cambie de dueños. Si hay un problema, se habla con el tutor.
6. Quien tenga su proceso cerrado (retirado, por ejemplo) no recibe la entrega ni la nota. Las actividades individuales no cambian.
7. El tutor y la coordinación ven los grupos de sus cursos y quiénes todavía no tienen grupo. Todo queda en la bitácora con el nombre del grupo.

---

## Henry, la mascota

Henry, la mascota de la UIDE, acompaña desde el costado de la pantalla. Es un caballito de arcilla sentado y mirando de
frente, de hocico crema, con el copete y la melena café en ondas, la cola gruesa con rizo, el buzo azul (sus patas
delanteras son las mangas), las gafas de sol oscuras de marco azul y los cascos oscuros. Al **postulante**:

- Salta con pompones de la UIDE para dar ánimo. Al tocarlo cambia de frase.
- Se preocupa (arquea las cejas por encima de las gafas, suda y tiembla) cuando una actividad está por vencer o ya venció, y lleva a **Mis actividades**.
- Celebra cuando el postulante entrega una actividad o aprueba todo.
- Con **Esconder a Henry** queda asomado en el borde de la ventana; vuelve con un clic.

A los **tutores y coordinadores** también los acompaña: se preocupa cuando hay postulantes en riesgo alto (dice a quién y lleva
a **Alertas**), los anima cuando hay alertas por revisar y se pone contento cuando todo está en orden.

También aparece en el inicio de sesión (saluda), en las tarjetas con riesgo de **Mis actividades**, en **Alertas**
(preocupado si hay postulantes en riesgo alto), en **Seguridad** y en **Certificados**.
Si el equipo tiene activado "reducir movimiento", Henry aparece quieto. El dibujo está en `frontend/src/components/henry/`.
Si alguna vez quieres verle los ojos grandes, en `Henry.jsx` basta pasar `gafasPuestas={false}` y las lleva subidas a la frente.
La melena y la cola se mecen solas; los colores y las formas están todos en `Henry.jsx` (es un dibujo SVG, no una imagen), así que se ve nítido en cualquier tamaño.

---

## Privacidad, cookies, accesibilidad y créditos

En el pie de todas las pantallas hay cuatro páginas informativas (`frontend/src/pages/LegalPages.jsx`): **Política de privacidad**, **Términos y condiciones**,
**Cookies y almacenamiento** y **Créditos y derechos de autor**. Se pueden abrir también antes de iniciar sesión.

- **Cookies y consentimiento:** la app solo usa la cookie de sesión (`access_token`, HttpOnly) y cuatro datos del navegador (`access_token`, `user`, `henry_escondido`, `henry_visto`).
  Todo es estrictamente necesario o una preferencia del usuario, así que **no lleva aviso de cookies que aceptar**. No hay analítica, publicidad ni píxeles.
  Si algún día se agrega alguna, hay que pedir consentimiento antes de activarla y actualizar la página de cookies y la de privacidad.
- **Terceros:** la app ya no carga nada de Google. La tipografía Source Sans 3 está en `frontend/public/fonts` (licencia SIL OFL; se declara en `frontend/src/fonts.css`).
  Solo se llama a servicios externos si el usuario toca un enlace (Teams, sesiones en línea, enlaces de perfil).
- **Contacto para datos personales:** para mostrar un correo de la UIDE en la política de privacidad, escríbalo en la constante `CONTACTO` al inicio de `LegalPages.jsx`.
  Mientras esté vacía, la página dice que se haga por la coordinación del programa.
- **Si el código cambia, estas páginas también:** las páginas dicen lo que la app hace hoy (qué datos guarda, quién los ve, que el estado del proceso se calcula automáticamente, etc.).
- **Accesibilidad:** enlace "Saltar al contenido", foco visible con el teclado, botón real en las tarjetas de curso y etiquetas enlazadas a cada campo de los formularios
  (`frontend/src/utils/etiquetas.js`). Se revisó con la herramienta axe-core en el inicio de sesión y en las pantallas de postulante y administrador: queda solo el aviso de orden de encabezados (nivel «moderado»).
  Contraste: los colores de texto y fondo de la marca cumplen 4.5:1 (nivel AA); se oscureció la tarjeta de vidrio del inicio de sesión y el texto de ayuda de los campos para llegar a ese nivel.

## Seguridad (solo administrador)

La pantalla muestra primero lo que hay que revisar y deja la bitácora completa al final:

1. **Alertas de seguridad:** intentos fallidos de inicio de sesión, cuentas bloqueadas (con botón para desbloquear),
   muchas fallas desde una misma IP, accesos desde un lugar nuevo y personas que intentan ver datos que no les corresponden.
2. **Cambios de administración:** quién creó o cambió usuarios, permisos, contraseñas o parámetros, con el antes y el después.
3. **Bitácora completa:** todas las acciones registradas, con filtros. Sirve como evidencia para auditorías.

Reglas:

- 5 contraseñas equivocadas seguidas bloquean la cuenta 15 minutos. El administrador recibe un aviso.
- 10 fallas desde una misma IP, o fallas contra 3 cuentas distintas, en 24 horas generan un aviso de posible ataque.
- Si alguien entra a su cuenta desde una red y un navegador que nunca había usado, recibe un aviso en la campana.

---

## Medidas de seguridad de la aplicación

Lo que ya hace el sistema (se prueba en `backend/tests/test_proteccion.py`):

- **Claves y secretos fuera de Git**: ya no hay ninguna clave dentro del código. La clave que firma las sesiones se crea sola, aleatoria, la primera vez y se guarda en `storage/private/.secret_key` (en Docker, en el volumen `archivos`); `.gitignore` bloquea `.env`, `.env.*`, `.secret_key`, `.pem`, `.key`, `.crt`. Si alguna vez copió una clave real a un archivo y la subió, cámbiela: lo que entra a Git queda en el historial.
- **Contraseñas** con bcrypt (costo 12); nunca se devuelven en la API.
- **Todas las rutas exigen sesión** salvo iniciar sesión, registrarse, pedir clave olvidada, verificar un certificado y el health check. Además cada rol solo ve sus registros (coordinador: sus programas; tutor: sus cursos; postulante: lo suyo).
- **Cookie de sesión** HttpOnly, SameSite=Lax y `Secure` cuando se activa `COOKIE_SECURE`.
- **Límite de peticiones por IP**: 300 por minuto en general y 20 por minuto en inicio de sesión, registro y clave olvidada (responde 429). Además la cuenta se bloquea 5 intentos fallidos.
- **Contra bots**: ese límite y un campo trampa oculto en el registro.
- **Archivos subidos**: se revisa el contenido real (no solo la extensión), se rechazan HTML, SVG, scripts y ejecutables, el tipo que se declara al descargar sale de la extensión y se descargan como adjunto.
- **Encabezados de seguridad** (CSP, nosniff, no incrustar en otros sitios, sin caché de datos personales) en la API y en Nginx. Archivos ocultos (`.env`, `.git`) no se sirven.
- **Documentación de la API (/docs)** apagada en el servidor; solo en desarrollo.
- **Consultas SQL** siempre con parámetros (SQLAlchemy), sin armar SQL con texto del usuario; entradas validadas con Pydantic y cédula con dígito verificador.
- **HTTPS**: el código está listo. Cuando TI publique el sitio con certificado, en `.env` ponga `COOKIE_SECURE=true` y `FORZAR_HTTPS=true` (redirige a https y envía HSTS) y active la línea `Strict-Transport-Security` de `frontend/nginx.conf`.

Revisar de vez en cuando las dependencias: `cd backend && pip install pip-audit && pip-audit -r requirements.txt` y `cd frontend && npm audit --omit=dev`.

## Pruebas automáticas

Con el entorno del backend activado:

```powershell
cd backend
pytest -v
```

No necesitan SQL Server ni tocan tus datos: cada prueba crea una base temporal vacía con un escenario pequeño
(dos maestrías con su coordinador, su tutor, un curso y postulantes). Tardan menos de un minuto.

| Archivo | Qué comprueba |
|---|---|
| `test_flujo.py` | El camino completo del postulante: registro, perfil, inscripción, entrega, corrección, calificación, certificado y aprobación, con el aviso que llega a cada persona. Y las reglas: una sola maestría, nota mínima 70, documentos pendientes, sin entregas tardías, intentos agotados, convocatoria cerrada, puntos del curso. |
| `test_permisos.py` | Que cada rol vea y haga solo lo suyo (postulante, tutor, coordinador de otra maestría, administrador). |
| `test_riesgo.py` | El semáforo (verde, amarillo, rojo), que las alertas se abran y se cierren solas, y que los recordatorios lleguen una sola vez. |
| `test_reportes.py` | Informe individual, matriz y trazabilidad en PDF y Excel, con logo y letra Times, y solo con los postulantes de cada rol. |
| `test_programas.py` | Editar y desactivar programas: solo administrador o el coordinador del programa, el código no cambia, no se desactiva con convocatorias abiertas, un programa inactivo no recibe convocatorias y todo queda en la bitácora. |
| `test_dashboard.py` | El panel del postulante abre cada actividad, y los gráficos (por programa, avance de 25 en 25, actividades, fechas y seguimientos por tutor) salen de los datos y respetan lo que ve cada rol. |
| `test_correos.py` | Que los avisos salgan por correo (sin TLS, como Mailpit) y sigan en la campana, que un servidor de correo caído no rompa la acción y se reintente, y que con los correos apagados no se intente enviar nada. |
| `test_seguridad.py` | Bloqueo tras 5 intentos, aviso de posible ataque, acceso desde un lugar nuevo, accesos denegados y cambios de administración. |
| `test_clave.py` | Contraseña olvidada: el administrador recibe el aviso (con enlace a Usuarios), un solo aviso por persona, tope por IP, la respuesta no revela si el correo existe y la persona entra con la contraseña temporal. |
| `test_grupos.py` | Actividades grupales: crear, entrar y salir de un grupo, tamaño según el parámetro, un solo grupo por curso, permisos, la entrega que llega a todos, la nota para todo el grupo (y al recalificar), grupo fijo tras entregar, compañero con proceso cerrado y que no se pueda cambiar una actividad con entregas. |
| `test_admin_inicial.py` | El primer administrador de un servidor: se crea con datos válidos, rechaza correos, cédulas y contraseñas malas, y no repite cuentas. |
| `test_backend.py` | Contraseñas, sesión, cédula y que ninguna ruta quede abierta sin iniciar sesión. |

**Contra SQL Server (opcional):** crea una base vacía con "prueba" en el nombre y apunta las pruebas a ella.
Las pruebas borran y crean las tablas de esa base; nunca tocan `app_maestria`.

```powershell
sqlcmd -S "." -C -E -Q "CREATE DATABASE app_maestria_pruebas"
$env:TEST_DATABASE_URL = "mssql+pyodbc:///?odbc_connect=DRIVER%3D%7BODBC+Driver+18+for+SQL+Server%7D%3BServer%3Dlocalhost%3BDatabase%3Dapp_maestria_pruebas%3BTrusted_Connection%3Dyes%3BTrustServerCertificate%3Dyes%3B"
pytest -v
```

---

## Dejar la app en un servidor con Docker

Docker es la forma más simple de llevar la base de datos y la app a un servidor: es lo mismo que corres en tu computadora,
empacado. En el servidor **no** se instala SQL Server, Python ni Node: solo Docker. Pasos (servidor Linux, por ejemplo Ubuntu):

1. **Instalar Docker** en el servidor, siguiendo https://docs.docker.com/engine/install/ubuntu/ (incluye `docker compose`).
2. **Bajar el proyecto:**

   ```bash
   git clone https://github.com/swariggg/maestria.git
   cd maestria
   ```

3. **Crear las claves** (el archivo `.env` nunca se sube a GitHub):

   ```bash
   cp .env.docker.example .env
   nano .env
   ```

   Cambia `DB_CLAVE` por una contraseña larga, `SECRET_KEY` por una frase larga y aleatoria (por ejemplo la que
   da `openssl rand -hex 32`) y **deja `DATOS_DE_PRUEBA=0`**. Con `0` la base nace con solo los roles: no se crea ninguna
   cuenta de ejemplo, así que no queda ningún usuario con la contraseña `Demo2026!`. Con `1` (el valor para probar en tu
   computadora) sí se cargan.
   Pon también los datos del **correo real** que entregue TI (`SMTP_SERVER`, `SMTP_PORT`, `SMTP_TLS=true`, `SMTP_USER`,
   `SMTP_PASSWORD`, `SMTP_FROM`). Si los dejas como vienen, los correos se quedan en Mailpit y no le llegan a nadie.
4. **Encender todo:**

   ```bash
   docker compose up -d --build
   ```

   La primera vez crea las tablas y los roles solos. `restart: unless-stopped` hace que todo vuelva a encenderse si el servidor se reinicia.
5. **Crear el primer administrador** (pide correo, nombre, cédula y contraseña; la contraseña no se ve al escribirla):

   ```bash
   docker compose exec backend python -m app.crear_admin
   ```

6. Abre `http://IP-DEL-SERVIDOR:8080` (o el puerto de `PUERTO_WEB`), inicia sesión con ese administrador y crea los
   coordinadores y tutores en **Usuarios**.

**Qué queda abierto al exterior:** solo la página (el puerto `PUERTO_WEB`). La base de datos escucha únicamente dentro del
servidor (`127.0.0.1:14330`), así que nadie puede conectarse a ella desde fuera.

**Ponle HTTPS antes de usarla de verdad.** Sin HTTPS las contraseñas viajan sin cifrar. Lo normal es que el área de
tecnología de la UIDE ponga la app detrás de su certificado (un proxy inverso) o le dé uno al servidor; la app ya entiende
ese proxy y guarda la IP real de cada persona para la sección **Seguridad**.

**Actualizar la app cuando haya cambios** (los datos se conservan y las tablas nuevas se agregan solas):

```bash
git pull
docker compose up -d --build
```

**Respaldo en el servidor.** Todo vive en dos lugares de Docker: la base (`datos_sql`) y los archivos que suben las personas (`archivos`).

```bash
# 1. Copia de la base de datos, y sacarla del contenedor
docker compose exec db bash -c "mkdir -p /var/opt/mssql/backup && /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P \"\$MSSQL_SA_PASSWORD\" -C -Q \"BACKUP DATABASE [app_maestria] TO DISK = N'/var/opt/mssql/backup/app_maestria.bak' WITH INIT\""
docker compose cp db:/var/opt/mssql/backup/app_maestria.bak ./respaldo-$(date +%F).bak

# 2. Copia de los archivos subidos (evidencias, documentos, fotos)
docker run --rm -v maestria_archivos:/datos -v "$PWD":/copia alpine tar czf /copia/archivos-$(date +%F).tar.gz -C /datos .
```

Guarda esos dos archivos fuera del servidor. Conviene programarlo (por ejemplo con `cron`) y probar una restauración al menos una vez.
No uses `docker compose down -v` en el servidor: borra la base.

---

## Respaldo de la base de datos

Sin Docker:

```powershell
sqlcmd -S "." -C -E -Q "BACKUP DATABASE [app_maestria] TO DISK = N'C:\respaldos\app_maestria.bak' WITH INIT"
```

Para restaurar:

```powershell
sqlcmd -S "." -C -E -Q "ALTER DATABASE [app_maestria] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; RESTORE DATABASE [app_maestria] FROM DISK = N'C:\respaldos\app_maestria.bak' WITH REPLACE; ALTER DATABASE [app_maestria] SET MULTI_USER;"
```

La carpeta (`C:\respaldos`) debe existir y SQL Server debe poder escribir en ella.
Con Docker, los datos viven en el volumen `datos_sql`: se conservan al apagar y solo se borran con `docker compose down -v`.

---

## Carpetas del proyecto

```
docker-compose.yml   Arranque con Docker (base, backend y pantallas)
.env.docker.example  Claves de Docker (se copia como .env)
database/    Scripts de SQL Server (tablas y datos de prueba) y docker-init.sh, que los corre en Docker
backend/     API en FastAPI (Dockerfile para Docker)
  app/api/       Rutas de la API, una por tema (programas, evidencias, seguridad...)
  app/services/  Reglas del negocio: avance, riesgo, avisos, reportes, seguridad
  app/crear_admin.py  Crea el primer administrador de un servidor
  app/models/    Tablas de la base de datos
  tests/         Pruebas automáticas
frontend/    Pantallas en React (Dockerfile y nginx.conf para Docker)
  src/pages/            Una pantalla por sección
  src/components/       Piezas que se repiten (semáforo, campana, lista de ciudades...)
  src/components/henry/ Henry, la mascota, y sus animaciones
docs/        Documento técnico, evidencias e imágenes de apoyo
storage/     Archivos que suben los usuarios (no se suben a git)
```

---

## Pendiente de respuesta de la UIDE

- Actividades grupales: ya están hechas con la regla que se definió (nota para todo el grupo, grupos de unas 3 personas). Conviene confirmar con la UIDE si coincide con su forma de trabajar.
- Inicio de sesión con la cuenta institucional de Microsoft y conexión con el correo institucional.
- Privacidad: confirmar con la UIDE quién es la responsable del tratamiento de los datos, el correo de contacto para derechos sobre datos personales, cuánto tiempo se conservan los datos
  y la base legal. Hoy la política dice que la UIDE es la responsable y que los datos se conservan mientras dure el proceso y lo que la UIDE necesite.
