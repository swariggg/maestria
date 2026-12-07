import React, { useState, useEffect, useCallback } from 'react';
import {
  ShieldAlert, RefreshCw, LogIn, KeyRound, Lock, MapPin, Ban, UserCog, Unlock, ChevronLeft, ChevronRight,
} from 'lucide-react';
import { api } from '../services/api';
import HenryAviso from '../components/henry/HenryAviso';
import Badge from '../components/Badge';

const fecha = (f) => (f ? new Date(f).toLocaleString('es-EC', { dateStyle: 'short', timeStyle: 'short' }) : '-');

const PESTANAS = [
  { id: 'seguridad', label: 'Alertas de seguridad' },
  { id: 'cambios', label: 'Cambios de administración' },
  { id: 'bitacora', label: 'Bitácora completa' },
];

export default function AuditPage() {
  const [pestana, setPestana] = useState('seguridad');

  return (
    <div>
      <div style={{ marginBottom: '20px' }}>
        <h1>Seguridad y auditoría</h1>
        <p style={{ color: 'var(--text-sec)' }}>
          Primero lo que requiere atención: cuentas bloqueadas, intentos de entrar con contraseñas equivocadas,
          accesos desde lugares nuevos y personas que intentan ver datos que no les corresponden.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '20px' }}>
        {PESTANAS.map((p) => (
          <button key={p.id} type="button" className={`btn ${pestana === p.id ? 'btn-primary' : 'btn-outline'}`} onClick={() => setPestana(p.id)}>
            {p.label}
          </button>
        ))}
      </div>

      {pestana === 'seguridad' && <PanelSeguridad />}
      {pestana === 'cambios' && <CambiosAdministracion />}
      {pestana === 'bitacora' && <BitacoraCompleta />}
    </div>
  );
}

function SelectorDias({ dias, setDias, opciones }) {
  return (
    <select className="form-select" style={{ width: 'auto' }} value={dias} onChange={(e) => setDias(Number(e.target.value))}>
      {opciones.map((d) => <option key={d} value={d}>{d === 1 ? 'Último día' : `Últimos ${d} días`}</option>)}
    </select>
  );
}

const INDICADORES = [
  { clave: 'intentos_fallidos', label: 'Intentos fallidos', icono: KeyRound, ayuda: 'Contraseña equivocada, correo que no existe o cuenta desactivada' },
  { clave: 'cuentas_bloqueadas', label: 'Cuentas bloqueadas', icono: Lock, ayuda: '5 intentos fallidos seguidos bloquean la cuenta 15 minutos' },
  { clave: 'accesos_nuevos', label: 'Accesos desde un lugar nuevo', icono: MapPin, ayuda: 'Ciudad, red o navegador que la cuenta no había usado' },
  { clave: 'accesos_denegados', label: 'Accesos denegados', icono: Ban, ayuda: 'Pedidos a datos o acciones que su rol no permite' },
  { clave: 'cambios_sensibles', label: 'Cambios de administración', icono: UserCog, ayuda: 'Usuarios, permisos, contraseñas y parámetros' },
  { clave: 'inicios_sesion', label: 'Inicios de sesión correctos', icono: LogIn, ayuda: 'Como referencia del uso normal' },
];

const TIPOS_EVENTO = [
  { codigo: '', nombre: 'Todos' },
  { codigo: 'LOGIN_FALLIDO', nombre: 'Intentos fallidos' },
  { codigo: 'BLOQUEO_CUENTA', nombre: 'Bloqueos' },
  { codigo: 'ACCESO_NUEVO_LUGAR', nombre: 'Lugar nuevo' },
  { codigo: 'ACCESO_DENEGADO', nombre: 'Accesos denegados' },
  { codigo: 'ATAQUE_POSIBLE', nombre: 'Posibles ataques' },
];

function PanelSeguridad() {
  const [dias, setDias] = useState(7);
  const [datos, setDatos] = useState(null);
  const [tipo, setTipo] = useState('');
  const [cargando, setCargando] = useState(true);
  const [mensaje, setMensaje] = useState(null);

  const cargar = useCallback(async () => {
    setCargando(true);
    try {
      setDatos(await api.getSecurityPanel(dias));
    } catch (err) {
      setMensaje({ type: 'error', text: err.message });
    } finally {
      setCargando(false);
    }
  }, [dias]);

  useEffect(() => { cargar(); }, [cargar]);

  const desbloquear = async (usuarioId) => {
    setMensaje(null);
    try {
      const u = await api.unlockUser(usuarioId);
      setMensaje({ type: 'success', text: `Cuenta de ${u.nombre_completo} desbloqueada.` });
      await cargar();
    } catch (err) {
      setMensaje({ type: 'error', text: err.message });
    }
  };

  const eventos = (datos?.eventos || []).filter((e) => !tipo || e.accion === tipo);

  return (
    <>
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginBottom: '16px', flexWrap: 'wrap' }}>
        <SelectorDias dias={dias} setDias={setDias} opciones={[1, 7, 30, 90]} />
        <button className="btn btn-outline" onClick={cargar} disabled={cargando}>
          <RefreshCw size={16} className={cargando ? 'spin' : ''} />
          <span>Actualizar</span>
        </button>
      </div>

      {mensaje && (
        <div className={mensaje.type === 'error' ? 'notice-danger' : 'notice-success'} style={{ marginBottom: '14px' }}>{mensaje.text}</div>
      )}

      {!datos ? (
        <div className="card" style={{ textAlign: 'center', padding: '40px' }}>{cargando ? 'Cargando...' : 'Sin datos.'}</div>
      ) : (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '12px', marginBottom: '20px' }}>
            {INDICADORES.map(({ clave, label, icono: Icono, ayuda }) => (
              <div className="card" key={clave} style={{ padding: '16px' }} title={ayuda}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-sec)' }}>
                  <Icono size={16} />
                  <small style={{ fontWeight: 600 }}>{label}</small>
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--color-navy)', marginTop: '6px' }}>{datos.resumen[clave]}</div>
                <small style={{ color: 'var(--text-sec)' }}>{ayuda}</small>
              </div>
            ))}
          </div>

          <div className="card" style={{ marginBottom: '20px' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
              <ShieldAlert size={18} color="var(--color-uide)" />
              <span>Requiere atención</span>
            </h3>
            {datos.atencion.length === 0 ? (
              <HenryAviso estado="feliz" compacto titulo="No hay nada que revisar ahora">
                Henry vigila los inicios de sesión; si algo cambia, aparecerá aquí.
              </HenryAviso>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {datos.atencion.map((a, i) => (
                  <div key={i} className={a.nivel === 'ALTO' ? 'notice-danger' : 'notice-warning'}
                    style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
                    <div>
                      <strong>{a.titulo}</strong>
                      <div style={{ fontSize: '0.875rem' }}>{a.detalle}</div>
                    </div>
                    {a.puede_desbloquear && (
                      <button type="button" className="btn btn-outline" onClick={() => desbloquear(a.usuario_id)}>
                        <Unlock size={16} /> <span>Desbloquear</span>
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
              <h3>Eventos de seguridad</h3>
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {TIPOS_EVENTO.map((t) => (
                  <button key={t.codigo} type="button" className={`btn ${tipo === t.codigo ? 'btn-primary' : 'btn-outline'}`}
                    style={{ padding: '6px 12px', fontSize: '0.8rem' }} onClick={() => setTipo(t.codigo)}>
                    {t.nombre}
                  </button>
                ))}
              </div>
            </div>
            {eventos.length === 0 ? (
              <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-sec)' }}>No hay eventos en este periodo.</div>
            ) : (
              <div className="table-responsive" style={{ border: 'none' }}>
                <table className="table">
                  <thead>
                    <tr>
                      <th>Fecha y hora</th>
                      <th>Evento</th>
                      <th>Cuenta</th>
                      <th>Detalle</th>
                      <th>Desde dónde</th>
                    </tr>
                  </thead>
                  <tbody>
                    {eventos.map((e) => (
                      <tr key={e.id}>
                        <td style={{ whiteSpace: 'nowrap' }}>{fecha(e.fecha)}</td>
                        <td>
                          <Badge type={['BLOQUEO_CUENTA', 'ATAQUE_POSIBLE'].includes(e.accion) ? 'ALTO' : 'MEDIO'} text={e.tipo} />
                        </td>
                        <td>
                          <div style={{ fontWeight: 600 }}>{e.usuario || 'Sin cuenta'}</div>
                          {e.correo && <small style={{ color: 'var(--text-sec)' }}>{e.correo}</small>}
                        </td>
                        <td style={{ fontSize: '0.875rem' }}>{e.detalle || '-'}</td>
                        <td style={{ fontSize: '0.8rem', color: 'var(--text-sec)' }}>
                          {[e.ubicacion, e.navegador, e.ip && `IP ${e.ip}`].filter(Boolean).join(' · ') || '-'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}

const NOMBRES_CAMPO = {
  estado: 'Estado', nombre_completo: 'Nombre', telefono: 'Teléfono', especialidad: 'Especialidad', max_postulantes: 'Cupo',
  programas: 'Programas', email: 'Correo', rol: 'Rol', bloqueada_desde: 'Bloqueada desde',
};

function describirCambio(antes, despues) {
  const claves = [...new Set([...Object.keys(antes || {}), ...Object.keys(despues || {})])];
  if (claves.length === 0) return '-';
  const valor = (v) => (v === null || v === undefined || v === '' ? 'vacío' : Array.isArray(v) ? v.join(', ') || 'ninguno' : String(v));
  return claves.map((k) => {
    const nombre = NOMBRES_CAMPO[k] || k.replace(/_/g, ' ');
    if (antes && k in antes) return `${nombre}: ${valor(antes[k])} → ${valor(despues?.[k])}`;
    return `${nombre}: ${valor(despues?.[k])}`;
  }).join(' · ');
}

function CambiosAdministracion() {
  const [dias, setDias] = useState(30);
  const [filas, setFilas] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);

  const cargar = useCallback(async () => {
    setCargando(true);
    try {
      setFilas(await api.getSensitiveChanges(dias));
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }, [dias]);

  useEffect(() => { cargar(); }, [cargar]);

  return (
    <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
      <div style={{ padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
        <div>
          <h3>Cambios de administración</h3>
          <small style={{ color: 'var(--text-sec)' }}>Quién creó o cambió usuarios, permisos, contraseñas y parámetros del sistema.</small>
        </div>
        <SelectorDias dias={dias} setDias={setDias} opciones={[7, 30, 90, 365]} />
      </div>
      {error && <div className="notice-danger" style={{ margin: '0 20px 14px' }}>{error}</div>}
      {cargando ? (
        <div style={{ padding: '30px', textAlign: 'center' }}>Cargando...</div>
      ) : filas.length === 0 ? (
        <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-sec)' }}>No hubo cambios en este periodo.</div>
      ) : (
        <div className="table-responsive" style={{ border: 'none' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Fecha y hora</th>
                <th>Quién</th>
                <th>Qué hizo</th>
                <th>Sobre</th>
                <th>Cambio</th>
              </tr>
            </thead>
            <tbody>
              {filas.map((f) => (
                <tr key={f.id}>
                  <td style={{ whiteSpace: 'nowrap' }}>{fecha(f.fecha)}</td>
                  <td style={{ fontWeight: 600 }}>{f.responsable}</td>
                  <td><Badge type="PENDIENTE" text={f.tipo} /></td>
                  <td>{f.sobre || '-'}</td>
                  <td style={{ fontSize: '0.875rem' }}>{describirCambio(f.antes, f.despues)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const POR_PAGINA = 50;

function BitacoraCompleta() {
  const [filtros, setFiltros] = useState({ accion: '', usuario: '', desde: '', hasta: '' });
  const [pagina, setPagina] = useState(0);
  const [datos, setDatos] = useState({ total: 0, acciones: [], registros: [] });
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);

  const cargar = useCallback(async () => {
    setCargando(true);
    try {
      setDatos(await api.getAuditLogs({ ...filtros, limit: POR_PAGINA, offset: pagina * POR_PAGINA }));
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }, [filtros, pagina]);

  useEffect(() => { cargar(); }, [cargar]);

  const cambiar = (campo) => (e) => {
    setPagina(0);
    setFiltros((prev) => ({ ...prev, [campo]: e.target.value }));
  };
  const paginas = Math.max(1, Math.ceil(datos.total / POR_PAGINA));

  return (
    <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
      <div style={{ padding: '16px 20px' }}>
        <h3>Bitácora completa</h3>
        <small style={{ color: 'var(--text-sec)' }}>
          Todas las acciones registradas (entregas, calificaciones, descargas, reportes...). Sirve como evidencia en auditorías de calidad.
        </small>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '10px', marginTop: '14px' }}>
          <select className="form-select" value={filtros.accion} onChange={cambiar('accion')}>
            <option value="">Todas las acciones</option>
            {datos.acciones.map((a) => <option key={a.codigo} value={a.codigo}>{a.nombre}</option>)}
          </select>
          <input className="form-input" placeholder="Nombre o correo" value={filtros.usuario} onChange={cambiar('usuario')} />
          <input className="form-input" type="date" value={filtros.desde} onChange={cambiar('desde')} title="Desde" />
          <input className="form-input" type="date" value={filtros.hasta} onChange={cambiar('hasta')} title="Hasta" />
        </div>
      </div>
      {error && <div className="notice-danger" style={{ margin: '0 20px 14px' }}>{error}</div>}
      {cargando && datos.registros.length === 0 ? (
        <div style={{ padding: '30px', textAlign: 'center' }}>Cargando...</div>
      ) : datos.registros.length === 0 ? (
        <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-sec)' }}>No hay registros con esos filtros.</div>
      ) : (
        <div className="table-responsive" style={{ border: 'none' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Fecha y hora</th>
                <th>Usuario</th>
                <th>Acción</th>
                <th>Sobre</th>
                <th>IP</th>
              </tr>
            </thead>
            <tbody>
              {datos.registros.map((r) => (
                <tr key={r.id}>
                  <td style={{ whiteSpace: 'nowrap' }}>{fecha(r.fecha_creacion)}</td>
                  <td style={{ fontWeight: 600 }}>{r.usuario_nombre}</td>
                  <td><Badge type="PENDIENTE" text={r.accion_nombre} /></td>
                  <td><small>{r.entidad}{r.entidad_id ? ` #${r.entidad_id}` : ''}</small></td>
                  <td><small style={{ color: 'var(--text-sec)' }}>{r.ip_origen || '-'}</small></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div style={{ padding: '12px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
        <small style={{ color: 'var(--text-sec)' }}>{datos.total} registros · página {pagina + 1} de {paginas}</small>
        <div style={{ display: 'flex', gap: '8px' }}>
          <button type="button" className="btn btn-outline" disabled={pagina === 0} onClick={() => setPagina(pagina - 1)}>
            <ChevronLeft size={16} /> <span>Anterior</span>
          </button>
          <button type="button" className="btn btn-outline" disabled={pagina + 1 >= paginas} onClick={() => setPagina(pagina + 1)}>
            <span>Siguiente</span> <ChevronRight size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
