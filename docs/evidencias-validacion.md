---
titulo: "Plataforma de Gestión y Seguimiento de Cursos Preparatorios de Maestrías (APP Maestría UIDE): evidencias de validación"
autores: "[Nombres y apellidos de los integrantes del equipo]"
institucion: "Universidad Internacional del Ecuador (UIDE)"
curso: "[Nombre de la asignatura]"
docente: "[Nombre del docente]"
fecha: "21 de diciembre de 2026"
---

# Resumen

Este documento reúne las evidencias de que APP Maestría cumple los 12 puntos de validación de la Parte 7 del enunciado del proyecto. Para cada punto se indica qué se probó, con qué datos, qué prueba automática lo respalda y qué se observó en la aplicación. Las evidencias son de tres tipos: 104 pruebas automáticas con pytest, que pasaron todas; capturas de pantalla tomadas con Playwright mientras cuatro roles distintos usaban la aplicación; y los reportes PDF y Excel generados por la propia plataforma. También se muestra cómo cambian los indicadores del dashboard después de que un tutor califica una evidencia y registra un seguimiento, lo que demuestra que los valores se calculan con los datos almacenados.

*Palabras clave:* validación, pruebas automáticas, trazabilidad, control de acceso, evidencias.

# Método

## Entorno de prueba

Las pruebas se hicieron el 21 de diciembre de 2026 sobre la versión del repositorio con los gráficos del dashboard y la edición de programas. Se usó una base de datos de demostración creada para esta validación, sin datos de personas reales:

- Dos maestrías: Inteligencia Artificial (MIA) con siete postulantes y Ciberseguridad (MCS) con tres.
- Un administrador, dos coordinadores (uno por maestría), dos tutores y un postulante nuevo sin inscripción.
- Entregas calificadas, entregas pendientes de revisión, una entrega fuera de plazo, seguimientos con y sin respuesta y una postulante sin actividad durante diez días.

El backend se ejecutó con FastAPI y el frontend con Vite. Los correos se enviaron a Mailpit, una bandeja de prueba que recibe los mensajes sin entregarlos a nadie (Mailpit, s. f.). Las capturas se tomaron con Playwright en un navegador Chromium a 1366 × 800 píxeles (Microsoft, s. f.). Las pruebas automáticas corren con pytest sobre una base temporal en SQLite que se crea y se borra en cada ejecución (pytest-dev, s. f.).

## Cómo leer las evidencias

Cada punto tiene tres partes: lo que se esperaba según el enunciado, las pruebas automáticas que lo verifican y lo que se observó al usar la aplicación. Los nombres de las pruebas están escritos en español y describen lo que comprueban, por ejemplo `test_cada_tutor_ve_solo_a_los_postulantes_de_sus_cursos`.

# Resumen de resultados

Tabla: Resultado de los 12 puntos de validación de la Parte 7

| N.º | Punto de validación | Pruebas automáticas | Evidencia en la aplicación | Resultado |
|---|---|---|---|---|
| 1 | Registro e inicio de sesión | test_flujo, test_backend, test_admin_inicial, test_clave | Figuras 1 a 3 | Cumple |
| 2 | Control de acceso por rol | test_permisos (9), test_programas, test_backend | Tabla 2, Figuras 4 y 5 | Cumple |
| 3 | Programas, convocatorias y cursos | test_programas (6), test_flujo | Figuras 6 y 7 | Cumple |
| 4 | Inscripción del postulante | test_flujo | Figuras 8 y 9 | Cumple |
| 5 | Carga y revisión de evidencias | test_flujo, test_grupos, test_proteccion | Figuras 10 a 13 | Cumple |
| 6 | Registro de seguimientos | test_riesgo, test_reportes | Figuras 14 y 15 | Cumple |
| 7 | Historial y trazabilidad | test_permisos, test_seguridad, test_reportes | Figura 16 | Cumple |
| 8 | Cálculo del avance | test_flujo | Figuras 17 y 18 | Cumple |
| 9 | Clasificación de riesgo | test_riesgo (10) | Figura 19 | Cumple |
| 10 | Notificaciones y alertas | test_correos (3), test_riesgo, test_flujo | Figuras 20 y 21 | Cumple |
| 11 | Dashboard con datos reales | test_dashboard (2) | Tabla 3, Figuras 22 y 23 | Cumple |
| 12 | Reportes en PDF y Excel | test_reportes (9) | Figuras 24 a 27 | Cumple |

# Evidencias por punto

## 1. Registro e inicio de sesión

**Qué se esperaba.** Un postulante crea su cuenta con datos válidos, el sistema rechaza datos incorrectos y cada usuario entra con su correo y contraseña.

**Pruebas automáticas.** `test_el_registro_valida_cedula_clave_y_consentimiento` rechaza una cédula ecuatoriana inválida, una contraseña débil y el registro sin aceptar el tratamiento de datos. `test_la_contrasena_se_guarda_cifrada_y_solo_la_correcta_entra` comprueba que la contraseña se guarda con bcrypt. `test_un_token_vencido_o_alterado_no_sirve` comprueba que una sesión falsificada no entra. `test_cinco_claves_equivocadas_bloquean_la_cuenta_y_avisan_al_administrador` y las seis pruebas de `test_clave` cubren el bloqueo y la contraseña olvidada.

**Lo observado.** La pantalla de inicio pide correo y contraseña (Figura 1) y el registro valida cada campo antes de enviar (Figura 2). Al entrar, cada rol ve su propio dashboard (Figura 3).

![Pantalla de inicio de sesión](evidencias/01-login.png "Captura de la aplicación con datos de demostración.")

![Formulario de registro de postulante](evidencias/01-registro.png "El registro exige cédula válida, contraseña de 8 caracteres con letra y número y aceptar el tratamiento de datos.")

![Dashboard del coordinador después de iniciar sesión](evidencias/01-dashboard-coordinador.png "La portada usa la foto del campus a todo el ancho con el título centrado.")

## 2. Control de acceso por rol

**Qué se esperaba.** Cada rol ve y hace solo lo que le corresponde, y el acceso se limita también por alcance: un coordinador solo ve su maestría y un tutor solo ve a los postulantes de sus cursos.

**Pruebas automáticas.** Las nueve pruebas de `test_permisos` verifican, entre otras cosas, que `test_cada_coordinador_ve_solo_a_los_postulantes_de_su_maestria`, que `test_un_postulante_no_puede_subir_evidencias_a_nombre_de_otro` y que `test_cada_acceso_denegado_queda_en_la_bitacora_con_quien_y_donde`. `test_ninguna_ruta_queda_abierta_sin_iniciar_sesion` recorre las rutas de la API y comprueba que solo las públicas responden sin sesión.

**Lo observado.** Se intentaron seis acciones prohibidas directamente contra la API, sin pasar por la interfaz. Todas fueron rechazadas (Tabla 2). El menú también cambia según el rol (Figuras 4 y 5).

Tabla: Intentos de acceso no autorizado contra la API

| Caso | Método y ruta | Respuesta |
|---|---|---|
| Postulante pide la lista de usuarios | GET /api/v1/usuarios | 403 Prohibido |
| Postulante intenta crear un programa | POST /api/v1/programas | 403 Prohibido |
| Tutor intenta cambiar la configuración | PUT /api/v1/configuracion | 403 Prohibido |
| Coordinador de Ciberseguridad edita el programa de IA | PUT /api/v1/programas/1 | 403 Prohibido |
| Sin iniciar sesión pide el dashboard | GET /api/v1/dashboard/stats | 401 No autenticado |
| Postulante descarga la matriz consolidada | GET /api/v1/reportes/matriz/excel | 403 Prohibido |

![Menú del postulante](evidencias/02-menu-postulante.png "El postulante ve sus actividades, inscripción, perfil, cursos y certificados; no ve Postulantes, Alertas ni Seguridad.")

![Menú del administrador](evidencias/02-menu-admin.png "El administrador ve además Usuarios, Configuración y Seguridad.")

## 3. Programas, convocatorias y cursos

**Qué se esperaba.** El coordinador crea, edita y desactiva programas de su maestría, abre convocatorias y crea cursos con su tutor.

**Pruebas automáticas.** Las seis pruebas de `test_programas` comprueban que el coordinador edita su programa y el cambio queda en la bitácora con el valor anterior y el nuevo, que no puede tocar un programa ajeno, que un tutor no puede editar programas, que no se desactiva un programa con una convocatoria abierta y que un programa inactivo no recibe convocatorias hasta reactivarlo. `test_la_convocatoria_no_se_abre_si_un_curso_no_tiene_tutor` y `test_las_actividades_no_pueden_pasar_los_puntos_del_curso` cubren las reglas de convocatorias y cursos.

**Lo observado.** Durante la prueba se creó el programa *Maestría en Ciencia de Datos* (MCD) (Figura 6), su convocatoria MCD-2027-1 y el curso PRE-CD-01 con su tutor. Cada programa muestra los botones Editar, Desactivar y Nueva convocatoria (Figura 7). Al intentar desactivar un programa con una convocatoria abierta, la aplicación lo impide y explica por qué.

![Creación de un programa nuevo](evidencias/03-nuevo-programa.png "El código del programa no se puede cambiar después; el nombre y la descripción sí.")

![Lista de programas con opciones de edición y desactivación](evidencias/03-programas-arriba.png "Parte superior de la pantalla Programas y Cursos.")

## 4. Inscripción del postulante

**Qué se esperaba.** El postulante ve las convocatorias abiertas, se inscribe en una y queda asignado a sus cursos preparatorios.

**Pruebas automáticas.** `test_un_postulante_solo_puede_estar_en_una_maestria`, `test_no_puede_inscribirse_dos_veces_en_la_misma_convocatoria` y `test_documentacion_pendiente_no_frena_las_actividades_pero_si_la_aprobacion`.

**Lo observado.** El postulante nuevo vio las dos convocatorias abiertas (Figura 8). Al inscribirse en la de Inteligencia Artificial, la aplicación confirmó la inscripción y le asignó el curso Fundamentos de Matemática para IA (Figura 9). Esa inscripción generó un aviso en la campana y un correo.

![Convocatorias abiertas para el postulante](evidencias/04-convocatorias.png "Captura de la aplicación con datos de demostración.")

![Inscripción confirmada con su curso asignado](evidencias/04-inscrito.png "La inscripción queda en estado En curso.")

## 5. Carga y revisión de evidencias

**Qué se esperaba.** El postulante sube su evidencia dentro del plazo y con un formato permitido; el tutor la revisa, la califica y deja observaciones; cada intento queda guardado como una versión.

**Pruebas automáticas.** `test_archivo_con_formato_no_permitido_se_rechaza_y_no_cuenta_como_intento`, `test_no_se_aceptan_entregas_tardias_salvo_la_correccion_pedida`, `test_la_calificacion_no_puede_superar_los_puntos_de_la_actividad`, `test_solo_el_tutor_del_curso_califica`, `test_agotar_los_intentos_de_una_actividad_obligatoria_cierra_el_proceso` y `test_contenido_de_archivos`, que revisa la firma real del archivo y no solo su extensión. Las diez pruebas de `test_grupos` cubren las entregas grupales.

**Lo observado.** El postulante abrió la actividad Taller 1: Álgebra lineal (Figura 10), eligió un archivo PDF (Figura 11) y lo entregó; la actividad pasó a estado Entregada (Figura 12). El tutor la vio en Evidencias y la calificó con 3,4 de 4 puntos y una observación, que el postulante ve en su historial de intentos (Figura 13).

![Actividad abierta con su descripción y zona de entrega](evidencias/05-actividad-abierta.png "Se indican formatos permitidos, tamaño máximo e intentos disponibles.")

![Archivo elegido antes de presentar la tarea](evidencias/05-archivo-elegido.png "Captura de la aplicación con datos de demostración.")

![Evidencia entregada](evidencias/05-entregado.png "El mensaje confirma el intento registrado y que el tutor fue avisado.")

![Evidencia calificada por el tutor](evidencias/05-calificada.png "El intento muestra la nota, quién calificó y las observaciones.")

## 6. Registro de seguimientos

**Qué se esperaba.** El tutor registra cada contacto con el postulante con sus campos completos: medio, fecha, motivo, acción, resultado, respuesta, compromiso y próxima acción.

**Pruebas automáticas.** `test_dos_contactos_seguidos_sin_respuesta_es_riesgo_alto` y `test_compromiso_incumplido_es_riesgo_medio` usan los seguimientos para calcular el riesgo. `test_trazabilidad_en_excel_y_pdf_muestra_cada_contacto_del_tutor` comprueba que cada contacto sale en el reporte. `test_un_postulante_no_califica_ni_registra_seguimientos` comprueba el permiso.

**Lo observado.** Desde la lista de postulantes (Figura 14), el tutor abrió la bitácora de seguimientos de un postulante y registró una llamada sin respuesta (Figura 15). El contacto quedó numerado en la bitácora y subió el conteo de seguimientos sin respuesta del dashboard (ver Tabla 3).

![Gestión y seguimiento de postulantes](evidencias/06-postulantes.png "Cada fila muestra avance, estado, nivel de riesgo y acciones.")

![Bitácora de seguimientos de un postulante](evidencias/06-bitacora.png "Arriba, los contactos anteriores; abajo, el formulario del nuevo contacto.")

## 7. Historial y trazabilidad

**Qué se esperaba.** Cada acción importante queda registrada con quién la hizo, cuándo y sobre qué, y se puede consultar por postulante.

**Pruebas automáticas.** `test_los_cambios_de_administracion_guardan_el_antes_y_el_despues`, `test_la_bitacora_completa_se_puede_filtrar`, `test_cada_reporte_generado_queda_en_la_bitacora` y `test_la_solicitud_queda_en_la_bitacora`.

**Lo observado.** El historial de un postulante muestra, en orden, la inscripción, cada evidencia y versión, la calificación, los contactos del tutor, las alertas y los avisos y correos enviados, con su fecha y su autor (Figura 16). Se puede filtrar por tipo de evento.

![Historial completo de un postulante](evidencias/07-historial.png "Las pestañas filtran por accesos y correos, calificaciones, evidencias, alertas, inscripción y seguimientos.")

## 8. Cálculo del avance

**Qué se esperaba.** El avance se calcula con las actividades aprobadas y las notas guardadas, no se escribe a mano.

**Pruebas automáticas.** `test_flujo_completo_desde_el_registro_hasta_aprobar_el_preparatorio` recorre el proceso hasta la aprobación y comprueba el avance en cada paso. `test_curso_con_nota_menor_a_70_no_se_aprueba_ni_emite_certificado` comprueba la regla de aprobación.

**Lo observado.** La ficha del postulante muestra el avance por curso y cada actividad con su estado (Figura 17). El postulante ve su propio avance en Mis actividades: al aprobar sus dos actividades llegó al 100 % (Figura 18).

![Ficha del postulante con su avance por curso](evidencias/08-ficha.png "Vista del tutor.")

![Avance del postulante en Mis actividades](evidencias/08-mi-avance.png "Vista del postulante.")

## 9. Clasificación de riesgo

**Qué se esperaba.** El sistema clasifica a cada postulante en riesgo bajo, medio o alto según reglas configurables y avisa al tutor.

**Pruebas automáticas.** Las diez pruebas de `test_riesgo`. Entre ellas: `test_siete_dias_sin_avanzar_es_riesgo_alto_y_avisa_al_tutor`, `test_actividad_vencida_sin_entregar_es_riesgo_alto`, `test_la_alerta_se_cierra_sola_cuando_el_postulante_vuelve_a_entregar` y `test_el_administrador_cambia_los_dias_de_inactividad_y_la_regla_lo_respeta`.

**Lo observado.** Con los datos de demostración, la evaluación de riesgo dejó dos postulantes en riesgo alto y ocho en riesgo bajo. La pantalla Alertas de Riesgo muestra la alerta abierta, su motivo y las acciones para resolverla o derivarla (Figura 19).

![Alertas de riesgo del coordinador](evidencias/09-alertas.png "La alerta indica dos intentos de contacto consecutivos sin respuesta.")

## 10. Notificaciones y alertas

**Qué se esperaba.** Los usuarios reciben avisos por los eventos importantes y recordatorios antes de cada vencimiento, por la aplicación y por correo, sin duplicados.

**Pruebas automáticas.** `test_el_registro_y_la_inscripcion_salen_por_correo_y_quedan_en_la_campana`, `test_si_el_servidor_de_correo_esta_caido_se_reintenta_despues`, `test_con_los_correos_apagados_el_aviso_queda_solo_en_la_app`, `test_recordatorio_de_vencimiento_llega_una_sola_vez_y_no_a_quien_ya_entrego` y `test_la_campana_cuenta_los_avisos_sin_leer_y_los_marca_como_leidos`.

**Lo observado.** La campana del postulante muestra los avisos de evidencia recibida, nueva entrega y evidencia aprobada (Figura 20). Los mismos avisos llegaron como correo a la bandeja de Mailpit, junto con la confirmación de inscripción y los avisos de inicio de sesión (Figura 21).

![Avisos en la campana del postulante](evidencias/10-campana.png "Captura de la aplicación con datos de demostración.")

![Correos recibidos en la bandeja de prueba Mailpit](evidencias/10-mailpit.png "Mailpit recibe los correos sin enviarlos a personas reales.")

## 11. Dashboard con datos reales

**Qué se esperaba.** El dashboard muestra indicadores y gráficos calculados a partir de los datos guardados: distribución por programa, avance de 25 en 25 %, actividades pendientes y completadas, cumplimiento de fechas y seguimientos por tutor.

**Pruebas automáticas.** `test_graficos_del_dashboard_salen_de_los_datos_y_respetan_el_alcance` arma un caso con datos conocidos y comprueba cada gráfico, y que el tutor solo ve sus propios números. `test_pendientes_y_calendario_traen_ids_para_abrir_la_actividad` comprueba los enlaces del dashboard.

**Lo observado.** Se leyeron los indicadores del coordinador antes y después de dos acciones del tutor: calificar la evidencia pendiente de una postulante y registrar una llamada sin respuesta a otra. Los valores cambiaron como se esperaba (Tabla 3), sin recargar datos a mano.

Tabla: Indicadores del dashboard del coordinador antes y después de dos acciones del tutor

| Indicador | Antes | Después | Por qué cambió |
|---|---|---|---|
| Cumplimiento promedio (%) | 31,2 | 37,5 | Una actividad más quedó aprobada |
| Actividades pendientes | 11 | 10 | La evidencia calificada dejó de estar pendiente |
| Actividades completadas | 5 | 6 | La evidencia calificada pasó a completada |
| Actividades en revisión | 2 | 1 | Una entrega salió de revisión |
| Seguimientos registrados | 4 | 5 | Se registró la llamada |
| Seguimientos sin respuesta | 2 | 3 | La llamada no tuvo respuesta |
| Postulantes en riesgo alto | 1 | 1 | Sin cambio en ese momento |

![Dashboard del administrador](evidencias/01-dashboard-admin.png "Indicadores de todas las maestrías.")

![Dashboard del tutor](evidencias/01-dashboard-tutor.png "El tutor ve solo a los postulantes de sus cursos.")

## 12. Reportes en PDF y Excel

**Qué se esperaba.** Se generan la matriz consolidada, el informe individual y el informe de trazabilidad, en PDF y Excel, respetando lo que cada rol puede ver.

**Pruebas automáticas.** Las nueve pruebas de `test_reportes`. Entre ellas: `test_matriz_en_excel_trae_una_fila_por_postulante_con_su_avance`, `test_el_coordinador_solo_exporta_su_maestria`, `test_informe_individual_en_pdf_con_logo_y_letra_times` y `test_cada_reporte_generado_queda_en_la_bitacora`.

**Lo observado.** Desde la pantalla de reportes (Figura 24) se descargaron la matriz consolidada en PDF y Excel (Figuras 25 y 26), el informe individual (Figura 27) y el informe de trazabilidad. Cada archivo se generó en el momento con los datos actuales.

![Pantalla de generación de reportes](evidencias/12-reportes.png "Cada reporte tiene filtros por programa o por postulante.")

![Primera página de la matriz consolidada en PDF](evidencias/12-matriz-p-1.png "Archivo generado por la aplicación.")

![Matriz consolidada en Excel](evidencias/12-matriz-xlsx-p-1.png "Vista de la hoja exportada.")

![Primera página del informe individual en PDF](evidencias/12-individual-p-1.png "Incluye el logo de la UIDE y letra Times New Roman.")

# Pruebas automáticas

Las 104 pruebas pasaron en 28,5 segundos, sin fallas ni errores. La Tabla 4 muestra cuántas pruebas tiene cada archivo y qué cubre.

Tabla: Pruebas automáticas por archivo

| Archivo | Pruebas | Qué cubre |
|---|---|---|
| test_flujo.py | 16 | Proceso completo del postulante, inscripción, evidencias, calificación y campana |
| test_grupos.py | 10 | Actividades grupales y sus permisos |
| test_riesgo.py | 10 | Reglas de riesgo, alertas y recordatorios |
| test_seguridad.py | 10 | Bloqueo de cuentas, ataques, bitácora y textos |
| test_permisos.py | 9 | Acceso por rol y por alcance |
| test_reportes.py | 9 | Matriz, informe individual, trazabilidad y certificados |
| test_admin_inicial.py | 8 | Creación del primer administrador |
| test_backend.py | 8 | Contraseñas, sesión, cédula, parámetros y rutas cerradas |
| test_proteccion.py | 7 | Encabezados, límites de peticiones, HTTPS y archivos |
| test_clave.py | 6 | Contraseña olvidada |
| test_programas.py | 6 | Editar y desactivar programas |
| test_correos.py | 3 | Correos, reintentos y modo sin correo |
| test_dashboard.py | 2 | Gráficos y enlaces del dashboard |
| **Total** | **104** | **104 pasan, 0 fallan** |

Para repetirlas, desde la carpeta `backend` se ejecuta `pytest`.

# Conclusión

Los 12 puntos de validación de la Parte 7 se cumplen. Cada uno tiene al menos una prueba automática que lo comprueba y una evidencia tomada de la aplicación en uso. Los intentos de acceso no autorizado fueron rechazados en todos los casos, los indicadores del dashboard cambiaron de forma coherente con las acciones registradas y los reportes se generaron con los datos del momento. Quedan fuera de esta validación el envío por el servidor de correo institucional y el certificado HTTPS, que dependen del área de TI de la UIDE.

# Referencias

American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7.ª ed.). https://doi.org/10.1037/0000165-000

Mailpit. (s. f.). *Mailpit documentation*. Recuperado el 21 de diciembre de 2026 de https://mailpit.axllent.org/

Microsoft. (s. f.). *Playwright documentation*. Recuperado el 21 de diciembre de 2026 de https://playwright.dev/

pytest-dev. (s. f.). *pytest documentation*. Recuperado el 21 de diciembre de 2026 de https://docs.pytest.org/
