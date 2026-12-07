import React from 'react';
import './Skeleton.css';

/*
 * Esqueletos de carga. Cada uno copia la estructura (mismas clases y medidas) de lo que reemplaza.
 * Las pantallas muestran primero lo que ya está listo (títulos, botones, portada) y usan estos solo en lo que espera datos.
 */
export function Skeleton({ w = '100%', h = 14, r = 8, inline = false, style }) {
  return <span className={`sk${inline ? ' sk-inline' : ''}`} style={{ width: w, height: h, borderRadius: r, ...style }} aria-hidden="true" />;
}

/** Envoltorio accesible: los lectores de pantalla oyen "Cargando…" una sola vez. */
export function Cargando({ etiqueta = 'Cargando…', children, ...resto }) {
  return (
    <div role="status" aria-busy="true" aria-live="polite" {...resto}>
      <span className="sr-only">{etiqueta}</span>
      {children}
    </div>
  );
}

export function SkeletonKpis({ n = 4, auto = false }) {
  return (
    <div className="grid-cols-4 kpi-grid" style={{ marginBottom: auto ? '24px' : '28px', ...(auto ? { gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))' } : {}) }} aria-hidden="true">
      {Array.from({ length: n }, (_, i) => (
        <div className="card" key={i}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div className="sk-pila" style={{ flex: 1 }}>
              <Skeleton w="55%" h={13} />
              <Skeleton w={70} h={34} r={10} />
            </div>
            <Skeleton w={44} h={44} r={22} />
          </div>
          <Skeleton w="75%" h={13} style={{ marginTop: '12px' }} />
        </div>
      ))}
    </div>
  );
}

/** Tabla con las mismas clases que las reales: el alto de cada fila sale del propio CSS. */
export function SkeletonTable({ cols = 5, rows = 5, dosLineas = true, anchos }) {
  const ancho = (i) => (anchos && anchos[i]) || ['70%', '55%', '45%', '60%', '40%', '50%', '35%'][i % 7];
  return (
    <div className="table-responsive" style={{ border: 'none' }} aria-hidden="true">
      <table className="table">
        <thead>
          <tr>{Array.from({ length: cols }, (_, i) => <th key={i}><Skeleton w="60%" h={12} /></th>)}</tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }, (_, f) => (
            <tr key={f}>
              {Array.from({ length: cols }, (_, c) => (
                <td key={c}>
                  <Skeleton w={ancho(c)} h={16} />
                  {dosLineas && c === 0 && <Skeleton w="45%" h={11} style={{ marginTop: '6px' }} />}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Tarjetas de curso (mismo alto que CourseTile). */
export function SkeletonTiles({ n = 3 }) {
  return (
    <div className="course-tiles" aria-hidden="true">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="card" style={{ display: 'flex', gap: '12px', alignItems: 'flex-start', padding: '16px', borderRadius: '22px', minHeight: '112px' }}>
          <Skeleton w={62} h={62} r={18} />
          <div className="sk-pila" style={{ flex: 1 }}>
            <Skeleton w="35%" h={12} />
            <Skeleton w="85%" h={18} />
            <Skeleton w="60%" h={12} />
            <Skeleton w="75%" h={12} />
          </div>
        </div>
      ))}
    </div>
  );
}

/** Campos de formulario: etiqueta + campo de la altura de .form-input. */
export function SkeletonCampos({ n = 6, columnas = 2 }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: `repeat(${columnas}, minmax(0, 1fr))`, gap: '16px 14px' }} aria-hidden="true">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="sk-pila" style={{ gap: '6px' }}>
          <Skeleton w="45%" h={12} />
          <Skeleton h={48} r={999} />
        </div>
      ))}
    </div>
  );
}

/** Mi Perfil mientras llega: cabecera real (la pone la página) y dos tarjetas. */
export function SkeletonPerfil() {
  return (
    <Cargando etiqueta="Cargando tu perfil…">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '24px', alignItems: 'start' }} aria-hidden="true">
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px' }}>
            <Skeleton w={170} h={22} />
            <Skeleton w={90} h={24} r={999} />
          </div>
          <div style={{ padding: '14px', borderRadius: '16px', background: 'var(--surface-muted)', marginBottom: '16px' }}>
            <div className="sk-fila" style={{ alignItems: 'flex-start' }}>
              <Skeleton w={76} h={76} r={38} />
              <div className="sk-pila" style={{ flex: 1 }}><Skeleton w={110} h={34} r={999} /><Skeleton w="60%" h={12} /></div>
            </div>
            <Skeleton w="45%" h={16} style={{ marginTop: '14px' }} />
            <Skeleton w="70%" h={13} style={{ marginTop: '8px' }} />
          </div>
          <SkeletonCampos n={12} />
          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '18px' }}><Skeleton w={150} h={44} r={999} /></div>
        </div>
        <div className="card">
          <Skeleton w={160} h={22} style={{ marginBottom: '16px' }} />
          <div className="sk-pila" style={{ gap: '10px' }}>
            {[0, 1, 2].map((i) => (
              <div key={i} style={{ padding: '14px 16px', borderRadius: '14px', border: '1px solid var(--border-light)' }}>
                <Skeleton w="50%" h={16} /><Skeleton w="75%" h={12} style={{ marginTop: '8px' }} /><Skeleton w="40%" h={12} style={{ marginTop: '6px' }} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </Cargando>
  );
}

/** Documentos de la inscripción. */
export function SkeletonDocumentos({ n = 3 }) {
  return (
    <Cargando etiqueta="Cargando documentos…">
      <div aria-hidden="true">
        <div style={{ display: 'flex', justifyContent: 'space-between', margin: '0 0 14px' }}><Skeleton w="45%" h={14} /><Skeleton w={150} h={26} r={999} /></div>
        <div className="sk-pila" style={{ gap: '10px' }}>
          {Array.from({ length: n }, (_, i) => (
            <div key={i} style={{ padding: '14px 16px', borderRadius: '14px', border: '1px solid var(--border-light)', background: 'var(--surface-muted)', display: 'flex', justifyContent: 'space-between', gap: '12px' }}>
              <div className="sk-pila" style={{ flex: 1 }}><Skeleton w="45%" h={16} /><Skeleton w="70%" h={12} /><Skeleton w="50%" h={12} /></div>
              <Skeleton w={96} h={32} r={999} />
            </div>
          ))}
        </div>
      </div>
    </Cargando>
  );
}

/** Una actividad abierta (página o ventana): título, fechas, estado, detalles y zona de entrega. */
export function ActividadSkeleton() {
  return (
    <Cargando etiqueta="Abriendo la actividad…">
      <div className="ap" aria-hidden="true">
        <div className="ap-head">
          <div style={{ flex: 1, minWidth: 0 }}><Skeleton w="55%" h={30} /><Skeleton w={300} h={16} style={{ marginTop: '10px' }} /></div>
          <Skeleton w={130} h={34} />
        </div>
        <div className="ap-badges"><Skeleton w={96} h={26} r={999} /><Skeleton w={96} h={26} r={999} /></div>
        <div className="ap-facts"><Skeleton w={260} h={14} /><Skeleton w={420} h={14} style={{ marginTop: '8px' }} /></div>
        <div className="ap-detalles">
          <Skeleton w={90} h={18} />
          <div className="ap-detalles-body sk-pila"><Skeleton w="90%" h={14} /><Skeleton w="80%" h={14} /><Skeleton w="35%" h={12} /></div>
        </div>
        <ZonaEntregaSkeleton />
      </div>
    </Cargando>
  );
}

export function ZonaEntregaSkeleton() {
  return (
    <div className="ap-subida" aria-hidden="true">
      <Skeleton h={168} r={18} />
      <div className="ap-acciones"><Skeleton w={170} h={44} r={999} /></div>
    </div>
  );
}

/** Tablero de actividades: tarjeta de avance y columnas con tarjetas. */
export function SkeletonTablero() {
  return (
    <Cargando etiqueta="Cargando tus actividades…">
      <div aria-hidden="true">
        <div className="card board-avance">
          <Skeleton w={200} h={200} r={100} />
          <div className="sk-pila" style={{ gap: '12px' }}><Skeleton w={110} h={20} /><Skeleton w="55%" h={14} /><Skeleton w="48%" h={14} /></div>
        </div>
        <div className="kanban">
          {[3, 2].map((n, c) => (
            <div key={c} className="sk-columna-kanban">
              <Skeleton w="70%" h={18} /><Skeleton w="45%" h={12} />
              {Array.from({ length: n }, (_, i) => (
                <div className="sk-tarjeta-kanban" key={i}>
                  <Skeleton w="80%" h={17} /><Skeleton w="55%" h={12} /><Skeleton w="65%" h={12} /><Skeleton w="40%" h={13} />
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>
    </Cargando>
  );
}

/** Dashboard: lo que sigue a la portada, según el rol. */
export function SkeletonDashboard({ rol }) {
  if (rol !== 'POSTULANTE') {
    return (
      <Cargando etiqueta="Cargando indicadores…">
        <SkeletonKpis n={8} auto />
        <div className="card" style={{ marginBottom: '28px' }} aria-hidden="true">
          <Skeleton w={190} h={22} /><Skeleton w="55%" h={13} style={{ margin: '8px 0 18px' }} />
          <Skeleton h={150} r={18} />
        </div>
        <div className="card" aria-hidden="true">
          <Skeleton w={260} h={22} style={{ marginBottom: '16px' }} />
          <SkeletonTable cols={4} rows={4} />
        </div>
      </Cargando>
    );
  }
  return (
    <Cargando etiqueta="Cargando tus indicadores…">
      <SkeletonKpis n={4} />
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px', alignItems: 'start' }} aria-hidden="true">
        <div style={{ gridColumn: 'span 2', minWidth: 0 }}>
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <Skeleton w={260} h={22} /><Skeleton w={190} h={44} r={999} />
            </div>
            <SkeletonTable cols={7} rows={4} />
          </div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', minWidth: 0 }}>
          <div className="card">
            <Skeleton w={130} h={20} style={{ marginBottom: '14px' }} />
            <div className="sk-pila" style={{ gap: '12px' }}>
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="sk-fila"><Skeleton w={48} h={52} r={10} /><div className="sk-pila" style={{ flex: 1 }}><Skeleton w="80%" h={14} /><Skeleton w="60%" h={11} /></div></div>
              ))}
            </div>
          </div>
          <div className="card">
            <Skeleton w={90} h={20} style={{ marginBottom: '14px' }} />
            <Skeleton h={44} r={12} />
          </div>
        </div>
      </div>
    </Cargando>
  );
}
