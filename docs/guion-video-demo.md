# Guion del video de demostración: APP Maestría UIDE

**Duración:** 4 min 38 s (archivo `demo-app-maestria.mp4`, 1366 × 768, sin audio).
**Cómo usarlo:** el video ya trae subtítulos en pantalla con el punto de validación de cada escena. Para la entrega con voz, lean la columna "Narración" mientras corre el video (con Clipchamp o PowerPoint se graba la voz encima), o graben su propia pantalla con **Win + Alt + R** siguiendo los mismos pasos.
**Cuentas de la demo** (contraseña `Demo2026!`): admin@uide.edu.ec, coordinador.ia@uide.edu.ec, tutor.ia@uide.edu.ec, luis.postulante@uide.edu.ec, nuevo.postulante@uide.edu.ec.

| Tiempo | Escena (rol) | Qué se ve | Narración sugerida | Punto |
|---|---|---|---|---|
| 0:00 | Portada | Logo UIDE y título | "Presentamos APP Maestría, la plataforma para gestionar y dar seguimiento a los cursos preparatorios de las maestrías de la UIDE." | – |
| 0:04 | Inicio de sesión | Pantalla de login y formulario de registro | "Cada usuario entra con su correo y contraseña. El postulante crea su cuenta; el sistema valida la cédula ecuatoriana, una contraseña segura y el consentimiento de datos." | 1 |
| 0:17 | Administrador | Menú completo, Configuración y Seguridad | "El administrador ve todo el sistema. En Configuración cambia las reglas de riesgo y los recordatorios sin tocar el código, y en Seguridad revisa accesos denegados, bloqueos y cambios con su valor anterior y nuevo." | 2 |
| 0:44 | Coordinadora | Dashboard: semáforo, gráficos y tabla de actividades | "La coordinadora ve solo su maestría. Los indicadores salen de los datos guardados: semáforo de riesgo, postulantes por programa, avance agrupado de 25 en 25 por ciento, cumplimiento de fechas, seguimientos por tutor y actividades pendientes y completadas." | 11 |
| 1:20 | Coordinadora | Crea el programa MCD, edita la MIA e intenta desactivarla | "Aquí crea un programa nuevo. Los programas se pueden editar y desactivar, pero el sistema no deja desactivar uno con una convocatoria abierta y explica por qué. Cada cambio queda en la bitácora." | 3 |
| 1:49 | Postulante nuevo | Convocatorias abiertas e inscripción | "Un postulante nuevo ve las convocatorias abiertas y se inscribe. Queda asignado a sus cursos preparatorios y recibe un aviso en la app y por correo." | 4 |
| 2:08 | Postulante Luis | Abre el Taller 1, elige un PDF y lo entrega | "Luis abre su actividad: ve la descripción, los formatos permitidos, el tamaño máximo y sus intentos. Sube su archivo y la entrega queda guardada como una versión con fecha y hora." | 5 |
| 2:36 | Tutor | Califica a Sofía, registra una llamada sin respuesta a Camila, abre la ficha y el historial de Luis | "El tutor solo ve a sus postulantes. Califica sobre los puntos de la actividad y deja observaciones. Después registra un seguimiento con medio, motivo, acción, resultado y próxima acción. La ficha muestra el avance calculado y el historial guarda cada acción con su fecha y autor." | 5, 6, 7, 8 |
| 3:28 | Coordinadora | Alertas de riesgo y dashboard actualizado | "El riesgo se clasifica en alto, medio o bajo según inactividad, vencimientos y contactos sin respuesta; se evalúa solo cada 30 minutos o a pedido. El dashboard ya refleja la calificación y el seguimiento que acaba de hacer el tutor." | 9, 11 |
| 3:57 | Postulante Luis y Mailpit | Campana de avisos y bandeja de correos | "Los avisos llegan a la campana y también por correo. En la demo usamos Mailpit, una bandeja de prueba; en el servidor real se conecta el correo de la UIDE. Los recordatorios salen a 15, 10, 5, 3 y 1 días del vencimiento, sin duplicados." | 10 |
| 4:15 | Coordinadora | Reportes y la matriz consolidada en PDF | "Por último, los reportes: matriz consolidada, informe individual y trazabilidad, en PDF y Excel, generados en el momento y registrados en la bitácora." | 12 |
| 4:34 | Cierre | Logo y agradecimiento | "El código, la documentación técnica y las evidencias de validación están en el repositorio. Gracias." | – |

## Reparto sugerido para la defensa por integrante

Si son varios integrantes, cada uno puede narrar y responder preguntas de un bloque:

1. **Integrante 1:** inicio de sesión, roles y seguridad (0:00 a 0:44). Preguntas probables: cómo se guardan las contraseñas (bcrypt), qué pasa si un rol pide algo ajeno (403 y queda en la bitácora).
2. **Integrante 2:** dashboard y programas (0:44 a 1:49). Preguntas probables: de dónde salen los números del dashboard, por qué no se puede desactivar un programa con convocatoria abierta.
3. **Integrante 3:** inscripción, evidencias y calificación (1:49 a 3:00). Preguntas probables: cómo se guardan las versiones, qué formatos se aceptan y por qué se revisa la firma del archivo.
4. **Integrante 4:** seguimiento, riesgo, avisos y reportes (3:00 a 4:38). Preguntas probables: reglas de riesgo y dónde se configuran, cómo se evita el recordatorio duplicado, qué incluye cada reporte.
