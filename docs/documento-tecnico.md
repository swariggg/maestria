---
titulo: "Plataforma de Gestión y Seguimiento de Cursos Preparatorios de Maestrías (APP Maestría UIDE): documentación técnica"
autores: "[Nombres y apellidos de los integrantes del equipo]"
institucion: "Universidad Internacional del Ecuador (UIDE)"
curso: "[Nombre de la asignatura]"
docente: "[Nombre del docente]"
fecha: "20 de diciembre de 2026"
---

# Resumen

Este documento describe la arquitectura, los módulos, los roles, el modelo de datos y las principales decisiones de implementación de APP Maestría. Es una plataforma web que gestiona los cursos preparatorios de los postulantes a las maestrías de la Universidad Internacional del Ecuador (UIDE) y les da seguimiento. La solución es un monolito modular. El backend en FastAPI expone una API REST organizada en 22 módulos, el frontend en React 18 se sirve con Nginx y los datos se guardan en SQL Server 2022. Todo se levanta con Docker Compose. La plataforma controla el acceso por rol y por alcance (administrador, coordinador, tutor y postulante). También registra la trazabilidad de cada acción, calcula el avance y el nivel de riesgo a partir de los datos almacenados y envía avisos dentro de la aplicación y por correo electrónico, con recordatorios a 15, 10, 5, 3 y 1 días del vencimiento. Además, genera reportes en PDF y Excel en el momento en que se piden. La calidad se verificó con 104 pruebas automáticas y con un recorrido de 81 pantallas en escritorio y celular.

*Palabras clave:* gestión académica, seguimiento de postulantes, trazabilidad, FastAPI, React, control de acceso basado en roles.

# Introducción

La admisión a las maestrías de la UIDE incluye cursos preparatorios. En ellos, cada postulante entrega actividades y proyectos dentro de plazos definidos, y un tutor revisa su avance y lo contacta cuando hace falta. Antes de esta plataforma, ese seguimiento dependía de registros manuales, lo que dificultaba saber quién estaba en riesgo de incumplir y demostrar qué se había hecho con cada caso.

El objetivo del proyecto es una plataforma web integrada para gestionar, monitorear y dar seguimiento al proceso de cursos preparatorios. La plataforma debe garantizar la trazabilidad de las actividades de administradores, coordinadores, tutores y postulantes. Este documento explica cómo está construida la solución y por qué se tomó cada decisión técnica, para que otro equipo pueda mantenerla o desplegarla.

# Arquitectura

## Visión general

La aplicación sigue una arquitectura cliente-servidor de tres capas, desplegada como un **monolito modular** (ver Figura 1). El navegador carga la interfaz en React, que se comunica con el backend solo mediante la API `/api/v1` en formato JSON. El backend concentra la lógica de negocio en servicios de dominio y persiste los datos en SQL Server. Los archivos que suben los usuarios se guardan en una carpeta privada del servidor, fuera de la carpeta pública. Un planificador interno ejecuta las tareas periódicas: evalúa el riesgo cada 30 minutos, revisa los recordatorios de vencimiento cada hora y reintenta los correos no enviados cada 15 minutos.

![Arquitectura general de APP Maestría](img/arq.png "Elaboración propia. Cada caja es un contenedor o componente del despliegue con Docker Compose.")

## Componentes y tecnologías

Tabla: Tecnologías utilizadas en cada capa

| Capa | Tecnología | Uso en el proyecto |
|---|---|---|
| Interfaz | React 18, Vite 5, lucide-react | Pantallas por rol, gráficos en HTML/CSS, mascota Henry en SVG |
| Servidor web | Nginx | Sirve la compilación del frontend y reenvía `/api` al backend |
| API | FastAPI, Pydantic 2 | 22 routers, validación de datos y documentación OpenAPI |
| Acceso a datos | SQLAlchemy 2 (síncrono), pyodbc | Modelo de 35 tablas y consultas por alcance |
| Base de datos | SQL Server 2022 | Datos de usuarios, programas, cursos, evidencias y seguimientos |
| Tareas programadas | APScheduler | Riesgo, recordatorios, cierre de inscripciones y reintento de correos |
| Reportes | ReportLab, openpyxl | PDF con logo y letra Times New Roman 12, y Excel |
| Correo | SMTP (Mailpit en pruebas) | Copia por correo de cada aviso de la campana |
| Seguridad | PyJWT, bcrypt | Sesión firmada en cookie HttpOnly y contraseñas con costo 12 |
| Despliegue | Docker Compose | Cinco servicios: base, inicialización, backend, frontend y Mailpit |
| Pruebas | pytest, Playwright | 104 pruebas de backend y recorrido visual por rol |

## Flujo de una evidencia

La Figura 2 resume la interacción entre los módulos cuando un postulante entrega una evidencia. El mismo patrón se repite en los demás procesos. Una acción del usuario pasa por las validaciones del backend, se guarda con su registro de auditoría, dispara los avisos que correspondan y actualiza los indicadores que se calculan a partir de los datos.

![Secuencia de entrega y revisión de una evidencia](img/flujo.png "Elaboración propia.")

# Módulos

Cada módulo de negocio tiene un router en `backend/app/api/v1/` y, cuando su lógica es compartida, un servicio en `backend/app/services/`. La Tabla 2 relaciona los módulos con las partes del enunciado del proyecto.

Tabla: Módulos de la aplicación

| Módulo (router) | Responsabilidad | Parte |
|---|---|---|
| `auth`, `users`, `profile` | Registro, inicio de sesión, contraseña olvidada, usuarios, perfil y foto | 1 y 2 |
| `programs` | Programas (crear, editar, desactivar) y convocatorias con fechas y estados | 1 |
| `courses`, `materials`, `groups` | Cursos, actividades y proyectos, ponderaciones, rúbricas, plantillas, materiales y grupos | 1 |
| `enrollments`, `documents` | Inscripción, documentos de requisito, retiro e historial | 2 |
| `evidences`, `evaluations`, `board` | Carga de evidencias con versiones, revisión con rúbrica y tablero del postulante | 2 |
| `certificates` | Certificado de cada curso y su verificación por el tutor | 2 |
| `applicants`, `followups`, `tutors` | Ficha del postulante, bitácora de seguimientos y compromisos | 3 |
| `risks`, `notifications` | Alertas de riesgo, derivación y campana de avisos | 4 |
| `dashboard` | Indicadores y gráficos por rol | 5 |
| `reports` | Informe individual, matriz consolidada y trazabilidad en PDF y Excel | 6 |
| `audit`, `configuration` | Bitácora y alertas de seguridad, y parámetros del sistema | 7 |

Los servicios más importantes son `progress_service` (avance y estado del proceso), `risk_engine` (semáforo y alertas), `graficos` (datos del dashboard), `notification_service` y `process_emails` (avisos y correos), `history_service` (historial cronológico) y `report_generator` (reportes).

# Roles y permisos

El control de acceso combina dos niveles. El primero es **por rol** (RBAC): cada ruta declara qué roles la pueden usar con la dependencia `require_roles`. El segundo es **por alcance** (ABAC): aun con el rol correcto, cada usuario solo ve los datos que le corresponden. Un coordinador ve solo los programas que tiene asignados, un tutor solo a los postulantes de sus cursos y un postulante solo sus propios datos. Las funciones `verify_program_access` y `verify_applicant_access` aplican esta regla en el backend. El menú del frontend oculta lo que el rol no puede usar, pero la protección real está en la API. Toda ruta responde 401 sin sesión y 403 fuera del alcance, y los accesos denegados quedan en la bitácora.

Tabla: Matriz de permisos por rol

| Función | Administrador | Coordinador | Tutor | Postulante |
|---|---|---|---|---|
| Usuarios, configuración y seguridad | Sí | No | No | No |
| Programas y convocatorias | Todos | Los suyos | Ver | Su maestría |
| Cursos, actividades y ponderaciones | Todos | Los suyos | Sus cursos (actividades) | Ver |
| Inscripción, perfil y documentos | Revisar | Revisar | Ver | Propios |
| Cargar evidencias | No | No | No | Propias |
| Revisar y calificar evidencias | Sí | Sus programas | Sus cursos | No |
| Seguimientos y compromisos | Sí | Sus programas | Sus postulantes | No |
| Alertas y semáforo | Todas | Sus programas | Sus postulantes | No |
| Dashboard y gráficos | Global | Sus programas | Sus cursos | Su avance |
| Reportes PDF y Excel | Todos | Sus programas | Sus postulantes | No |

# Modelo de datos

La base de datos tiene 35 tablas en SQL Server. Los scripts `database/01_create_schema.sql` (estructura), `database/02_roles.sql` (roles) y `database/02_seed_data.sql` (datos de prueba) la crean, y en Docker el contenedor `db-init` los ejecuta automáticamente. La Figura 3 muestra las entidades principales y sus relaciones.

![Modelo entidad-relación de las entidades principales](img/er.png "Elaboración propia. Se muestran los atributos clave de tres tablas; el resto aparece solo con su nombre para facilitar la lectura.")

Tabla: Tablas agrupadas por dominio

| Dominio | Tablas |
|---|---|
| Usuarios y acceso | `roles`, `usuarios`, `perfiles_postulante`, `tutores`, `coordinadores_programa`, `tutores_programa` |
| Estructura académica | `programas`, `convocatorias`, `requisitos_convocatoria`, `cursos_preparatorios`, `actividades_curso`, `plantillas_actividad`, `criterios_evaluacion`, `materiales_curso`, `grupos_curso`, `miembros_grupo` |
| Proceso del postulante | `inscripciones`, `asignaciones_curso`, `asignaciones_tutor`, `documentos_postulante` |
| Evidencias | `entregas_evidencia`, `versiones_evidencia`, `evaluaciones_evidencia`, `puntajes_criterio` |
| Seguimiento y riesgo | `seguimientos_postulante`, `compromisos_seguimiento`, `reglas_riesgo`, `alertas_riesgo` |
| Avisos y correos | `plantillas_notificacion`, `notificaciones_cola`, `registros_intento_envio` |
| Trazabilidad y operación | `registros_auditoria`, `configuracion_sistema`, `registros_ejecucion_job`, `integraciones_simuladas` |

Las tablas de evidencias guardan cada envío como una **versión** independiente, con el nombre original, una ruta privada con nombre aleatorio, el tipo MIME, el tamaño, la huella SHA-256, la fecha y hora de carga y la marca de entrega tardía. La evaluación de cada versión registra al responsable, la nota, el resultado (aprobado, requiere corrección o rechazado), las observaciones y la fecha de revisión. Así se cumple lo que pide la Parte 2 sin sobrescribir el historial.

# Lógica principal

## Avance y aprobación

El porcentaje de avance se calcula con las actividades aprobadas sobre el total de actividades obligatorias de los cursos del postulante (`progress_service.calcular_avance`). Un curso se aprueba con 70 de 100 puntos. El proceso pasa a **APROBADO** de forma automática cuando todos los cursos tienen su certificado verificado y la documentación está completa. El porcentaje nunca se escribe a mano.

## Clasificación de riesgo

El motor de riesgo (`risk_engine`) evalúa a cada postulante en marcha cada 30 minutos y después de cada acción relevante. Los criterios se configuran en la sección Configuración y se muestran en el propio dashboard:

- **Riesgo alto (rojo):** N días sin actividad (7 por defecto), N contactos seguidos sin respuesta (2 por defecto) o una actividad obligatoria vencida sin entregar.
- **Riesgo medio (amarillo):** actividades sin entregar que vencen en N días o menos (5 por defecto), avance por debajo de lo esperado para la fecha o compromisos vencidos.
- **Riesgo bajo (verde):** avance adecuado y entregas dentro de los plazos.

Las alertas se abren solas cuando aparece una condición y se cierran solas cuando desaparece. El coordinador o el tutor también puede resolverlas o derivarlas a otra persona dejando la acción tomada.

## Notificaciones, recordatorios y correos

Cada evento importante crea un aviso en la tabla `notificaciones_cola`: registro, inscripción, carga de documentos o evidencias, aprobación o rechazo, alertas y certificados. El aviso se muestra en la campana y, con `ENVIAR_CORREOS=true`, también se envía por SMTP. Cada intento de envío queda en `registros_intento_envio`. Si el servidor de correo no responde, la acción del usuario no falla y el correo se reintenta hasta tres veces. Los recordatorios de vencimiento se envían a 15, 10, 5, 3 y 1 días del plazo, solo a quien no ha entregado. Para no duplicarlos, cada recordatorio lleva una clave única por actividad, destinatario y día (`RECORDATORIO_VENCIMIENTO_{actividad}_{días}D`). En Docker los correos llegan a Mailpit, que permite verlos sin escribir a personas reales.

## Historial y trazabilidad

La trazabilidad no depende de registros manuales. Cada operación escribe en `registros_auditoria` quién la hizo, qué acción, sobre qué entidad, los datos anteriores y nuevos, la IP y la fecha. El historial cronológico de cada postulante (`history_service`) reúne en una sola línea de tiempo su inscripción, entregas, calificaciones, documentos, seguimientos, cambios de estado, alertas y avisos o correos, con el responsable de cada uno.

## Dashboard e indicadores

El endpoint `GET /dashboard/stats` calcula en cada consulta los ocho indicadores del enunciado y los datos de los gráficos (`services/graficos.py`), según el alcance del usuario. Los gráficos muestran:

- la distribución de postulantes por programa;
- el avance agrupado de 25 en 25 %;
- el cumplimiento de fechas (a tiempo, tarde, vencidas sin entregar y en plazo);
- los seguimientos por tutor, con y sin respuesta;
- el estado de cada actividad: completada, en revisión, por corregir, por entregar o vencida.

Se dibujan con HTML y CSS, sin librerías. Cada parte lleva su número y su nombre, así el color nunca es la única pista.

## Reportes

Los reportes se generan en el momento con los datos almacenados:

- el **informe individual** en PDF;
- la **matriz consolidada** en Excel y PDF, con nombre, programa, fecha de inscripción, % de avance, días pendientes, tutor, número de seguimientos, estado y riesgo;
- el **informe de trazabilidad** en PDF y Excel.

Todos llevan el logo de la UIDE y la fecha de generación, y su descarga queda en la bitácora.

# Seguridad

Las medidas siguen las recomendaciones de OWASP Foundation (2021a, 2021b):

- Las contraseñas se guardan con bcrypt, costo 12 (Provos y Mazières, 1999). Las cuentas se bloquean tras 5 intentos fallidos.
- La sesión es un JWT firmado (Jones et al., 2015) en una cookie HttpOnly. La clave de firma se genera la primera vez y no está en el código.
- La API tiene límite de peticiones por IP, encabezados de seguridad, HTTPS obligatorio configurable con HSTS y la documentación `/docs` apagada en producción.
- Los archivos se validan por su firma real, no solo por la extensión. Se rechazan HTML, SVG y ejecutables, y se guardan con un nombre aleatorio en una carpeta privada. Solo se descargan con sesión y permiso.
- La sección Seguridad muestra al administrador las cuentas bloqueadas, las IP con muchos fallos, los accesos denegados repetidos y los accesos desde lugares nuevos.
- El tratamiento de datos personales se explica en las páginas de privacidad, términos y cookies, de acuerdo con la Ley Orgánica de Protección de Datos Personales (Asamblea Nacional del Ecuador, 2021).
- La interfaz se revisó con criterios de accesibilidad de WCAG 2.2 (World Wide Web Consortium [W3C], 2023): contraste, foco visible, navegación con teclado y etiquetas en los campos.

# Calidad y validación

El backend tiene 104 pruebas automáticas con pytest. Corren sobre una base temporal, así que no tocan los datos reales. Cubren el flujo completo del postulante, los permisos de cada rol, el riesgo y los recordatorios, los reportes, el dashboard, los programas, los correos, los grupos y la seguridad. Además, se recorrieron con Playwright las 81 pantallas de los cinco tipos de usuario, en escritorio (1440 px) y celular (390 px), y se analizaron con Impeccable para detectar problemas de diseño y contraste. El documento *Evidencias de validación* relaciona cada uno de los 12 puntos de la Parte 7 con sus pruebas, capturas y reportes generados.

# Ejecución y despliegue

Con Docker instalado, un solo comando levanta los cinco servicios:

```
docker compose up -d --build
```

La aplicación queda en `http://localhost:8080` y la bandeja de correos de prueba en `http://localhost:8025`. Para desarrollo sin Docker, el backend se inicia con `fastapi dev` y el frontend con `npm run dev`. El archivo `README.md` del repositorio detalla las variables de entorno, las cuentas de prueba, cómo correr las pruebas y cómo pasar a un servidor real: datos de prueba apagados, primer administrador, HTTPS y correo institucional.

# Decisiones de implementación

Tabla: Principales decisiones técnicas

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Monolito modular | Microservicios | Una sola base muy relacionada y un equipo pequeño. Los módulos están separados por router y servicio, y se podrían extraer después (Fowler, 2015). |
| FastAPI con SQLAlchemy síncrono | Django, o backend asíncrono | Validación con Pydantic, OpenAPI automático y código sencillo de probar |
| SQL Server 2022 | PostgreSQL | Es el motor que usa la institución. Las pruebas corren también en SQLite. |
| React sin enrutador | React Router | Las pantallas dependen del rol. Un estado de pestaña con `history.pushState` basta y conserva el botón atrás. |
| Sesión en cookie HttpOnly | Token solo en `localStorage` | Reduce la exposición del token a scripts del navegador |
| Avance, riesgo e indicadores calculados | Campos escritos a mano | El enunciado pide que salgan de los datos almacenados. Así no se desincronizan. |
| Versiones de evidencia | Reemplazar el archivo | Conserva cada intento, su fecha y su revisión para la trazabilidad |
| Avisos en la app y por correo | Solo correo | La campana funciona sin servidor de correo. Mailpit permite demostrar los correos sin enviar a personas reales. |
| Gráficos en HTML y CSS | Librería de gráficos | Menos dependencias y control total de accesibilidad y colores de marca |
| Docker Compose | Instalación manual | El mismo entorno en cualquier equipo, con un solo comando |

# Limitaciones y trabajo futuro

- El inicio de sesión con la cuenta institucional de Microsoft y el correo de la UIDE dependen de credenciales que entrega el área de TI. El código ya admite cambiar el servidor SMTP por configuración.
- El certificado HTTPS lo pone TI al publicar el sitio. La aplicación ya tiene las opciones `COOKIE_SECURE` y `FORZAR_HTTPS`.
- Los archivos y la base no están cifrados en reposo. Se recomienda usar el cifrado de SQL Server (TDE) y un disco cifrado en el servidor.
- El límite de peticiones guarda su conteo en memoria. Con varias instancias del backend convendría un almacén compartido.

# Referencias

American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7.ª ed.). https://doi.org/10.1037/0000165-000

Asamblea Nacional del Ecuador. (2021). *Ley Orgánica de Protección de Datos Personales*. Registro Oficial Suplemento 459.

Docker Inc. (s. f.). *Docker Compose documentation*. Recuperado el 20 de diciembre de 2026 de https://docs.docker.com/compose/

FastAPI. (s. f.). *FastAPI documentation*. Recuperado el 20 de diciembre de 2026 de https://fastapi.tiangolo.com/

Fowler, M. (2015, 3 de junio). *MonolithFirst*. martinfowler.com. https://martinfowler.com/bliki/MonolithFirst.html

Jones, M., Bradley, J. y Sakimura, N. (2015). *JSON Web Token (JWT)* (RFC 7519). Internet Engineering Task Force. https://doi.org/10.17487/RFC7519

Mailpit. (s. f.). *Mailpit documentation*. Recuperado el 20 de diciembre de 2026 de https://mailpit.axllent.org/

Meta Open Source. (s. f.). *React documentation*. Recuperado el 20 de diciembre de 2026 de https://react.dev/

Microsoft. (s. f.). *SQL Server documentation*. Recuperado el 20 de diciembre de 2026 de https://learn.microsoft.com/sql/sql-server/

Microsoft. (s. f.). *Playwright documentation*. Recuperado el 20 de diciembre de 2026 de https://playwright.dev/

OWASP Foundation. (2021a). *OWASP Top 10:2021*. https://owasp.org/Top10/

OWASP Foundation. (2021b). *Application Security Verification Standard 4.0.3*. https://owasp.org/www-project-application-security-verification-standard/

Provos, N. y Mazières, D. (1999). A future-adaptable password scheme. En *Proceedings of the 1999 USENIX Annual Technical Conference*. USENIX Association.

pytest-dev. (s. f.). *pytest documentation*. Recuperado el 20 de diciembre de 2026 de https://docs.pytest.org/

SQLAlchemy. (s. f.). *SQLAlchemy 2.0 documentation*. Recuperado el 20 de diciembre de 2026 de https://docs.sqlalchemy.org/en/20/

World Wide Web Consortium. (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/
