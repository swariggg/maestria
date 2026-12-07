import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Upload, Download, Mail, Users, AlertCircle, FileText, X, ChevronDown } from 'lucide-react';
import { api } from '../services/api';
import Badge from './Badge';
import Modal from './Modal';
import Henry from './henry/Henry';
import { avisarHenry } from './henry/avisos';
import { TIPOS } from '../utils/estadosActividad';
import { Skeleton, ZonaEntregaSkeleton, ActividadSkeleton } from './Skeleton';
import './ActividadPanel.css';

const fechaHora = (v) => new Date(v).toLocaleString('es-EC', {
  weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
});
const tamano = (bytes) => (bytes >= 1048576 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`);

/** Qué debe hacer ahora el postulante, en una frase (como el "SIGUIENTE" de Canvas). */
function siguientePaso(evidencia, permiteEntregas) {
  if (!evidencia) return '';
  const estado = evidencia.estado_entrega;
  if (estado === 'APROBADO') return '¡Listo! Tu tutor aprobó esta actividad.';
  if (estado === 'ENTREGADO' || estado === 'REVISADO') return 'Esperar la calificación de tu tutor.';
  if (!permiteEntregas || !evidencia.puede_enviar) return '';
  return estado === 'REQUIERE_CORRECCION' ? 'Enviar la corrección.' : 'Presentar tarea.';
}

/**
 * Actividad abierta: su descripción, las fechas, los intentos y el lugar donde el postulante sube su archivo.
 * Si la actividad es grupal, avisa que la entrega cuenta para todo el grupo.
 */
export default function ActividadPanel({ actividad, inscripcionId, permiteEntregas, avisoConvocatoria, onCambio, onIrACurso }) {
  const [evidencia, setEvidencia] = useState(null);
  const [criterios, setCriterios] = useState([]);
  const [avance, setAvance] = useState(null);
  const [archivo, setArchivo] = useState(null);
  const [arrastrando, setArrastrando] = useState(false);
  const [subiendo, setSubiendo] = useState(false);
  const [error, setError] = useState(null);
  const [exito, setExito] = useState(null);
  const entrada = useRef(null);
  const idEntrada = `ap-archivo-${actividad.id}`;

  const cargar = useCallback(async () => {
    try {
      setEvidencia(await api.getEvidence(actividad.id, inscripcionId));
    } catch (err) {
      setError(err.message);
    }
  }, [actividad.id, inscripcionId]);

  useEffect(() => {
    setEvidencia(null); setArchivo(null); setError(null); setExito(null);
    cargar();
    api.getCriteria(actividad.id).then((r) => setCriterios(r.criterios)).catch(() => setCriterios([]));
    // Si quien la abre no sabe si la convocatoria admite entregas, se consulta aquí
    if (permiteEntregas === undefined) api.getEnrollmentProgress(inscripcionId).then(setAvance).catch(() => setAvance(null));
  }, [actividad.id, inscripcionId, cargar, permiteEntregas]);

  const admiteEntregas = permiteEntregas !== undefined ? permiteEntregas : avance ? avance.permite_entregas !== false : true;
  const aviso = avisoConvocatoria !== undefined ? avisoConvocatoria : avance?.aviso_convocatoria;
  const extensiones = (actividad.extensiones_permitidas || '').split(',').map((e) => e.trim().toLowerCase()).filter(Boolean);

  const elegir = (f) => {
    setError(null); setExito(null);
    if (!f) return;
    const ext = f.name.includes('.') ? f.name.split('.').pop().toLowerCase() : '';
    if (extensiones.length && !extensiones.includes(ext)) {
      setArchivo(null);
      setError(`Ese formato no se admite. Sube un archivo ${extensiones.map((e) => `.${e}`).join(', ')}.`);
      return;
    }
    if (f.size > actividad.tamano_max_mb * 1048576) {
      setArchivo(null);
      setError(`El archivo pesa ${tamano(f.size)} y el máximo es ${actividad.tamano_max_mb} MB.`);
      return;
    }
    setArchivo(f);
  };

  const quitar = () => { setArchivo(null); if (entrada.current) entrada.current.value = ''; };

  const presentar = async () => {
    if (!archivo) return;
    setError(null); setExito(null); setSubiendo(true);
    try {
      const fd = new FormData();
      fd.append('actividad_id', actividad.id);
      fd.append('inscripcion_id', inscripcionId);
      fd.append('file', archivo);
      const r = await api.uploadEvidence(fd);
      quitar();
      await cargar();
      setExito(`${r.mensaje} Es tu intento ${r.numero_version}; tu tutor ya fue avisado.`);
      avisarHenry({ estado: 'celebrando', texto: `¡Recibí tu entrega de «${actividad.titulo}»! Tu tutor ya fue avisado.` });
      onCambio?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubiendo(false);
    }
  };

  const descargar = async (v) => {
    try {
      const blob = await api.downloadEvidence(v.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = v.nombre_archivo_original;
      document.body.appendChild(a); a.click(); a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(`No se pudo descargar: ${err.message}`);
    }
  };

  const soltar = (e) => {
    e.preventDefault(); setArrastrando(false);
    if (e.dataTransfer.files?.length) elegir(e.dataTransfer.files[0]);
  };

  const siguiente = siguientePaso(evidencia, admiteEntregas);
  const grupo = evidencia?.grupo;
  const puedeSubir = evidencia && admiteEntregas && evidencia.puede_enviar;
  const versiones = evidencia ? [...evidencia.versiones].reverse() : [];

  return (
    <div className="ap">
      <div className="ap-head">
        <div style={{ minWidth: 0 }}>
          <h2 className="ap-title">{actividad.titulo}</h2>
          <div className="ap-due">Fecha de entrega: {fechaHora(actividad.fecha_limite)}</div>
        </div>
        <div className="ap-points"><strong>{actividad.ponderacion}</strong> {Number(actividad.ponderacion) === 1 ? 'punto posible' : 'puntos posibles'}</div>
      </div>

      <div className="ap-badges">
        <Badge type={actividad.tipo} text={TIPOS[actividad.tipo] || actividad.tipo} />
        {actividad.es_grupal && <Badge type="MEDIO" text="Grupal" />}
        {!actividad.es_obligatorio && <Badge type="BAJO" text="Opcional" />}
        {evidencia && <Badge type={evidencia.estado_entrega || 'PENDIENTE'} />}
        {!evidencia && !error && <Skeleton w={96} h={26} r={999} inline />}
      </div>

      {siguiente && <div className="ap-next">SIGUIENTE: {siguiente}</div>}
      {!evidencia && !error && <div className="ap-next"><Skeleton w={200} h={14} /></div>}

      <div className="ap-facts">
        {evidencia ? (
          <>Intentos usados: <strong>{evidencia.intentos_usados} de {evidencia.max_intentos}</strong>{evidencia.intentos_calificados > 0 && <> · calificados: {evidencia.intentos_calificados}</>}<br /></>
        ) : (
          <>Intentos permitidos: <strong>{actividad.max_reenvios}</strong><br /></>
        )}
        Disponible: {fechaHora(actividad.fecha_apertura)} hasta {fechaHora(actividad.fecha_limite)}
      </div>

      <details className="ap-detalles" open>
        <summary><ChevronDown size={16} /> Detalles</summary>
        <div className="ap-detalles-body">
          <p className="ap-instrucciones">{actividad.instrucciones || 'Esta actividad no tiene instrucciones adicionales.'}</p>
          {criterios.length > 0 && (
            <div className="ap-rubrica">
              <strong>Rúbrica:</strong> {criterios.map((c) => `${c.criterio} (${c.puntaje_maximo} pts)`).join(' · ')}
            </div>
          )}
          <small className="ap-formatos">
            Formatos: {extensiones.map((e) => `.${e}`).join(', ')} · Máximo {actividad.tamano_max_mb} MB
          </small>
        </div>
      </details>

      {evidencia?.es_grupal && grupo && (
        <div className="notice-warning ap-aviso">
          <Users size={16} />
          <span>Recuerde que esta entrega contará para todos en su grupo <strong>{grupo.nombre}</strong> ({grupo.integrantes.join(', ')}).</span>
        </div>
      )}
      {evidencia?.es_grupal && !grupo && (
        <div className="notice-warning ap-aviso">
          <Users size={16} />
          <span>
            Esta es una actividad grupal: primero debes estar en un grupo del curso.
            {onIrACurso && (
              <button type="button" className="btn btn-outline ap-link" onClick={() => onIrACurso(actividad.curso_id, 'grupos-curso')}>
                Ir a mis grupos
              </button>
            )}
          </span>
        </div>
      )}
      {aviso && !puedeSubir && (
        <div className="notice-warning ap-aviso"><AlertCircle size={16} /><span>{aviso}</span></div>
      )}
      {evidencia && !puedeSubir && evidencia.motivo_bloqueo && evidencia.estado_entrega !== 'APROBADO' && !(evidencia.es_grupal && !grupo) && (
        <div className="notice-warning ap-aviso"><AlertCircle size={16} /><span>{evidencia.motivo_bloqueo}</span></div>
      )}

      {error && <div className="notice-danger ap-aviso">{error}</div>}
      {exito && <div className="notice-success ap-aviso">{exito}</div>}

      {!evidencia && !error && <ZonaEntregaSkeleton />}

      {puedeSubir && (
        <div className="ap-subida">
          <label
            htmlFor={idEntrada}
            className={`ap-drop${arrastrando ? ' arrastrando' : ''}${archivo ? ' con-archivo' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setArrastrando(true); }}
            onDragLeave={() => setArrastrando(false)}
            onDrop={soltar}
          >
            <Henry soloCabeza size={84} estado={archivo ? 'animando' : 'feliz'} titulo="Henry espera tu archivo" />
            {archivo ? (
              <span className="ap-drop-texto"><FileText size={18} /> {archivo.name} <small>({tamano(archivo.size)})</small></span>
            ) : (
              <>
                <span className="ap-drop-titulo">Arrastra un archivo hasta aquí, o</span>
                <span className="ap-drop-link">elige un archivo para cargar</span>
              </>
            )}
            <input id={idEntrada} ref={entrada} type="file" className="ap-input" accept={extensiones.map((e) => `.${e}`).join(',')}
              onChange={(e) => elegir(e.target.files[0])} />
          </label>
          <div className="ap-acciones">
            {archivo && (
              <button type="button" className="btn btn-outline" onClick={quitar} disabled={subiendo}><X size={15} /> <span>Quitar archivo</span></button>
            )}
            <button type="button" className="btn btn-primary" onClick={presentar} disabled={!archivo || subiendo}>
              <Upload size={16} /> <span>{subiendo ? 'Enviando...' : evidencia.estado_entrega === 'REQUIERE_CORRECCION' ? 'Enviar corrección' : evidencia.numero_versiones > 0 ? 'Enviar otro intento' : 'Presentar tarea'}</span>
            </button>
          </div>
          <small className="ap-privado">
            El archivo se guarda en una carpeta privada del servidor: solo tienen acceso {evidencia.es_grupal ? 'tu grupo, ' : 'tú, '}tu tutor, la coordinación y la administración del sistema.
          </small>
        </div>
      )}

      {versiones.length > 0 && (
        <div className="ap-intentos">
          <h3>Mis intentos</h3>
          {versiones.map((v) => (
            <div key={v.id} className="ap-intento">
              <div className="ap-intento-head">
                <div>
                  <strong>Intento {v.numero_version}</strong>{' '}
                  <small>({tamano(v.tamano_bytes)})</small>
                  {v.es_tardia && <> <Badge type="MEDIO" text="ENTREGA TARDÍA" /></>}
                  <div className="ap-intento-sub">Archivo: <code>{v.nombre_archivo_original}</code> · Entregado: {fechaHora(v.fecha_entrega)}</div>
                </div>
                <button type="button" className="btn btn-outline" style={{ padding: '6px 12px' }} onClick={() => descargar(v)}>
                  <Download size={14} /> <span>Descargar</span>
                </button>
              </div>
              {v.evaluacion ? (
                <div className="ap-nota" style={{ borderLeftColor: v.evaluacion.resultado === 'APROBADO' ? 'var(--status-success-text)' : 'var(--status-warning-text)' }}>
                  <div className="ap-nota-linea">
                    <strong>Calificación: {v.evaluacion.puntaje_obtenido} / {actividad.ponderacion} pts</strong>
                    <Badge type={v.evaluacion.resultado} />
                  </div>
                  {v.evaluacion.puntajes?.length > 0 && (
                    <p className="ap-nota-sub">{v.evaluacion.puntajes.map((p) => `${p.criterio}: ${p.puntaje}/${p.puntaje_maximo}`).join(' · ')}</p>
                  )}
                  <small className="ap-nota-sub">
                    Calificó {v.evaluacion.evaluador_nombre}
                    {v.evaluacion.motivo_recalificacion && ` · Recalificada: ${v.evaluacion.motivo_recalificacion}`}
                  </small>
                  {v.evaluacion.observaciones && <p><strong>Observaciones:</strong> {v.evaluacion.observaciones}</p>}
                  {v.evaluacion.recomendaciones && <p style={{ color: 'var(--status-success-text)' }}><strong>Recomendaciones:</strong> {v.evaluacion.recomendaciones}</p>}
                  {onIrACurso && (
                    <button type="button" className="btn btn-outline" style={{ marginTop: '8px', padding: '6px 12px' }}
                      onClick={() => onIrACurso(actividad.curso_id, 'contacto-tutor')}
                      title="Si tienes dudas o quieres apelar esta calificación, escríbele a tu tutor">
                      <Mail size={15} /> <span>Contactar al tutor sobre esta nota</span>
                    </button>
                  )}
                </div>
              ) : (
                <small className="ap-nota-sub">Todavía sin calificar.</small>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/**
 * Abre una actividad de la lista del tablero en una ventana, sin salir de la pantalla.
 * `resumen` es la actividad del tablero; el detalle (instrucciones, formatos) se pide al abrirla.
 */
export function ActividadModal({ resumen, onClose, onCambio, onIrACurso }) {
  const [actividad, setActividad] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setActividad(null); setError(null);
    if (!resumen) return;
    api.getActivities(resumen.curso_id)
      .then((lista) => {
        const a = lista.find((x) => x.id === resumen.id);
        if (a) setActividad(a); else setError('No se encontró la actividad.');
      })
      .catch((e) => setError(e.message));
  }, [resumen]);

  return (
    <Modal isOpen={!!resumen} onClose={onClose} wide title={resumen ? `${resumen.curso_codigo} · ${resumen.curso_nombre}` : ''}>
      {error && <div className="notice-danger">{error}</div>}
      {resumen && !(actividad && actividad.id === resumen.id) && !error && <ActividadSkeleton />}
      {resumen && actividad && actividad.id === resumen.id && (
        <ActividadPanel actividad={actividad} inscripcionId={resumen.inscripcion_id} onCambio={onCambio}
          onIrACurso={onIrACurso && ((cursoId, seccion) => { onClose(); onIrACurso(cursoId, seccion); })} />
      )}
    </Modal>
  );
}
