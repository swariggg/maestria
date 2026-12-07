import React, { useEffect, useMemo, useRef, useState } from 'react';
import { X, ChevronRight } from 'lucide-react';
import Henry from './Henry';
import { api } from '../../services/api';

/*
 * Henry acompaña desde el costado de la ventana.
 * Al postulante: salta para darle ánimo, se preocupa cuando una actividad está por vencer o venció,
 * y celebra cuando aprueba todo.
 * A tutores y coordinadores: se preocupa cuando hay postulantes en riesgo alto y los anima a contactarlos.
 * Se puede esconder; queda asomado en el borde.
 */

const FRASES = [
  '¡Vamos, tú puedes con esto!',
  'Un paso a la vez: revisa tu agenda de la semana.',
  'Cada entrega cuenta. ¡Sigue así!',
  '¡Reinventemos el futuro!',
  'Si algo no te queda claro, escríbele a tu tutor.',
];

const leer = (clave) => { try { return localStorage.getItem(clave); } catch { return null; } };
const guardar = (clave, valor) => { try { localStorage.setItem(clave, valor); } catch { /* sin almacenamiento */ } };
const leerSesion = (clave) => { try { return sessionStorage.getItem(clave); } catch { return null; } };
const guardarSesion = (clave, valor) => { try { sessionStorage.setItem(clave, valor); } catch { /* sin almacenamiento */ } };

function cuando(a) {
  if (a.dias_restantes < 1) return 'vence hoy';
  if (a.dias_restantes < 2) return 'vence mañana';
  return `vence en ${Math.floor(a.dias_restantes)} días`;
}

/** Qué siente Henry según las actividades del postulante. */
export function situacionDeHenry(tablero) {
  const actividades = tablero?.actividades || [];
  if (actividades.length === 0) {
    return { clave: 'sin-cursos', estado: 'saludando', textos: ['¡Hola! Soy Henry. Cuando te inscribas en tu maestría, te acompaño en cada curso.'], accion: null };
  }
  const vencidas = actividades.filter((a) => a.estado === 'VENCIDA');
  if (vencidas.length) {
    return {
      clave: `vencida-${vencidas.map((a) => a.id).join('-')}`, estado: 'preocupado', accion: { texto: 'Ver mis actividades', destino: 'board' },
      textos: [vencidas.length === 1
        ? `Me preocupa «${vencidas[0].titulo}»: venció sin entrega. Escríbele a tu tutor para ver cómo seguir.`
        : `Me preocupan ${vencidas.length} actividades que vencieron sin entrega. Escríbele a tu tutor.`],
    };
  }
  const pronto = actividades.filter((a) => a.vence_pronto).sort((x, y) => x.dias_restantes - y.dias_restantes);
  if (pronto.length) {
    const a = pronto[0];
    return {
      clave: `pronto-${pronto.map((x) => x.id).join('-')}`, estado: 'preocupado', accion: { texto: 'Entregar ahora', destino: 'board' },
      textos: [pronto.length === 1
        ? `¡Ojo! «${a.titulo}» ${cuando(a)}. ¡Tú puedes!`
        : `¡Ojo! Tienes ${pronto.length} actividades por vencer. La primera, «${a.titulo}», ${cuando(a)}.`],
    };
  }
  const corregir = actividades.filter((a) => a.estado === 'POR_CORREGIR');
  if (corregir.length) {
    return {
      clave: `corregir-${corregir.map((a) => a.id).join('-')}`, estado: 'animando', accion: { texto: 'Ver la corrección', destino: 'board' },
      textos: [`Tu tutor te pidió corregir «${corregir[0].titulo}». ¡Ya casi lo tienes!`, ...FRASES],
    };
  }
  const { total, aprobadas } = tablero.resumen || {};
  if (total > 0 && aprobadas === total) {
    return { clave: 'todo-aprobado', estado: 'celebrando', textos: ['¡Aprobaste todas tus actividades! Estoy muy orgulloso de ti.'], accion: { texto: 'Ver mis certificados', destino: 'certificates' } };
  }
  return { clave: 'al-dia', estado: 'animando', textos: FRASES, accion: null };
}

const FRASES_EQUIPO = [
  'Un mensaje a tiempo puede cambiar el rumbo de un postulante.',
  'Gracias por acompañar a tus postulantes. ¡Vas muy bien!',
  'Si alguien no responde, prueba con otro medio de contacto.',
  '¡Reinventemos el futuro!',
];

/** Qué siente Henry según las alertas de riesgo que ve el tutor o coordinador. */
export function situacionDeHenryEquipo(alertas) {
  if (!alertas) return { clave: 'cargando', estado: 'feliz', textos: FRASES_EQUIPO, accion: null };
  const abiertas = alertas.filter((a) => !a.resuelta);
  const altas = abiertas.filter((a) => a.nivel_riesgo === 'ALTO');
  if (altas.length) {
    const nombres = [...new Set(altas.map((a) => a.postulante_nombre))];
    return {
      clave: `equipo-alto-${altas.map((a) => a.id).join('-')}`, estado: 'preocupado',
      accion: { texto: 'Ver alertas', destino: 'alerts' },
      textos: [nombres.length === 1
        ? `Me preocupa ${nombres[0]}: está en riesgo alto. ¿Le escribimos hoy?`
        : `Me preocupan ${nombres.length} postulantes en riesgo alto, como ${nombres[0]}. ¿Les escribimos hoy?`],
    };
  }
  if (abiertas.length) {
    return {
      clave: `equipo-abiertas-${abiertas.map((a) => a.id).join('-')}`, estado: 'animando',
      accion: { texto: 'Ver alertas', destino: 'alerts' },
      textos: [`Tienes ${abiertas.length} alerta${abiertas.length === 1 ? '' : 's'} por revisar. ¡Un contacto a tiempo ayuda mucho!`, ...FRASES_EQUIPO],
    };
  }
  return { clave: 'equipo-en-orden', estado: 'feliz', accion: null, textos: ['¡Todo en orden! Ningún postulante necesita atención urgente.', ...FRASES_EQUIPO] };
}

export default function HenryCompanero({ activeTab, onNavigate, rol = 'POSTULANTE' }) {
  const esEquipo = rol !== 'POSTULANTE';
  const pantallaPropia = esEquipo ? 'alerts' : 'board';   // allí el aviso ya está en la página
  const [tablero, setTablero] = useState(null);
  const [escondido, setEscondido] = useState(() => leer('henry_escondido') === '1');
  const [globo, setGlobo] = useState(false);
  const [indice, setIndice] = useState(0);
  const [aviso, setAviso] = useState(null);         // reacción a algo que acaba de pasar
  const [enMovimiento, setEnMovimiento] = useState(true);
  const temporizador = useRef(null);

  // Carga las actividades al entrar y al cambiar de sección (para reaccionar a una entrega)
  useEffect(() => {
    let vivo = true;
    const cargar = esEquipo ? api.getRiskAlerts() : api.getBoard();
    cargar.then((t) => vivo && setTablero(t)).catch(() => {});
    return () => { vivo = false; };
  }, [activeTab, esEquipo]);

  const situacion = useMemo(
    () => (esEquipo ? situacionDeHenryEquipo(tablero) : situacionDeHenry(tablero)),
    [tablero, esEquipo],
  );

  const mostrarGlobo = (segundos = 9) => {
    setGlobo(true);
    clearTimeout(temporizador.current);
    temporizador.current = setTimeout(() => setGlobo(false), segundos * 1000);
  };

  // La primera vez que aparece cada situación, Henry la cuenta solo
  useEffect(() => {
    if (!tablero || escondido) return;
    if (leerSesion('henry_visto') === situacion.clave || activeTab === pantallaPropia || activeTab === 'actividad') return;
    guardarSesion('henry_visto', situacion.clave);
    const t = setTimeout(() => mostrarGlobo(situacion.estado === 'preocupado' ? 12 : 8), 1200);
    return () => clearTimeout(t);
  }, [situacion.clave, tablero, escondido, activeTab]); // eslint-disable-line react-hooks/exhaustive-deps

  // Las pantallas le avisan cuando pasa algo (por ejemplo, una entrega)
  useEffect(() => {
    window.__henryCompanero = true;
    const escuchar = (e) => {
      setAviso(e.detail);
      setEscondido(false);
      mostrarGlobo(7);
      setTimeout(() => setAviso(null), 7000);
      (esEquipo ? api.getRiskAlerts() : api.getBoard()).then(setTablero).catch(() => {});
    };
    window.addEventListener('henry-aviso', escuchar);
    return () => {
      window.__henryCompanero = false;
      window.removeEventListener('henry-aviso', escuchar);
      clearTimeout(temporizador.current);
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // En "Mis actividades" (o en "Alertas", para el equipo) el aviso ya está en la página; y en la página de
  // una actividad no se atraviesa el globo sobre el botón de entregar (solo reacciona cuando se entrega)
  useEffect(() => { if (activeTab === pantallaPropia || activeTab === 'actividad') setGlobo(false); }, [activeTab, pantallaPropia]);

  // Se mueve a ratos (no todo el tiempo, para no distraer)
  useEffect(() => {
    const ciclo = setInterval(() => setEnMovimiento((m) => !m), 5000);
    return () => clearInterval(ciclo);
  }, []);

  if (escondido) {
    return (
      <button type="button" className="henry-asomado" onClick={() => { setEscondido(false); guardar('henry_escondido', '0'); mostrarGlobo(); }}
        aria-label="Mostrar a Henry" title="Mostrar a Henry">
        <Henry estado={situacion.estado === 'preocupado' ? 'preocupado' : 'feliz'} soloCabeza size={54} />
      </button>
    );
  }

  const estado = aviso?.estado || (enMovimiento || globo ? situacion.estado
    : situacion.estado === 'animando' || situacion.estado === 'celebrando' ? 'feliz' : situacion.estado);
  const texto = aviso?.texto || situacion.textos[indice % situacion.textos.length];

  const tocar = () => {
    if (globo) setIndice((i) => i + 1);
    mostrarGlobo();
  };

  return (
    <div className={`henry-companero ${enMovimiento ? '' : 'en-pausa'}`}>
      {globo && (
        <div className={`henry-globo ${estado === 'preocupado' ? 'es-preocupado' : ''}`} role="status">
          <button type="button" className="henry-globo-cerrar" onClick={() => setGlobo(false)} aria-label="Cerrar mensaje"><X size={14} /></button>
          <p>{texto}</p>
          <div className="henry-globo-acciones">
            {!aviso && situacion.accion && onNavigate && situacion.accion.destino !== activeTab && (
              <button type="button" className="henry-globo-ir" onClick={() => { onNavigate(situacion.accion.destino); setGlobo(false); }}>
                {situacion.accion.texto} <ChevronRight size={14} />
              </button>
            )}
            <button type="button" className="henry-globo-esconder" onClick={() => { setEscondido(true); setGlobo(false); guardar('henry_escondido', '1'); }}>
              Esconder a Henry
            </button>
          </div>
        </div>
      )}
      <button type="button" className="henry-boton" onClick={tocar} aria-label="Henry, la mascota de la UIDE. Toca para ver su mensaje">
        <Henry estado={estado} size={92} />
      </button>
    </div>
  );
}
