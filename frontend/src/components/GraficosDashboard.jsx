import React from 'react';
import './GraficosDashboard.css';

/*
 * Gráficos del dashboard (administrador, coordinador y tutor). Los datos vienen calculados del backend
 * (services/graficos.py) con lo que cada rol puede ver. Sin librerías: barras en HTML/CSS.
 * Cada parte lleva su número escrito y su nombre, así el color nunca es la única pista.
 */

const ESTADOS_PROGRAMA = [
  { clave: 'en_marcha', etiqueta: 'En marcha', color: '#2458B3' },
  { clave: 'aprobados', etiqueta: 'Aprobados', color: '#2E7D32' },
  { clave: 'cerrados', etiqueta: 'No aprobados o retirados', color: '#9AA3B5' },
];

const ESTADOS_ACTIVIDAD = [
  { clave: 'completadas', etiqueta: 'Completadas (aprobadas)', corta: 'Completadas', color: '#2E7D32' },
  { clave: 'en_revision', etiqueta: 'En revisión del tutor', corta: 'En revisión', color: '#2458B3' },
  { clave: 'por_corregir', etiqueta: 'Por corregir', corta: 'Por corregir', color: '#D49B00' },
  { clave: 'por_entregar', etiqueta: 'Por entregar (en plazo)', corta: 'Por entregar', color: '#9AA3B5' },
  { clave: 'vencidas', etiqueta: 'Vencidas sin entregar', corta: 'Vencidas', color: '#C0392B' },
];

const FECHAS = [
  { clave: 'a_tiempo', etiqueta: 'Entregadas a tiempo', color: '#2E7D32' },
  { clave: 'tarde', etiqueta: 'Entregadas tarde', color: '#D49B00' },
  { clave: 'sin_entregar', etiqueta: 'Vencidas sin entregar', color: '#C0392B' },
  { clave: 'en_plazo', etiqueta: 'Aún en plazo', color: '#9AA3B5' },
];

const RAMPA_AVANCE = ['#C9D6EE', '#8FAADB', '#4F79C4', '#1F4A99'];

function BarraApilada({ partes, alto = 14, nombre }) {
  const total = partes.reduce((s, p) => s + p.valor, 0);
  if (!total) return <div className="gd-barra gd-vacia" style={{ height: alto }} aria-hidden="true" />;
  return (
    <div className="gd-barra" style={{ height: alto }} role="img"
      aria-label={`${nombre}: ${partes.filter((p) => p.valor).map((p) => `${p.etiqueta} ${p.valor}`).join(', ')}`}>
      {partes.filter((p) => p.valor > 0).map((p) => (
        <span key={p.etiqueta} className="gd-seg" style={{ flexGrow: p.valor, background: p.color }}
          title={`${p.etiqueta}: ${p.valor} de ${total} (${Math.round((100 * p.valor) / total)} %)`} />
      ))}
    </div>
  );
}

function Leyenda({ items }) {
  return (
    <ul className="gd-leyenda">
      {items.map((i) => (
        <li key={i.etiqueta}><span className="gd-punto" style={{ background: i.color }} aria-hidden="true" />{i.etiqueta}</li>
      ))}
    </ul>
  );
}

function Tarjeta({ titulo, ayuda, children, ancha }) {
  return (
    <section className={`card gd-tarjeta${ancha ? ' gd-ancha' : ''}`}>
      <h3>{titulo}</h3>
      {ayuda && <p className="gd-ayuda">{ayuda}</p>}
      {children}
    </section>
  );
}

function SinDatos({ children }) {
  return <p className="gd-sin-datos">{children}</p>;
}

export default function GraficosDashboard({ graficos, rol }) {
  if (!graficos || !graficos.avance_tramos) return null;
  const { por_programa = [], avance_tramos = [], actividades = [], actividades_totales = {},
    cumplimiento_fechas = {}, seguimientos_por_tutor = [] } = graficos;

  const maxTramo = Math.max(1, ...avance_tramos.map((t) => t.postulantes));
  const enMarcha = avance_tramos.reduce((s, t) => s + t.postulantes, 0);
  const maxSeg = Math.max(1, ...seguimientos_por_tutor.map((t) => t.total));
  const pctATiempo = cumplimiento_fechas.porcentaje_a_tiempo;

  return (
    <div className="gd-grid" aria-label="Gráficos del proceso">
      {rol !== 'TUTOR' && (
        <Tarjeta titulo="Postulantes por programa" ayuda="Inscripciones de cada maestría según cómo va su proceso.">
          {por_programa.length === 0 ? <SinDatos>Aún no hay inscripciones.</SinDatos> : (
            <>
              <ul className="gd-filas">
                {por_programa.map((p) => (
                  <li key={p.codigo}>
                    <div className="gd-fila-cab">
                      <span className="gd-nombre" title={p.nombre}>{p.nombre}</span>
                      <strong>{p.total}</strong>
                    </div>
                    <BarraApilada nombre={p.nombre} partes={ESTADOS_PROGRAMA.map((e) => ({ ...e, valor: p[e.clave] }))} />
                    <small className="gd-detalle">
                      {ESTADOS_PROGRAMA.map((e) => `${e.etiqueta}: ${p[e.clave]}`).join(' · ')}
                    </small>
                  </li>
                ))}
              </ul>
              <Leyenda items={ESTADOS_PROGRAMA} />
            </>
          )}
        </Tarjeta>
      )}

      <Tarjeta titulo="Avance de los postulantes" ayuda={`Postulantes con el proceso en marcha (${enMarcha}), agrupados de 25 en 25 % de avance.`}>
        <div className="gd-columnas" role="img"
          aria-label={avance_tramos.map((t) => `${t.tramo}: ${t.postulantes}`).join(', ')}>
          {avance_tramos.map((t, i) => (
            <div key={t.tramo} className="gd-col" title={`${t.tramo}: ${t.postulantes} postulantes`}>
              <span className="gd-col-valor">{t.postulantes}</span>
              <div className="gd-col-pista">
                <div className="gd-col-barra" style={{ height: `${(100 * t.postulantes) / maxTramo}%`, background: RAMPA_AVANCE[i] }} />
              </div>
              <span className="gd-col-eje">{t.tramo}</span>
            </div>
          ))}
        </div>
      </Tarjeta>

      <Tarjeta titulo="Cumplimiento de fechas" ayuda="Entregas de cada postulante en cada actividad, según la fecha límite (se cuenta el primer envío).">
        <div className="gd-heroe">
          <strong>{pctATiempo == null ? '—' : `${pctATiempo} %`}</strong>
          <span>a tiempo, de las actividades cuyo plazo ya venció o que ya se entregaron</span>
        </div>
        <BarraApilada alto={18} nombre="Cumplimiento de fechas" partes={FECHAS.map((f) => ({ ...f, valor: cumplimiento_fechas[f.clave] || 0 }))} />
        <ul className="gd-cifras">
          {FECHAS.map((f) => (
            <li key={f.clave}><span className="gd-punto" style={{ background: f.color }} aria-hidden="true" />
              <span>{f.etiqueta}</span><strong>{cumplimiento_fechas[f.clave] || 0}</strong></li>
          ))}
        </ul>
      </Tarjeta>

      <Tarjeta titulo={rol === 'TUTOR' ? 'Mis seguimientos' : 'Seguimientos por tutor'} ayuda="Contactos registrados con los postulantes y si el postulante respondió.">
        {seguimientos_por_tutor.length === 0 ? <SinDatos>Aún no hay seguimientos registrados.</SinDatos> : (
          <>
            <ul className="gd-filas">
              {seguimientos_por_tutor.map((t) => (
                <li key={t.tutor_id}>
                  <div className="gd-fila-cab">
                    <span className="gd-nombre">{t.tutor}</span>
                    <strong>{t.total}</strong>
                  </div>
                  <div style={{ width: `${(100 * t.total) / maxSeg}%`, minWidth: 24 }}>
                    <BarraApilada nombre={t.tutor} partes={[
                      { etiqueta: 'Con respuesta', valor: t.con_respuesta, color: '#2458B3' },
                      { etiqueta: 'Sin respuesta', valor: t.sin_respuesta, color: '#C2306E' },
                    ]} />
                  </div>
                  <small className="gd-detalle">Con respuesta: {t.con_respuesta} · Sin respuesta: {t.sin_respuesta}</small>
                </li>
              ))}
            </ul>
            <Leyenda items={[{ etiqueta: 'Con respuesta', color: '#2458B3' }, { etiqueta: 'Sin respuesta', color: '#C2306E' }]} />
          </>
        )}
      </Tarjeta>

      <Tarjeta ancha titulo="Actividades pendientes y completadas"
        ayuda={rol === 'TUTOR' ? 'Cada actividad de sus cursos y en qué está cada postulante.' : 'Cada actividad y en qué está cada postulante inscrito en su curso.'}>
        <ul className="gd-totales">
          {ESTADOS_ACTIVIDAD.map((e) => (
            <li key={e.clave} style={{ '--c': e.color }}>
              <strong>{actividades_totales[e.clave] || 0}</strong>
              <span>{e.etiqueta}</span>
            </li>
          ))}
        </ul>
        {actividades.length === 0 ? <SinDatos>Aún no hay actividades con postulantes.</SinDatos> : (
          <div className="table-responsive gd-tabla">
            <table className="table">
              <thead>
                <tr>
                  <th>Actividad</th>
                  <th>Fecha límite</th>
                  <th style={{ minWidth: 160 }}>Estado de los postulantes</th>
                  {ESTADOS_ACTIVIDAD.map((e) => <th key={e.clave} className="gd-num">{e.corta}</th>)}
                </tr>
              </thead>
              <tbody>
                {actividades.map((a) => (
                  <tr key={a.actividad_id}>
                    <td><div style={{ fontWeight: 600 }}>{a.titulo}</div><small>{a.curso} · {a.postulantes} postulantes</small></td>
                    <td style={{ whiteSpace: 'nowrap' }}>{a.fecha_limite}</td>
                    <td><BarraApilada nombre={a.titulo} partes={ESTADOS_ACTIVIDAD.map((e) => ({ ...e, valor: a[e.clave] }))} /></td>
                    {ESTADOS_ACTIVIDAD.map((e) => <td key={e.clave} className="gd-num">{a[e.clave]}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Leyenda items={ESTADOS_ACTIVIDAD} />
      </Tarjeta>
    </div>
  );
}
