import React, { useState, useEffect, useCallback } from 'react';
import { ChevronRight, AlertCircle, Mail } from 'lucide-react';
import { api } from '../services/api';
import Badge from '../components/Badge';
import ActividadPanel from '../components/ActividadPanel';
import { ESTADOS, TIPOS, COLORES } from '../utils/estadosActividad';
import '../components/ActividadPanel.css';

const fechaCorta = (v) => new Date(v).toLocaleString('es-EC', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });

/**
 * Evidencias del postulante: sus actividades por curso. Al tocar una se despliega con su descripción
 * y el lugar para subir el archivo (no hace falta elegir nada en otra pantalla).
 */
export default function MisEntregasPage({ onIrACurso }) {
  const [tablero, setTablero] = useState(null);
  const [avance, setAvance] = useState(null);
  const [detalle, setDetalle] = useState({}); // id de actividad -> actividad completa (instrucciones, formatos...)
  const [abierta, setAbierta] = useState(null);
  const [error, setError] = useState(null);

  const cargar = useCallback(async () => {
    try {
      const t = await api.getBoard();
      setTablero(t);
      const insc = t.cursos[0]?.inscripcion_id;
      if (insc) setAvance(await api.getEnrollmentProgress(insc));
      return t;
    } catch (err) {
      setError(err.message);
      return null;
    }
  }, []);

  useEffect(() => {
    (async () => {
      const t = await cargar();
      if (!t) return;
      const listas = await Promise.all(t.cursos.map((c) => api.getActivities(c.curso_id).catch(() => [])));
      const mapa = {};
      listas.flat().forEach((a) => { mapa[a.id] = a; });
      setDetalle(mapa);
    })();
  }, [cargar]);

  if (error) return <div className="notice-danger">{error}</div>;
  if (!tablero) return <div style={{ textAlign: 'center', padding: '60px' }}>Cargando sus actividades...</div>;

  const insc = tablero.cursos[0]?.inscripcion_id;
  const cerrada = ['APROBADO', 'NO_APROBADO', 'RETIRADO'].includes(avance?.estado_proceso);
  const permiteEntregas = avance ? avance.permite_entregas !== false : true;
  const avisoConv = avance?.aviso_convocatoria || null;
  const cursoAvance = (id) => avance?.cursos?.find((c) => c.curso_id === id);

  return (
    <div>
      <div style={{ marginBottom: '24px' }}>
        <h1>Mis entregas</h1>
        <p style={{ color: 'var(--text-sec)' }}>
          Toca una actividad para ver su descripción, subir tu archivo y revisar tu calificación.
        </p>
      </div>

      {avance && (
        <div className="card" style={{ marginBottom: '24px', padding: '18px 24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>AVANCE GENERAL</small>
              <h3 style={{ marginTop: '2px' }}>
                {avance.porcentaje}% · {avance.actividades_aprobadas} de {avance.total_actividades} actividades aprobadas
              </h3>
            </div>
            <Badge type={avance.estado_proceso} />
          </div>
          {avisoConv && !cerrada && (
            <div className="notice-warning" style={{ marginTop: '14px' }}><AlertCircle size={16} /><span>{avisoConv}</span></div>
          )}
          {avance.documentacion_pendiente && (
            <div className="notice-warning" style={{ marginTop: '14px' }}>
              <AlertCircle size={16} />
              <span>
                La documentación de la inscripción está pendiente. Puede avanzar en los cursos, pero el proceso
                no se aprueba hasta que coordinación confirme los documentos.
              </span>
            </div>
          )}
        </div>
      )}

      {tablero.cursos.length === 0 && (
        <div className="card" style={{ textAlign: 'center', color: 'var(--text-sec)' }}>
          Cuando se inscriba en una convocatoria, aquí verá sus cursos y actividades.
        </div>
      )}

      {tablero.cursos.map((curso, i) => {
        const { color } = COLORES[i % COLORES.length];
        const filas = tablero.actividades.filter((a) => a.curso_id === curso.curso_id)
          .sort((x, y) => new Date(x.fecha_limite) - new Date(y.fecha_limite));
        const nota = cursoAvance(curso.curso_id);
        return (
          <section className="ent-curso" key={curso.curso_id}>
            <div className="ent-curso-head">
              <div>
                <h2 style={{ fontSize: '1.15rem', margin: 0 }}>{curso.codigo} · {curso.nombre}</h2>
                <small style={{ color: 'var(--text-sec)' }}>
                  {nota ? `Nota ${nota.nota_final ?? 0} / mínima ${nota.nota_minima} · ${nota.actividades_aprobadas}/${nota.total_actividades} aprobadas` : `${curso.porcentaje}% completado`}
                </small>
              </div>
              {onIrACurso && (
                <button type="button" className="btn btn-outline" style={{ padding: '6px 12px' }}
                  onClick={() => onIrACurso(curso.curso_id, 'contacto-tutor')}
                  title="Ir a los datos de contacto de tu tutor">
                  <Mail size={14} /> <span>Contactar al tutor</span>
                </button>
              )}
            </div>

            {filas.length === 0 && <div className="card" style={{ color: 'var(--text-sec)' }}>Este curso todavía no tiene actividades.</div>}

            {filas.map((a) => {
              const est = ESTADOS[a.estado] || ESTADOS.PENDIENTE;
              const Icono = est.icon;
              const estaAbierta = abierta === a.id;
              const completa = detalle[a.id];
              return (
                <div key={a.id} className={`ent-fila${estaAbierta ? ' abierta' : ''}`} style={{ '--fila-color': color }}>
                  <button type="button" className="ent-fila-boton" aria-expanded={estaAbierta}
                    onClick={() => setAbierta(estaAbierta ? null : a.id)}>
                    <ChevronRight size={20} className="chev" />
                    <span style={{ minWidth: 0 }}>
                      <span className="ent-fila-titulo">
                        {a.titulo}
                        <Badge type={a.tipo} text={TIPOS[a.tipo] || a.tipo} />
                        {completa?.es_grupal && <Badge type="MEDIO" text="Grupal" />}
                        {!a.es_obligatorio && <Badge type="BAJO" text="Opcional" />}
                      </span>
                      <span className="ent-fila-sub">
                        Entrega hasta: {fechaCorta(a.fecha_limite)}
                        {a.nota != null && <> · nota {a.nota}</>}
                        {a.intentos_usados > 0 && a.estado !== 'APROBADA' && <> · intento {a.intentos_usados}/{a.max_reenvios}</>}
                      </span>
                    </span>
                    <span className="ent-fila-der">
                      <strong>{a.ponderacion} pts</strong>
                      <span className="ent-estado" style={{ color: a.vence_pronto ? 'var(--status-danger-text)' : est.color }}>
                        <Icono size={13} /> {a.vence_pronto ? 'Vence pronto' : est.label}
                      </span>
                    </span>
                  </button>
                  {estaAbierta && (
                    <div className="ent-fila-cuerpo">
                      {completa ? (
                        <ActividadPanel actividad={completa} inscripcionId={insc} permiteEntregas={permiteEntregas} avisoConvocatoria={avisoConv}
                          onCambio={cargar} onIrACurso={onIrACurso} />
                      ) : (
                        <p style={{ padding: '14px 0' }}>Abriendo la actividad...</p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </section>
        );
      })}
    </div>
  );
}
