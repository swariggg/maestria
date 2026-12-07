import React, { useState, useEffect, useMemo } from 'react';
import { Upload } from 'lucide-react';
import { api } from '../services/api';
import { ESTADOS, TIPOS, COLORES, siguienteParaEntregar } from '../utils/estadosActividad';
import { ActividadModal } from '../components/ActividadPanel';
import Henry from '../components/henry/Henry';
import HenryAviso from '../components/henry/HenryAviso';
import { Skeleton, SkeletonTablero } from '../components/Skeleton';
import './BoardPage.css';

const COLUMNAS_ESTADO = ['PENDIENTE', 'POR_CORREGIR', 'EN_REVISION', 'APROBADA', 'VENCIDA'];

const fechaCorta = (d) => d.toLocaleDateString('es-EC', { day: 'numeric', month: 'short' });
const hora = (d) => d.toLocaleTimeString('es-EC', { hour: '2-digit', minute: '2-digit' });

function textoVence(a) {
  if (a.dias_restantes < 0) return 'Venció';
  if (a.dias_restantes < 1) return 'Vence hoy';
  if (a.dias_restantes < 2) return 'Vence mañana';
  return `Vence en ${Math.floor(a.dias_restantes)} días`;
}

/** Anillos concéntricos: uno por curso, con el avance total en el centro. */
function Anillos({ cursos, colorDe, porcentaje, aprobadas, total }) {
  const size = 230;
  const grosor = Math.max(8, Math.min(16, 70 / Math.max(cursos.length, 1)));
  const separacion = 4;
  return (
    <svg width="100%" viewBox={`0 0 ${size} ${size}`} style={{ maxWidth: size, display: 'block', margin: '0 auto' }} role="img"
      aria-label={`Avance total ${porcentaje}%`}>
      {cursos.map((c, i) => {
        const r = size / 2 - grosor / 2 - i * (grosor + separacion) - 2;
        if (r <= grosor) return null;
        const largo = 2 * Math.PI * r;
        const { color, tinte } = colorDe(c.curso_id);
        return (
          <g key={c.curso_id} transform={`rotate(-90 ${size / 2} ${size / 2})`}>
            <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={tinte} strokeWidth={grosor} />
            <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={grosor} strokeLinecap="round"
              strokeDasharray={`${(largo * c.porcentaje) / 100} ${largo}`}>
              <title>{`${c.nombre}: ${c.porcentaje}%`}</title>
            </circle>
          </g>
        );
      })}
      <text x="50%" y="48%" textAnchor="middle" fontSize="30" fontWeight="700" fill="var(--color-uide)">{Math.round(porcentaje)}%</text>
      <text x="50%" y="60%" textAnchor="middle" fontSize="13" fill="var(--text-sec)">{aprobadas}/{total} aprobadas</text>
    </svg>
  );
}

export default function BoardPage({ onNavigate, onIrACurso }) {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [agrupar, setAgrupar] = useState('curso');
  const [abierta, setAbierta] = useState(null); // actividad abierta en la ventana de entrega

  useEffect(() => {
    api.getBoard().then(setDatos).catch((e) => setError(e.message));
  }, []);

  const colorDe = useMemo(() => {
    const mapa = {};
    (datos?.cursos || []).forEach((c, i) => { mapa[c.curso_id] = COLORES[i % COLORES.length]; });
    return (id) => mapa[id] || COLORES[0];
  }, [datos]);
  const cursoDe = (id) => datos.cursos.find((c) => c.curso_id === id) || {};

  if (error) return <div className="notice-danger">{error}</div>;
  if (!datos) {
    // Título y botones ya están listos; el resumen y el tablero esperan datos
    return (
      <div>
        <div style={{ marginBottom: '20px' }}>
          <h1>Mis actividades</h1>
          <Skeleton w={340} h={20} style={{ marginTop: '6px' }} />
        </div>
        <div className="board-toolbar">
          <div className="board-switch">
            <button type="button" className="on">Por curso</button>
            <button type="button" disabled>Por estado</button>
          </div>
          <button type="button" className="btn btn-primary" disabled><Upload size={15} /> <span>Entregar una actividad</span></button>
        </div>
        <SkeletonTablero />
      </div>
    );
  }

  const recargar = () => api.getBoard().then(setDatos).catch(() => {});
  // Al tocar una actividad se abre aquí mismo, con su descripción y el lugar para subir el archivo
  const abrirActividad = (a) => setAbierta(a);
  // Los botones "Entregar" abren la próxima actividad que vence
  const irAEntregar = () => {
    const siguiente = siguienteParaEntregar(datos.actividades);
    if (siguiente) setAbierta(siguiente);
  };
  const vencidas = datos.actividades.filter((a) => a.estado === 'VENCIDA').length;
  const todoAprobado = datos.resumen.total > 0 && datos.resumen.aprobadas === datos.resumen.total;

  const Tarjeta = ({ a }) => {
    const est = ESTADOS[a.estado] || ESTADOS.PENDIENTE;
    const Icono = est.icon;
    const limite = new Date(a.fecha_limite);
    return (
      <button type="button" className="kanban-card" style={{ '--card-color': colorDe(a.curso_id).color }} onClick={() => abrirActividad(a)}
        title="Abrir la actividad para ver su descripción, entregar o ver la calificación">
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
          <span className="kc-title">{a.titulo}</span>
          {(a.vence_pronto || a.estado === 'VENCIDA') && (
            <Henry estado="preocupado" soloCabeza size={38} className="henry-esquina"
              titulo={a.estado === 'VENCIDA' ? 'Henry está preocupado: la actividad venció' : 'Henry está preocupado: vence pronto'} />
          )}
        </div>
        <div className="kc-meta">
          {agrupar === 'estado' && <>{cursoDe(a.curso_id).codigo} · </>}{TIPOS[a.tipo] || a.tipo} · {a.ponderacion} pts{a.nota != null && <> · nota {a.nota}</>}
        </div>
        <div className="kc-meta">Entrega hasta: {fechaCorta(limite)}, {hora(limite)}</div>
        {a.fecha_entrega && (
          <div className="kc-meta">
            Entregó el {fechaCorta(new Date(a.fecha_entrega))} a las {hora(new Date(a.fecha_entrega))}{a.entrega_tardia ? ' (tarde)' : ''}
          </div>
        )}
        <div className="kc-flag" style={{ color: a.vence_pronto ? 'var(--status-danger-text)' : est.color }}>
          <Icono size={13} /> {a.vence_pronto ? textoVence(a) : est.label}
          {a.intentos_usados > 0 && a.estado !== 'APROBADA' && <span style={{ fontWeight: 500, textTransform: 'none' }}>· intento {a.intentos_usados}/{a.max_reenvios}</span>}
        </div>
      </button>
    );
  };

  // ---------- Tablero ----------
  const columnas = agrupar === 'curso'
    ? datos.cursos.map((c) => ({
      clave: c.curso_id, titulo: c.nombre, sub: `${c.codigo} · ${c.porcentaje}% completado`, color: colorDe(c.curso_id).color, porcentaje: c.porcentaje,
      // Primero lo que hay que hacer, luego lo demás
      items: datos.actividades.filter((a) => a.curso_id === c.curso_id)
        .sort((x, y) => (['APROBADA', 'EN_REVISION'].includes(x.estado) - ['APROBADA', 'EN_REVISION'].includes(y.estado)) || (new Date(x.fecha_limite) - new Date(y.fecha_limite))),
    }))
    : COLUMNAS_ESTADO.map((e) => ({
      clave: e, titulo: ESTADOS[e].label, color: ESTADOS[e].color,
      items: datos.actividades.filter((a) => a.estado === e || (e === 'PENDIENTE' && a.estado === 'PROXIMA') || (e === 'VENCIDA' && a.estado === 'RECHAZADA')),
    })).map((c) => ({ ...c, sub: `${c.items.length} actividad(es)` }));

  return (
    <div>
      <div style={{ marginBottom: '20px' }}>
        <h1>Mis actividades</h1>
        <p style={{ color: 'var(--text-sec)' }}>
          {datos.resumen.pendientes} por hacer · {datos.resumen.aprobadas} de {datos.resumen.total} aprobadas
          {datos.resumen.vencen_pronto > 0 && <> · <strong style={{ color: 'var(--status-danger-text)' }}>{datos.resumen.vencen_pronto} vence(n) en {datos.dias_alerta} días o menos</strong></>}
        </p>
      </div>

      {(datos.resumen.vencen_pronto > 0 || vencidas > 0) && (
        <HenryAviso estado="preocupado" titulo={vencidas > 0 ? 'Henry está preocupado por ti' : '¡Ojo! Se acerca una fecha límite'}
          accion={<button type="button" className="btn btn-primary" onClick={irAEntregar}><Upload size={15} /> <span>Entregar ahora</span></button>}>
          {vencidas > 0 && <>{vencidas === 1 ? 'Una actividad venció' : `${vencidas} actividades vencieron`} sin entrega; escríbele a tu tutor para ver cómo seguir. </>}
          {datos.resumen.vencen_pronto > 0 && <>{datos.resumen.vencen_pronto === 1 ? 'Una actividad vence' : `${datos.resumen.vencen_pronto} actividades vencen`} en {datos.dias_alerta} días o menos. ¡Tú puedes!</>}
        </HenryAviso>
      )}
      {todoAprobado && (
        <HenryAviso estado="celebrando" titulo="¡Aprobaste todas tus actividades!">
          Henry está orgulloso de ti. Revisa tus certificados en la sección Certificados.
        </HenryAviso>
      )}

      <div className="board-toolbar">
        <div className="board-switch">
          <button type="button" className={agrupar === 'curso' ? 'on' : ''} onClick={() => setAgrupar('curso')}>Por curso</button>
          <button type="button" className={agrupar === 'estado' ? 'on' : ''} onClick={() => setAgrupar('estado')}>Por estado</button>
        </div>
        <button type="button" className="btn btn-primary" onClick={irAEntregar}><Upload size={15} /> <span>Entregar una actividad</span></button>
      </div>

      {datos.cursos.length > 0 && (
        <div className="card board-avance">
          <Anillos cursos={datos.cursos} colorDe={colorDe} porcentaje={datos.resumen.porcentaje} aprobadas={datos.resumen.aprobadas} total={datos.resumen.total} />
          <div>
            <h3 style={{ marginBottom: '10px' }}>Mi avance</h3>
            <div className="ring-legend">
              {datos.cursos.map((c) => (
                <span key={c.curso_id}><i style={{ background: colorDe(c.curso_id).color }} />{c.codigo} · {c.nombre} {c.porcentaje}%</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {datos.cursos.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', color: 'var(--text-sec)' }}>Cuando se inscriba en una convocatoria, aquí verá sus cursos y actividades.</div>
      ) : (
        <div className="kanban">
          {columnas.map((col) => (
            <div key={col.clave} className="kanban-col" style={{ '--col-color': col.color }}>
              <div className="kanban-col-head">
                <strong>{col.titulo} ({col.items.length})</strong>
                <small>{col.sub}</small>
                {col.porcentaje != null && <div className="kanban-bar"><span style={{ width: `${col.porcentaje}%` }} /></div>}
              </div>
              {col.items.length === 0 ? <div className="kanban-empty">Sin actividades</div> : col.items.map((a) => <Tarjeta key={`${a.inscripcion_id}-${a.id}`} a={a} />)}
            </div>
          ))}
        </div>
      )}
      <ActividadModal resumen={abierta} onClose={() => setAbierta(null)} onCambio={recargar} onIrACurso={onIrACurso} />
    </div>
  );
}
