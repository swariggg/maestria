import React from 'react';
import { ArrowLeft } from 'lucide-react';

/*
 * Páginas informativas: privacidad, términos, cookies y créditos.
 * Todo lo que dicen está sacado de lo que la aplicación hace de verdad. Si el código cambia (por ejemplo, si se agrega
 * analítica o un servicio de terceros), estas páginas deben actualizarse en el mismo cambio.
 */
const ACTUALIZADO = '7 de diciembre de 2026';
// Correo de la UIDE para que las personas ejerzan sus derechos sobre sus datos. Se deja vacío hasta que la UIDE lo indique:
// mientras tanto, las páginas dicen que se haga a través de la coordinación del programa.
const CONTACTO = '';

const PAGINAS = [
  { id: 'privacidad', titulo: 'Política de privacidad' },
  { id: 'terminos', titulo: 'Términos y condiciones' },
  { id: 'cookies', titulo: 'Cookies y almacenamiento' },
  { id: 'creditos', titulo: 'Créditos y derechos de autor' },
];

function Contacto() {
  return CONTACTO
    ? <>escribiendo a <a href={`mailto:${CONTACTO}`}>{CONTACTO}</a> o a la coordinación de su programa</>
    : <>a través de la coordinación de su programa</>;
}

function Privacidad() {
  return (
    <>
      <p className="legal-meta">Última actualización: {ACTUALIZADO}</p>
      <p>
        Esta política explica qué datos personales trata la aplicación «APP - Maestría» (gestión de cursos preparatorios de posgrado),
        para qué los usa y qué derechos tiene sobre ellos, conforme a la Ley Orgánica de Protección de Datos Personales del Ecuador.
      </p>

      <h2>1. Quién es responsable</h2>
      <p>
        La Universidad Internacional del Ecuador (UIDE) es la responsable del tratamiento de los datos que se registran en esta aplicación.
        Puede ejercer sus derechos <Contacto />.
      </p>

      <h2>2. Qué datos se tratan</h2>
      <table>
        <thead><tr><th>Datos</th><th>Cuáles</th><th>De dónde vienen</th></tr></thead>
        <tbody>
          <tr><td>Cuenta</td><td>Nombre, correo institucional o personal, cédula, rol y contraseña (se guarda cifrada con bcrypt, nunca en texto)</td><td>Usted, o el administrador al crear la cuenta</td></tr>
          <tr><td>Perfil</td><td>Fecha de nacimiento, teléfono, dirección, ciudad, país, título de tercer nivel, universidad de origen, registro en la SENESCYT, contacto de emergencia, enlaces profesionales y foto (opcionales)</td><td>Usted</td></tr>
          <tr><td>Inscripción y documentos</td><td>Programa y convocatoria, estado del proceso y los archivos que sube como requisitos</td><td>Usted y la coordinación (revisión de documentos)</td></tr>
          <tr><td>Actividad académica</td><td>Archivos entregados, intentos, calificaciones, rúbricas, observaciones, avance, certificados y, en actividades grupales, el grupo al que pertenece</td><td>Usted y su tutor</td></tr>
          <tr><td>Seguimiento</td><td>Contactos del tutor o la coordinación con usted (tipo, motivo, resultado y compromisos), alertas de riesgo, y avisos dentro de la aplicación con copia a su correo registrado</td><td>Tutor, coordinación y el propio sistema</td></tr>
          <tr><td>Seguridad</td><td>Bitácora de accesos y cambios: fecha, usuario, dirección IP, tipo de navegador</td><td>El sistema, de forma automática</td></tr>
        </tbody>
      </table>

      <h2>3. Para qué se usan</h2>
      <ul>
        <li>Gestionar su inscripción y su paso por los cursos preparatorios del posgrado.</li>
        <li>Recibir, calificar y devolverle retroalimentación sobre sus entregas, y emitir certificados.</li>
        <li>Darle seguimiento: la aplicación calcula un nivel de riesgo (por ejemplo, por inactividad o por fechas que se acercan) para que su tutor o la coordinación puedan contactarle a tiempo. Es una señal de apoyo para que una persona revise su caso.</li>
        <li>Mantener la seguridad de las cuentas: detectar intentos fallidos, bloqueos y accesos desde lugares nuevos.</li>
        <li>Generar reportes académicos para el personal autorizado.</li>
      </ul>

      <h2>4. Quién puede ver sus datos</h2>
      <ul>
        <li>Usted ve su propia información.</li>
        <li>Su tutor y la coordinación de su programa ven lo necesario para acompañarle: perfil, documentos, entregas, calificaciones y seguimientos.</li>
        <li>Las personas administradoras del sistema tienen acceso para gestionar cuentas y revisar la seguridad.</li>
        <li>En una actividad grupal, el archivo entregado y la calificación se comparten con los integrantes de su grupo.</li>
        <li>La aplicación no vende ni cede sus datos a terceros, no incluye publicidad ni herramientas de analítica externas (ver <em>Cookies y almacenamiento</em>).</li>
      </ul>

      <h2>5. Dónde se guardan y cuánto tiempo</h2>
      <p>
        Los datos y los archivos se guardan en los servidores donde la UIDE instale la aplicación; los archivos quedan en una carpeta privada del servidor
        con un nombre aleatorio. Los archivos no están cifrados en el disco. La aplicación no borra datos de forma automática: se conservan
        mientras dure su proceso y el tiempo que la UIDE necesite por razones académicas y legales. Si una actividad se da de baja, sus entregas se conservan como historial.
      </p>

      <h2>6. Sus derechos</h2>
      <p>Usted puede solicitar, <Contacto />:</p>
      <ul>
        <li>Acceso a los datos que tenemos sobre usted.</li>
        <li>Rectificación o actualización de datos inexactos (los datos personales los puede corregir usted mismo en <em>Mi Perfil</em>).</li>
        <li>Eliminación de sus datos cuando proceda.</li>
        <li>Oposición o suspensión del tratamiento en los casos que la ley permite.</li>
        <li>Portabilidad de los datos que usted entregó.</li>
        <li>Pedir la revisión por una persona de una decisión tomada de forma automatizada: el estado de su proceso (en curso, aprobado o no aprobado) se calcula automáticamente a partir de las calificaciones que ponen los tutores y de las reglas del programa, y al finalizar la convocatoria se cierra solo. Las calificaciones de las entregas las ponen personas, y la coordinación puede revisar y reabrir su caso.</li>
      </ul>
      <p>
        Si considera que sus derechos no fueron atendidos, puede presentar un reclamo ante la Superintendencia de Protección de Datos Personales del Ecuador.
      </p>

      <h2>7. Personas menores de edad</h2>
      <p>Esta aplicación es para aspirantes a programas de posgrado, es decir, personas mayores de edad.</p>

      <h2>8. Cambios</h2>
      <p>Si esta política cambia, se actualizará esta página y su fecha.</p>
    </>
  );
}

function Terminos() {
  return (
    <>
      <p className="legal-meta">Última actualización: {ACTUALIZADO}</p>
      <p>Al usar «APP - Maestría» usted acepta estas condiciones. Si no está de acuerdo, no use la aplicación.</p>

      <h2>1. Para qué sirve</h2>
      <p>
        La aplicación sirve para inscribirse en convocatorias de posgrado de la UIDE, cursar los cursos preparatorios, entregar actividades,
        recibir calificaciones y realizar el seguimiento del proceso. Las calificaciones las ponen los tutores; el estado del proceso (en curso, aprobado o no aprobado) se calcula automáticamente con esas calificaciones y las reglas del programa, y la coordinación puede revisarlo.
      </p>

      <h2>2. Su cuenta</h2>
      <ul>
        <li>La cuenta es personal. No comparta su contraseña; usted responde por lo que se haga con ella.</li>
        <li>Si olvida su contraseña, la aplicación avisa al administrador, que le entrega una temporal que debe cambiar al entrar.</li>
        <li>Tras varios intentos fallidos de inicio de sesión, la cuenta se bloquea unos minutos por seguridad; un administrador también puede desbloquearla.</li>
        <li>Avise a la coordinación si sospecha que alguien más entró a su cuenta.</li>
      </ul>

      <h2>3. Uso adecuado</h2>
      <ul>
        <li>Entregue información verdadera y archivos de su autoría o con permiso de quien los creó.</li>
        <li>No suba archivos con virus ni intente acceder a datos de otras personas o a funciones que su rol no permite.</li>
        <li>Las actividades grupales se entregan por el grupo: lo que sube un integrante cuenta para todos.</li>
        <li>Respete las fechas límite, los formatos, el tamaño máximo y el número de intentos de cada actividad.</li>
      </ul>

      <h2>4. Sus archivos y su autoría</h2>
      <p>
        Usted conserva los derechos sobre lo que entrega. Al subirlo, autoriza a la UIDE a guardarlo, revisarlo y calificarlo, y a mostrarlo a su tutor, a la coordinación,
        a la administración del sistema y, si la actividad es grupal, a su grupo, solo para el proceso académico.
      </p>

      <h2>5. Contenido de la aplicación</h2>
      <p>
        Los logotipos, textos, diseño y programa de la aplicación pertenecen a sus titulares (ver <em>Créditos y derechos de autor</em>).
        No se pueden copiar ni usar fuera de los fines del programa sin permiso.
      </p>

      <h2>6. Disponibilidad</h2>
      <p>
        Se procura que la aplicación funcione de forma continua, pero puede haber interrupciones por mantenimiento o fallas. Guarde copia de sus trabajos antes de entregarlos.
      </p>

      <h2>7. Datos personales y cookies</h2>
      <p>El tratamiento de sus datos se explica en la <em>Política de privacidad</em> y en <em>Cookies y almacenamiento</em>.</p>

      <h2>8. Cambios y ley aplicable</h2>
      <p>
        Estas condiciones pueden actualizarse; la fecha de arriba indica la última versión. Se rigen por las leyes de la República del Ecuador.
      </p>
    </>
  );
}

function Cookies() {
  return (
    <>
      <p className="legal-meta">Última actualización: {ACTUALIZADO}</p>
      <p>
        La aplicación solo usa lo indispensable para que usted pueda iniciar sesión y para recordar dos preferencias de pantalla.
        No usa cookies de analítica, publicidad ni redes sociales.
      </p>

      <h2>Lo que se guarda en su navegador</h2>
      <table>
        <thead><tr><th>Nombre</th><th>Tipo</th><th>Para qué sirve</th><th>Cuánto dura</th></tr></thead>
        <tbody>
          <tr><td><code>access_token</code></td><td>Cookie (HttpOnly, SameSite Lax)</td><td>Mantiene su sesión abierta.</td><td>8 horas (por defecto), o hasta que cierre sesión</td></tr>
          <tr><td><code>access_token</code></td><td>Almacenamiento local</td><td>Copia de respaldo de la misma sesión.</td><td>Hasta que cierre sesión</td></tr>
          <tr><td><code>user</code></td><td>Almacenamiento local</td><td>Nombre, rol y datos básicos de su cuenta, para mostrar la pantalla sin esperar al servidor.</td><td>Hasta que cierre sesión</td></tr>
          <tr><td><code>henry_escondido</code></td><td>Almacenamiento local</td><td>Recuerda si usted escondió a Henry, la mascota.</td><td>Hasta que la borre</td></tr>
          <tr><td><code>henry_visto</code></td><td>Almacenamiento de sesión</td><td>Evita repetir el mismo aviso de Henry en una misma visita.</td><td>Hasta cerrar la pestaña</td></tr>
        </tbody>
      </table>

      <h2>¿Se necesita su consentimiento?</h2>
      <p>
        No. Todo lo anterior es estrictamente necesario para prestar el servicio que usted pidió (iniciar sesión) o es una preferencia que usted mismo elige
        (esconder a Henry), y no se usa para seguirle ni para publicidad. Por eso la aplicación no muestra un aviso de cookies que aceptar.
        Si en el futuro se agregara analítica, publicidad o un servicio de terceros que guarde datos en su navegador, se le pedirá su consentimiento antes de activarlo y esta página se actualizará.
      </p>

      <h2>Servicios de terceros</h2>
      <ul>
        <li>La aplicación no carga scripts, píxeles ni herramientas de analítica de terceros.</li>
        <li>La tipografía (Source Sans 3) se sirve desde la propia aplicación, no desde Google ni otro proveedor.</li>
        <li>
          Algunos enlaces llevan a sitios externos que usted abre voluntariamente (por ejemplo, el chat de Microsoft Teams de su tutor, las sesiones en línea o los enlaces
          profesionales de un perfil). Esos sitios tienen sus propias políticas.
        </li>
      </ul>

      <h2>Cómo borrarlos</h2>
      <p>
        Al cerrar sesión se borran la cookie de sesión y las copias locales de <code>access_token</code> y <code>user</code>. También puede borrar todo desde la configuración de su navegador
        («Borrar datos de navegación»); la próxima vez tendrá que iniciar sesión de nuevo.
      </p>

      <h2>Datos que guarda el servidor</h2>
      <p>
        Por seguridad, el servidor registra en una bitácora la dirección IP y el tipo de navegador de los accesos. Se explica en la <em>Política de privacidad</em>.
      </p>
    </>
  );
}

function Creditos() {
  return (
    <>
      <p className="legal-meta">Última actualización: {ACTUALIZADO}</p>

      <h2>Marca UIDE</h2>
      <p>
        El nombre, los logotipos y el isotipo de la Universidad Internacional del Ecuador (UIDE), incluida la leyenda «Powered by Arizona State University» que forma parte de su logotipo,
        pertenecen a sus titulares. Se usan conforme al manual de marca de la UIDE (colores, tipografía y logotipos) y no pueden reutilizarse sin autorización.
      </p>

      <h2>Henry, la mascota</h2>
      <p>
        Las ilustraciones de Henry que aparecen en esta aplicación (en todas sus poses y expresiones) fueron creadas por Claude, un modelo de inteligencia artificial de Anthropic,
        como dibujos vectoriales propios para este proyecto, tomando como base el personaje original de Henry. No son una copia de ninguna imagen existente.
        El personaje original y su identidad pertenecen a la UIDE.
      </p>

      <h2>Otras ilustraciones</h2>
      <p>
        Las ilustraciones de los cursos, los anillos de avance, los íconos de estado y los demás dibujos de la aplicación son vectoriales y fueron creados para este proyecto.
      </p>

      <h2>Fotografías</h2>
      <p>
        Las fotografías de la portada y del inicio de sesión muestran instalaciones de la UIDE y provienen de la cuenta oficial de Instagram de la UIDE. Sus derechos pertenecen a la UIDE.
      </p>

      <h2>Software y recursos de terceros</h2>
      <ul>
        <li><strong>Source Sans 3</strong>: tipografía de Adobe, licencia SIL Open Font License 1.1 (se distribuye con el paquete Fontsource).</li>
        <li><strong>Lucide</strong>: íconos, licencia ISC.</li>
        <li><strong>React</strong> y <strong>Vite</strong> (pantallas), <strong>FastAPI</strong> y <strong>SQLAlchemy</strong> (servidor): software libre con licencia MIT.</li>
      </ul>

      <h2>Contenido de las personas usuarias</h2>
      <p>Los archivos, fotos de perfil y textos que suben las personas usuarias pertenecen a quien los creó.</p>
    </>
  );
}

const CONTENIDO = { privacidad: Privacidad, terminos: Terminos, cookies: Cookies, creditos: Creditos };

export const PAGINAS_LEGALES = PAGINAS.map((p) => p.id);

/** Página informativa con pestañas entre las cuatro. `onVolver` regresa a donde estaba la persona. */
export default function LegalPage({ pagina = 'privacidad', onIr, onVolver, textoVolver = 'Volver' }) {
  const Contenido = CONTENIDO[pagina] || Privacidad;
  const actual = PAGINAS.find((p) => p.id === pagina) || PAGINAS[0];
  return (
    <article className="legal">
      {onVolver && (
        <button type="button" className="btn btn-outline" style={{ marginBottom: '14px', padding: '6px 14px' }} onClick={onVolver}>
          <ArrowLeft size={16} /> <span>{textoVolver}</span>
        </button>
      )}
      <h1>{actual.titulo}</h1>
      <nav className="legal-tabs" aria-label="Páginas informativas">
        {PAGINAS.map((p) => (
          <button key={p.id} type="button" className="btn btn-outline" aria-current={p.id === pagina ? 'page' : undefined} onClick={() => onIr(p.id)}>
            {p.titulo}
          </button>
        ))}
      </nav>
      <div className="card" style={{ padding: '24px 28px' }}>
        <Contenido />
      </div>
    </article>
  );
}

/** Enlaces al pie de cada pantalla. */
export function PieLegal({ onIr, className = '' }) {
  return (
    <footer className={`pie-legal ${className}`}>
      <span>© UIDE · APP - Maestría</span>
      {PAGINAS.map((p) => (
        <button key={p.id} type="button" onClick={() => onIr(p.id)}>{p.titulo}</button>
      ))}
    </footer>
  );
}
