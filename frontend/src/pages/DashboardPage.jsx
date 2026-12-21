import React, { useState, useEffect } from 'react';
import { 
  Users, 
  BookOpen, 
  AlertTriangle, 
  CheckCircle2, 
  Clock, 
  MessageSquareWarning, 
  RefreshCw,
  Calendar,
  FileCheck2,
  Video
} from 'lucide-react';
import { api } from '../services/api';
import Badge from '../components/Badge';
import WelcomeHero from '../components/visual/WelcomeHero';
import { SemaforoPanel } from '../components/Semaforo';
import GraficosDashboard from '../components/GraficosDashboard';
import { SkeletonDashboard } from '../components/Skeleton';
import '../components/ActividadPanel.css';

export default function DashboardPage({ user, onNavigate, onAbrirActividad }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [evalMessage, setEvalMessage] = useState(null);
  const [misAlertas, setMisAlertas] = useState([]);

  const loadStats = async () => {
    try {
      setLoading(true);
      const data = await api.getStats();
      setStats(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
    if (user?.rol?.codigo === 'POSTULANTE') {
      api.getMyAlerts().then(setMisAlertas).catch(() => setMisAlertas([]));
    }
  }, []);

  const handleEvaluateRisks = async () => {
    try {
      setEvaluating(true);
      setEvalMessage(null);
      const res = await api.triggerRiskEvaluation();
      setEvalMessage(`Evaluación completa: ${res.resumen.alto} en Alto Riesgo, ${res.resumen.medio} en Medio Riesgo.`);
      await loadStats();
    } catch (err) {
      setEvalMessage(`Error: ${err.message}`);
    } finally {
      setEvaluating(false);
    }
  };

  const role = user?.rol?.codigo;

  // Abre la página de la actividad (detalle y entrega) directo desde el pendiente o el calendario
  const abrirActividad = (item) => {
    if (onAbrirActividad && item.curso_id && item.actividad_id) {
      onAbrirActividad({ cursoId: item.curso_id, actividadId: item.actividad_id, inscripcionId: item.inscripcion_id, curso: item.curso });
    } else {
      onNavigate?.('board');
    }
  };
  const alTeclear = (item) => (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrirActividad(item); }
  };

  const acciones = (
    <>
        {role === 'POSTULANTE' && (
          <button onClick={() => onNavigate?.('courses')} className="btn btn-primary">
            <BookOpen size={16} />
            <span>Ir a mis cursos</span>
          </button>
        )}
        {['ADMIN', 'COORDINADOR'].includes(role) && (
          <button
            onClick={handleEvaluateRisks}
            className="btn btn-primary"
            disabled={evaluating}
          >
            <RefreshCw size={16} className={evaluating ? 'spin' : ''} />
            <span>{evaluating ? 'Evaluando...' : 'Recalcular Riesgos Ahora'}</span>
          </button>
        )}
    </>
  );

  // La portada ya se puede mostrar: solo lo que espera datos lleva esqueleto
  if (loading) {
    return (
      <div>
        <WelcomeHero user={user}>{acciones}</WelcomeHero>
        <SkeletonDashboard rol={role} />
      </div>
    );
  }

  return (
    <div>
      <WelcomeHero user={user}>{acciones}</WelcomeHero>

      {evalMessage && (
        <div style={{
          backgroundColor: 'var(--color-sec)',
          color: 'var(--color-sec-text)',
          padding: '12px 18px',
          borderRadius: '12px',
          marginBottom: '20px',
          fontSize: '0.9rem',
          fontWeight: 500
        }}>
          {evalMessage}
        </div>
      )}

      {/* KPI del postulante */}
      {role === 'POSTULANTE' && (
      <div className="grid-cols-4 kpi-grid" style={{ marginBottom: '28px' }}>
        <div className="card card-hero">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>TOTAL POSTULANTES</small>
              <h2 style={{ fontSize: '2rem', marginTop: '4px' }}>{stats?.total_postulantes || 0}</h2>
            </div>
            <div className="kpi-icon duo">
              <Users size={22} color="#FFFFFF" />
            </div>
          </div>
          <small style={{ color: 'var(--text-sec)', marginTop: '8px', display: 'block' }}>
            Registrados en el sistema
          </small>
        </div>

        <div className="card card-alert">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>RIESGO ALTO</small>
              <h2 style={{ fontSize: '2rem', marginTop: '4px', color: 'var(--status-danger-text)' }}>
                {stats?.postulantes_riesgo_alto || 0}
              </h2>
            </div>
            <div className="kpi-icon duo">
              <AlertTriangle size={22} color="var(--status-danger-text)" />
            </div>
          </div>
          <small style={{ color: 'var(--text-sec)', marginTop: '8px', display: 'block' }}>
            Inactividad ({stats?.regla_dias_inactividad ?? 7} días) o {stats?.regla_intentos_sin_respuesta ?? 2} contactos sin respuesta
          </small>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>RIESGO MEDIO</small>
              <h2 style={{ fontSize: '2rem', marginTop: '4px', color: 'var(--status-warning-text)' }}>
                {stats?.postulantes_riesgo_medio || 0}
              </h2>
            </div>
            <div className="kpi-icon duo">
              <Clock size={22} color="var(--status-warning-text)" />
            </div>
          </div>
          <small style={{ color: 'var(--text-sec)', marginTop: '8px', display: 'block' }}>
            Entregas próximas o pendientes
          </small>
        </div>

        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>
                {role === 'POSTULANTE' ? 'AVANCE ACADÉMICO' : 'SEGUIMIENTOS TOTALES'}
              </small>
              <h2 style={{ fontSize: '2rem', marginTop: '4px', color: 'var(--status-success-text)' }}>
                {role === 'POSTULANTE' ? `${stats?.porcentaje_cumplimiento_promedio || 0}%` : (stats?.seguimientos_totales || 0)}
              </h2>
            </div>
            <div className="kpi-icon duo">
              {role === 'POSTULANTE' ? <FileCheck2 size={22} color="var(--status-success-text)" /> : <MessageSquareWarning size={22} color="var(--status-success-text)" />}
            </div>
          </div>
          <small style={{ color: 'var(--text-sec)', marginTop: '8px', display: 'block' }}>
            {role === 'POSTULANTE' ? 'Actividades aprobadas' : `${stats?.seguimientos_sin_respuesta || 0} llamadas/mensajes sin respuesta`}
          </small>
        </div>
      </div>
      )}

      {/* Panel ejecutivo: indicadores y semáforo de riesgo */}
      {role !== 'POSTULANTE' && stats && (() => {
        const enRiesgo = (stats.postulantes_riesgo_alto || 0) + (stats.postulantes_riesgo_medio || 0);
        const kpis = [
          { t: 'Total postulantes', v: stats.total_postulantes, d: 'Inscritos en sus programas', icon: Users, hero: true },
          { t: 'Cursos activos', v: stats.cursos_activos, d: 'Cursos preparatorios en marcha', icon: BookOpen },
          { t: 'Aprobados', v: stats.postulantes_aprobados, d: 'Con todos sus certificados verificados', icon: CheckCircle2, color: 'var(--status-success-text)' },
          { t: 'En riesgo', v: enRiesgo, d: `${stats.postulantes_riesgo_alto || 0} en rojo · ${stats.postulantes_riesgo_medio || 0} en amarillo`, icon: AlertTriangle, color: 'var(--status-danger-text)', alerta: enRiesgo > 0 },
          { t: '% de cumplimiento', v: `${stats.porcentaje_cumplimiento_promedio || 0}%`, d: 'Actividades aprobadas sobre el total', icon: FileCheck2 },
          { t: role === 'TUTOR' ? 'Entregas por calificar' : 'Actividades pendientes', v: stats.actividades_pendientes, d: role === 'TUTOR' ? 'Evidencias que esperan su nota' : 'Lo que falta aprobar a los postulantes vigentes', icon: Clock, color: 'var(--status-warning-text)' },
          { t: 'Seguimientos realizados', v: stats.seguimientos_totales, d: `${stats.seguimientos_con_respuesta || 0} con respuesta del postulante`, icon: MessageSquareWarning },
          { t: 'Seguimientos sin respuesta', v: stats.seguimientos_sin_respuesta, d: 'Llamadas o mensajes que no contestó', icon: MessageSquareWarning, color: 'var(--status-danger-text)' },
        ];
        return (
          <>
            <div className="grid-cols-4 kpi-grid" style={{ marginBottom: '24px', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))' }}>
              {kpis.map(({ t, v, d, icon: Icono, color, hero, alerta }) => (
                <div key={t} className={`card${hero ? ' card-hero' : ''}${alerta ? ' card-alert' : ''}`}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <small style={{ color: 'var(--text-sec)', fontWeight: 600, textTransform: 'uppercase' }}>{t}</small>
                      <h2 style={{ fontSize: '2rem', marginTop: '4px', color: hero ? undefined : color }}>{v || 0}</h2>
                    </div>
                    <div className="kpi-icon duo">
                      <Icono size={22} color={hero ? '#FFFFFF' : color} />
                    </div>
                  </div>
                  <small style={{ color: 'var(--text-sec)', marginTop: '8px', display: 'block' }}>{d}</small>
                </div>
              ))}
            </div>

            <div className="card" style={{ marginBottom: '28px' }}>
              <div style={{ marginBottom: '16px' }}>
                <h3>Semáforo de riesgo</h3>
                <small style={{ color: 'var(--text-sec)' }}>Postulantes con proceso en marcha según su nivel de riesgo. Toque un color para ver la lista.</small>
              </div>
              <SemaforoPanel
                alto={stats.postulantes_riesgo_alto || 0}
                medio={stats.postulantes_riesgo_medio || 0}
                bajo={stats.postulantes_riesgo_bajo || 0}
                reglas={{ inactividad: stats.regla_dias_inactividad, intentos: stats.regla_intentos_sin_respuesta, porVencer: stats.regla_dias_por_vencer }}
                onVer={() => onNavigate('applicants')}
              />
            </div>

            <GraficosDashboard graficos={stats.graficos} rol={role} />
          </>
        );
      })()}

      {/* Casos Críticos o Próximos Vencimientos */}
      {role === 'POSTULANTE' ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px', alignItems: 'start' }}>
          <div className="col-doble">
            {stats?.inscripciones?.length > 1 && (
              <div className="card" style={{ marginBottom: '24px' }}>
                <h3 style={{ marginBottom: '12px' }}>Mis programas</h3>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '10px' }}>
                  {stats.inscripciones.map((i) => (
                    <div key={i.inscripcion_id} style={{ padding: '12px 14px', borderRadius: '14px', background: 'var(--surface-muted)', border: '1px solid var(--border-light)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', alignItems: 'center' }}>
                        <strong>{i.programa}</strong>
                        <Badge type={i.estado} />
                      </div>
                      <small style={{ color: 'var(--text-sec)' }}>{i.convocatoria} · Avance {i.porcentaje}%</small>
                    </div>
                  ))}
                </div>
              </div>
            )}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3>Mis Actividades y Fechas Límite</h3>
              <button className="btn btn-outline" onClick={() => onNavigate('board')}>
                Ir a Mis actividades
              </button>
            </div>
            {stats?.proximos_vencimientos?.length > 0 ? (
              <div className="table-responsive">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Actividad</th>
                      <th>Tipo</th>
                      <th>Puntos</th>
                      <th>Fecha Límite</th>
                      <th>Días Restantes</th>
                      <th>Estado</th>
                      <th><span className="sr-only">Abrir</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.proximos_vencimientos.map((act) => (
                      <tr key={`${act.inscripcion_id}-${act.actividad_id}`} className="fila-actividad" tabIndex={0}
                        onClick={() => abrirActividad(act)} onKeyDown={alTeclear(act)}
                        title="Abrir la actividad para ver el detalle y entregar">
                        <td>
                          <div style={{ fontWeight: 600 }}>{act.titulo}</div>
                          {act.curso && <small style={{ color: 'var(--text-sec)' }}>{act.curso}{stats.inscripciones?.length > 1 ? ` · ${act.programa}` : ''}</small>}
                        </td>
                        <td><Badge type={act.tipo} /></td>
                        <td>{act.ponderacion} pts</td>
                        <td>{act.fecha_limite}</td>
                        <td>
                          <strong style={{ color: act.dias_restantes < 5 ? 'var(--status-danger-text)' : 'inherit' }}>
                            {act.vencida ? 'Vencida' : `${act.dias_restantes} días`}
                          </strong>
                        </td>
                        <td>
                          {act.estado_entrega === 'APROBADO' ? (
                            <Badge type="APROBADO" text="APROBADA" />
                          ) : act.estado_entrega === 'REQUIERE_CORRECCION' ? (
                          <Badge type="MEDIO" text="CORREGIR" />
                        ) : act.estado_entrega === 'ENTREGADO' ? (
                            <Badge type="BAJO" text="ENTREGADA" />
                          ) : (
                            <Badge type={act.vencida ? 'ALTO' : (act.dias_restantes <= 5 ? 'MEDIO' : 'BAJO')} text={act.vencida ? 'VENCIDA' : 'EN PLAZO'} />
                          )}
                        </td>
                        <td>
                          <span className="abrir-act">
                            {['PENDIENTE', 'REQUIERE_CORRECCION'].includes(act.estado_entrega) && !act.vencida ? 'Entregar' : 'Ver'} →
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              stats?.total_postulantes === 0 ? (
                <div>
                  <p style={{ color: 'var(--text-sec)', marginBottom: '12px' }}>
                    Aún no está inscrito en ninguna convocatoria de maestría.
                  </p>
                  <button className="btn btn-primary" onClick={() => onNavigate('enrollment')}>
                    Ir a Inscripción
                  </button>
                </div>
              ) : (
                <p style={{ color: 'var(--text-sec)' }}>No tiene actividades pendientes en este momento.</p>
              )
            )}
          </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', minWidth: 0 }}>
            <div className="card">
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <Calendar size={18} color="var(--color-navy)" />
                <span>Calendario</span>
              </h3>
              {(() => {
                const hoy = new Date().toISOString().slice(0, 10);
                const proximos = (stats?.calendario || []).filter((e) => e.fecha.slice(0, 10) >= hoy).slice(0, 8);
                if (proximos.length === 0) return <small>No hay entregas ni sesiones próximas.</small>;
                return (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {proximos.map((e, idx) => {
                      const abre = e.tipo !== 'SESION' && e.actividad_id;
                      return (
                      <div key={idx} style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}
                        {...(abre ? { className: 'cal-actividad', role: 'button', tabIndex: 0, title: 'Abrir la actividad', onClick: () => abrirActividad(e), onKeyDown: alTeclear(e) } : {})}>
                        <div style={{ minWidth: '48px', textAlign: 'center', padding: '6px 4px', borderRadius: '10px', background: e.tipo === 'SESION' ? 'var(--color-sec)' : 'var(--surface-muted)' }}>
                          <div style={{ fontWeight: 700, fontSize: '1.05rem', lineHeight: 1 }}>{e.fecha.slice(8, 10)}</div>
                          <small style={{ fontSize: '0.7rem' }}>{new Date(`${e.fecha.slice(0, 10)}T00:00:00`).toLocaleDateString('es-EC', { month: 'short' })}</small>
                        </div>
                        <div style={{ minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                            {e.tipo === 'SESION' && <Video size={14} />}
                            {e.titulo}
                          </div>
                          <small style={{ color: 'var(--text-sec)', display: 'block' }}>
                            {e.tipo === 'SESION' ? 'Sesión' : 'Entrega'} · {e.fecha.slice(11, 16)} · {e.curso}
                          </small>
                          {e.tipo === 'SESION' && e.url && (
                            <a href={e.url} target="_blank" rel="noopener noreferrer" style={{ fontSize: '0.8rem' }}>Entrar a la sesión</a>
                          )}
                        </div>
                      </div>
                      );
                    })}
                  </div>
                );
              })()}
            </div>

            <div className="card">
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <AlertTriangle size={18} color="var(--status-warning-text)" />
                <span>Avisos</span>
              </h3>
              {misAlertas.filter((a) => !a.resuelta).length === 0 ? (
                <small>Va al día. No tiene avisos pendientes.</small>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {misAlertas.filter((a) => !a.resuelta).map((a) => (
                    <div key={a.id} style={{ padding: '10px 12px', borderRadius: '12px', border: '1px solid var(--border-light)' }}>
                      <Badge type={a.nivel_riesgo} />
                      <small style={{ display: 'block', marginTop: '6px' }}>{a.motivo_detallado}</small>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3>Casos Prioritarios en Riesgo Alto</h3>
              <small style={{ color: 'var(--text-sec)' }}>Postulantes que requieren intervención inmediata del tutor o coordinación</small>
            </div>
            <button className="btn btn-outline" onClick={() => onNavigate('applicants')}>
              Ver Todos los Postulantes
            </button>
          </div>

          {stats?.casos_criticos?.length > 0 ? (
            <div className="table-responsive">
              <table className="table">
                <thead>
                  <tr>
                    <th>Postulante</th>
                    <th>Programa</th>
                    <th>Motivo de Clasificación de Riesgo</th>
                    <th>Acción</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.casos_criticos.map((caso) => (
                    <tr key={caso.id}>
                      <td style={{ fontWeight: 600 }}>{caso.nombre}</td>
                      <td><Badge type="PENDIENTE" text={caso.programa} /></td>
                      <td style={{ color: 'var(--status-danger-text)', fontSize: '0.85rem' }}>{caso.motivo}</td>
                      <td>
                        <button
                          className="btn btn-secondary"
                          style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                          onClick={() => onNavigate('applicants')}
                        >
                          Gestionar Caso
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ padding: '20px', textAlign: 'center', color: 'var(--text-sec)' }}>
              <CheckCircle2 size={32} color="var(--status-success-text)" style={{ margin: '0 auto 8px' }} />
              <p>No existen casos clasificados en Riesgo Alto en este momento.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
