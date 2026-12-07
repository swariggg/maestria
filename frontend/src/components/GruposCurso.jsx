import React, { useState, useEffect, useCallback } from 'react';
import { Users, Plus, LogOut, UserPlus, Lock, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import Badge from './Badge';

/**
 * Grupos de un curso para las actividades grupales.
 * Los postulantes arman o eligen su grupo; el tutor y la coordinación solo lo ven.
 * Una actividad grupal se entrega una vez y la nota es para todo el grupo.
 */
export default function GruposCurso({ curso, rol }) {
  const [data, setData] = useState(null);
  const [nombre, setNombre] = useState('');
  const [mostrarForm, setMostrarForm] = useState(false);
  const [mensaje, setMensaje] = useState(null);
  const [trabajando, setTrabajando] = useState(false);
  const esPostulante = rol === 'POSTULANTE';

  const cargar = useCallback(async () => {
    try {
      setData(await api.getGroups(curso.id));
    } catch (err) {
      setData(null);
      setMensaje({ tipo: 'error', texto: err.message });
    }
  }, [curso.id]);

  useEffect(() => {
    setData(null);
    setMensaje(null);
    setMostrarForm(false);
    cargar();
  }, [cargar]);

  const hacer = async (accion) => {
    setMensaje(null);
    setTrabajando(true);
    try {
      const r = await accion();
      setMensaje({ tipo: 'ok', texto: r.mensaje });
      setNombre('');
      setMostrarForm(false);
      await cargar();
    } catch (err) {
      setMensaje({ tipo: 'error', texto: err.message });
    } finally {
      setTrabajando(false);
    }
  };

  if (!data && !mensaje) return null;

  const tengoGrupo = !!data?.mi_grupo_id;
  const sinGrupo = data ? (Array.isArray(data.sin_grupo) ? data.sin_grupo : null) : null;
  const cuantosSinGrupo = data ? (Array.isArray(data.sin_grupo) ? data.sin_grupo.length : data.sin_grupo) : 0;

  return (
    <div id="grupos-curso" className="card" style={{ margin: '24px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap', marginBottom: '6px' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Users size={20} color="var(--color-navy)" /> Grupos de {curso.nombre}
        </h3>
        {esPostulante && data && !tengoGrupo && !data.motivo_bloqueo && (
          <button className="btn btn-primary" onClick={() => setMostrarForm(!mostrarForm)}>
            <Plus size={16} /> <span>Crear un grupo</span>
          </button>
        )}
      </div>

      {data && (
        <p style={{ margin: '0 0 14px', fontSize: '0.875rem', color: 'var(--text-sec)' }}>
          Las actividades grupales se entregan una sola vez y la nota es para todo el grupo. Cada grupo puede tener hasta{' '}
          <strong>{data.integrantes_por_grupo}</strong> personas.
          {data.actividades_grupales > 0
            ? ` Este curso tiene ${data.actividades_grupales} actividad(es) grupal(es).`
            : ' Por ahora este curso no tiene actividades grupales.'}
          {esPostulante && ' Una vez que tu grupo entregue una actividad grupal, sus integrantes ya no cambian.'}
        </p>
      )}

      {mensaje && (
        <div className={mensaje.tipo === 'error' ? 'notice-danger' : 'notice-success'} style={{ marginBottom: '12px' }}>{mensaje.texto}</div>
      )}
      {esPostulante && data?.motivo_bloqueo && (
        <div className="notice-warning" style={{ marginBottom: '12px' }}>
          <AlertCircle size={16} /> <span>{data.motivo_bloqueo}</span>
        </div>
      )}

      {mostrarForm && (
        <form
          onSubmit={(e) => { e.preventDefault(); hacer(() => api.createGroup(curso.id, nombre)); }}
          style={{ padding: '14px', borderRadius: '14px', background: 'var(--surface-muted)', marginBottom: '16px' }}
        >
          <div className="form-group">
            <label className="form-label">Nombre del grupo</label>
            <input className="form-input" value={nombre} minLength={3} maxLength={60} placeholder="Por ejemplo: Los Algoritmos"
              onChange={(e) => setNombre(e.target.value)} required autoFocus />
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
            <button type="button" className="btn btn-outline" onClick={() => setMostrarForm(false)}>Cancelar</button>
            <button type="submit" className="btn btn-primary" disabled={trabajando}>Crear y entrar</button>
          </div>
        </form>
      )}

      {data && data.grupos.length === 0 && (
        <small>
          Todavía no hay grupos en este curso.{esPostulante && !data.motivo_bloqueo ? ' Crea el primero e invita a tus compañeros a unirse.' : ''}
        </small>
      )}

      {data && data.grupos.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '12px' }}>
          {data.grupos.map((g) => (
            <div key={g.id} style={{
              padding: '14px', borderRadius: '14px', background: '#FFFFFF',
              border: g.es_mio ? '2px solid var(--color-uide)' : '1px solid var(--border-light)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                <strong>{g.nombre}</strong>
                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                  {g.bloqueado && <span title="Ya entregó una actividad grupal: sus integrantes quedaron fijos"><Lock size={14} color="var(--text-sec)" /></span>}
                  {g.es_mio && <Badge type="APROBADO" text="Mi grupo" />}
                </div>
              </div>
              <ul style={{ listStyle: 'none', margin: 0, padding: 0, fontSize: '0.875rem' }}>
                {g.integrantes.map((i, idx) => (
                  <li key={idx} style={{ padding: '2px 0', fontWeight: i.soy_yo ? 700 : 400 }}>{i.nombre}{i.soy_yo ? ' (tú)' : ''}</li>
                ))}
              </ul>
              <small style={{ display: 'block', marginTop: '6px', color: 'var(--text-sec)' }}>
                {g.lleno ? 'Grupo completo' : `${g.cupos_libres} lugar(es) libre(s)`}
              </small>
              {esPostulante && g.es_mio && (
                <button className="btn btn-outline" style={{ marginTop: '10px', padding: '6px 12px' }} disabled={trabajando || g.bloqueado}
                  title={g.bloqueado ? 'Tu grupo ya entregó una actividad grupal; habla con tu tutor si hay un problema' : 'Salir de este grupo'}
                  onClick={() => hacer(() => api.leaveGroup(g.id))}>
                  <LogOut size={14} /> <span>Salir del grupo</span>
                </button>
              )}
              {esPostulante && !tengoGrupo && !data.motivo_bloqueo && (
                <button className="btn btn-secondary" style={{ marginTop: '10px', padding: '6px 12px' }}
                  disabled={trabajando || g.lleno || g.bloqueado}
                  title={g.bloqueado ? 'Este grupo ya entregó una actividad grupal' : g.lleno ? 'El grupo está completo' : 'Unirme a este grupo'}
                  onClick={() => hacer(() => api.joinGroup(g.id))}>
                  <UserPlus size={14} /> <span>Unirme</span>
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {data && cuantosSinGrupo > 0 && (
        <div style={{ marginTop: '14px', fontSize: '0.85rem', color: 'var(--text-sec)' }}>
          {sinGrupo
            ? <>Todavía sin grupo ({cuantosSinGrupo}): <strong>{sinGrupo.join(', ')}</strong>.</>
            : <>{cuantosSinGrupo} compañero(s) del curso todavía no tienen grupo.</>}
        </div>
      )}
    </div>
  );
}
