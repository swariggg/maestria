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

La app no envía correos: todos los avisos llegan a la **campana** dentro de la app.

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
| **Dashboard** | Indicadores: postulantes, cursos activos, aprobados, en riesgo, cumplimiento, pendientes y seguimientos. |
| **Mis actividades** (postulante) | Tablero de tareas por curso y agenda de la semana. Al tocar una actividad se abre ahí mismo, con su descripción y el lugar para subir el archivo. |
| **Programas y cursos** | Programas, convocatorias, cursos, actividades, puntos, fechas límite y materiales. |
| **Postulantes** | Ficha de cada postulante, semáforo de riesgo e historial de seguimientos. |
| **Alertas** | Postulantes en riesgo alto o medio y el motivo. |
| **Evidencias** | El postulante ve sus actividades por curso y las despliega para entregar (ver la sección siguiente). El tutor y la coordinación eligen al postulante, ven sus entregas y las califican. |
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

La actividad se abre con todo lo que hace falta, sin elegir nada en otra pantalla. Se puede abrir desde **Mis actividades**
(tocando la tarjeta, la agenda o el botón **Entregar ahora**, que abre la próxima que vence) o desde **Evidencias**
(se despliega en la lista del curso). Muestra:

- El título, los puntos, la fecha de entrega, el estado, los intentos usados y desde cuándo y hasta cuándo está disponible.
- **Detalles**: las instrucciones del tutor, la rúbrica (si tiene) y los formatos y el tamaño que admite.
- Si es grupal, el aviso "Recuerde que esta entrega contará para todos en su grupo...".
- Un área para **arrastrar el archivo** (o elegirlo) y el botón **Presentar tarea**. Antes de enviar revisa el formato y el tamaño.
  El botón cambia a **Enviar corrección** si el tutor la pidió, o **Enviar otro intento**.
- **Mis intentos**: cada archivo entregado con su calificación, las observaciones, la descarga y el botón **Contactar al tutor sobre esta nota**.

Si el plazo venció, el intento no se puede enviar y la actividad lo explica. Los archivos se guardan en una carpeta privada del servidor.

---

## Contraseña olvidada

La app no envía correos, así que se hace con un aviso al administrador:

1. En el inicio de sesión, la persona toca **¿Olvidaste tu contraseña?** y escribe su correo.
2. Todos los administradores reciben un aviso en la campana. Al tocarlo se abre **Usuarios**.
3. El administrador usa el botón de la llave, escribe una contraseña temporal y se la entrega por un canal seguro.
4. La persona entra con esa contraseña y la app le pide cambiarla.

La respuesta es la misma exista o no el correo (para no revelar quién tiene cuenta). Si alguien lo pide varias veces,
el administrador recibe un solo aviso cada 30 minutos, y desde una misma IP se aceptan 5 solicitudes cada 15 minutos.
Cada solicitud queda en la bitácora de **Seguridad**.

## Apelar una nota

El postulante no apela dentro de la app: se lo explica al tutor por sus medios de contacto. Para que sea fácil, junto a cada
calificación (en **Evidencias**, en la nota de cada curso y en cada actividad calificada) hay un botón **Contactar al tutor**
que lleva directo a la tarjeta del tutor del curso, con su correo, Teams, teléfono y horario de atención.

---

## Actividades grupales

Casi no se usan, pero están listas por si se necesitan. La nota es para todo el grupo.

1. En **Programas y cursos**, al crear o editar una actividad, el tutor marca **Actividad grupal**. Esa opción ya no se puede cambiar cuando hay entregas.
2. En cada curso hay una sección **Grupos**. Los postulantes crean un grupo (le ponen nombre) o entran a uno que tenga lugar, y pueden salir. Cada grupo admite hasta 3 personas; el administrador cambia ese número en **Configuración** (`INTEGRANTES_POR_GRUPO`, de 2 a 10). Cada postulante está en un solo grupo por curso.
3. Para entregar una actividad grupal hay que estar en un grupo. Cualquier integrante sube el archivo **una sola vez** y le llega a todos: cada uno lo ve en sus Evidencias y recibe un aviso en la campana.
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

### Ciudad de cada inicio de sesión (opcional y gratis)

Sin esto la sección funciona igual: compara la IP y el navegador. Con esto, además, muestra la ciudad aproximada de cada
inicio de sesión y avisa cuando alguien entra desde una ciudad nueva. Paso a paso:

1. Crea una cuenta gratuita de GeoLite en https://www.maxmind.com/en/create-account y confirma tu correo.
2. Entra a tu cuenta y abre **Download Databases** (https://www.maxmind.com/en/accounts/current/geoip/downloads).
3. En la fila de **GeoLite City**, descarga el archivo comprimido (formato `.mmdb`, GZIP) y descomprímelo
   (con 7-Zip o similar) hasta encontrar `GeoLite2-City.mmdb`.
4. Copia ese archivo a la carpeta **`geoip`** del proyecto.
5. **Con Docker:** `docker compose up -d --build` y después `docker compose restart backend`. No hay nada más que configurar.
   **Sin Docker:** `pip install -r requirements.txt` y en `backend\.env` escribe `GEOIP_DB_PATH="C:\ruta\GeoLite2-City.mmdb"`.
6. Comprueba: entra desde un celular con datos móviles y mira en **Seguridad > Bitácora completa** la ciudad de ese inicio de sesión.

Cosas que conviene saber:

- La ciudad solo se ve con **IPs públicas**, es decir, cuando la app está en un servidor y las personas entran por internet.
  Probando en tu computadora siempre aparece "Red local".
- La ciudad es aproximada: a veces es la del proveedor de internet y no la de la persona.
- MaxMind pide mantener la base al día (borrar las versiones viejas poco después de cada actualización). Repite los pasos 2 a 5
  cada mes, o instala su programa `geoipupdate` en el servidor con tu clave de licencia (la creas en la misma cuenta).
- El archivo `.mmdb` **no se sube a GitHub**: ya está en el `.gitignore`.

---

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
geoip/       Aquí va GeoLite2-City.mmdb si quieres ver la ciudad de cada acceso (no se sube a git)
storage/     Archivos que suben los usuarios (no se suben a git)
```

---

## Pendiente de respuesta de la UIDE

- Actividades grupales: ya están hechas con la regla que se definió (nota para todo el grupo, grupos de unas 3 personas). Conviene confirmar con la UIDE si coincide con su forma de trabajar.
- Inicio de sesión con la cuenta institucional de Microsoft y conexión con el correo institucional.
