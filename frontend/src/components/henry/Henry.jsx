import React from 'react';
import './Henry.css';

/*
 * Henry, la mascota de la UIDE: caballito de peluche con cabeza grande y redonda, su cresta naranja,
 * gafas de sol de marco azul puestas sobre los ojos, buzo azul con puños blancos y el logo de la UIDE
 * en las plantas de las patas. Con gafasPuestas={false} las lleva subidas a la frente y se le ven los ojos.
 *
 * estado:
 *   feliz       sonríe y respira (estado de reposo)
 *   animando    salta con pompones de la UIDE, para dar ánimo
 *   preocupado  cejas de preocupación sobre las gafas, gota de sudor, boca temblorosa y tiembla
 *   celebrando  salta con los brazos arriba y confeti
 *   saludando   mueve la mano
 * soloCabeza: dibuja solo la cabeza (para esquinas de tarjetas).
 */

const PIEL = '#D98A33';
const PIEL_CLARA = '#EBA654';
const BORDE = '#6B3715';          // contorno café oscuro, como en un peluche dibujado
const OREJA = '#F4B9A0';
const CRESTA = '#F28C1F';
const CRESTA_OSCURA = '#C7651A';
const HOCICO = '#FBEBCB';
const BUZO = '#1F5FCC';
const BUZO_OSCURO = '#174BA6';
const BUZO_BORDE = '#0E3B8C';
const MARCO = '#2463D1';
const TINTA = '#2B1A10';
const MEJILLA = '#F58A8A';

function Brazo({ lado, conPompon }) {
  // Dibujado hacia abajo desde el hombro; el CSS lo gira según el estado
  return (
    <g className={`h-brazo h-brazo-${lado}`}>
      <rect x="-12" y="-6" width="24" height="42" rx="12" fill={BUZO} stroke={BUZO_BORDE} strokeWidth="2" />
      <rect x="-12" y="-6" width="8" height="40" rx="4" fill={BUZO_OSCURO} opacity="0.3" />
      <ellipse cx="0" cy="36" rx="13.5" ry="7" fill="#FFFFFF" stroke={BUZO_BORDE} strokeWidth="1.6" />
      <circle cx="0" cy="45" r="11" fill={PIEL} stroke={BORDE} strokeWidth="2" />
      <circle cx="-3" cy="42" r="3.5" fill={PIEL_CLARA} opacity="0.8" />
      {conPompon && (
        <g className="h-pompon">
          {Array.from({ length: 16 }, (_, i) => {
            const a = (i / 16) * Math.PI * 2;
            const largo = i % 2 ? 11 : 15;
            const [fuerte, suave] = lado === 'izq' ? ['#910048', '#C83D82'] : ['#EAAA00', '#F7D163'];
            return (
              <line key={i} x1="0" y1="54" x2={Math.sin(a) * largo} y2={54 + Math.cos(a) * largo}
                stroke={i % 2 ? suave : fuerte} strokeWidth="5" strokeLinecap="round" />
            );
          })}
        </g>
      )}
    </g>
  );
}

function Pata({ x }) {
  // Pata hacia el frente, con el logo de la UIDE en la planta (como el peluche)
  return (
    <g transform={`translate(${x} 204)`}>
      <ellipse cx="0" cy="0" rx="22" ry="18" fill={PIEL} stroke={BORDE} strokeWidth="2.2" />
      <ellipse cx="0" cy="2" rx="15" ry="12" fill="#A25B22" />
      <path d="M-6 -4 v6 a6 6 0 0 0 12 0 v-6" fill="none" stroke="#FFFFFF" strokeWidth="3.2" strokeLinecap="round" />
      <rect x="2.6" y="-4" width="3.4" height="7" rx="1" fill="#EAAA00" />
    </g>
  );
}

function Gafas({ puestas }) {
  // Puestas sobre los ojos o subidas a la frente (así se le ven los ojitos tiernos)
  const lente = (cx) => (
    <g key={cx}>
      <circle cx={cx} cy="73" r="16" fill="#1B2233" stroke={MARCO} strokeWidth="4.4" />
      <path d={`M${cx - 10} 67 Q${cx - 6} 61 ${cx + 1} 61`} fill="none" stroke="#FFFFFF" strokeWidth="3" strokeLinecap="round" opacity="0.55" />
    </g>
  );
  return (
    <g className="h-gafas" transform={puestas ? 'translate(0 14)' : 'translate(100 49) scale(0.64) translate(-100 -73)'}>
      <path d="M64 70 L50 64 M136 70 L150 64" stroke={MARCO} strokeWidth="4" strokeLinecap="round" />
      {lente(80)}
      {lente(120)}
      <path d="M95 70 Q100 65 105 70" fill="none" stroke={MARCO} strokeWidth="4" strokeLinecap="round" />
    </g>
  );
}

function Ojo({ x, ancho = 6.5, alto = 8 }) {
  return (
    <g>
      <ellipse cx={x} cy="88" rx={ancho} ry={alto} fill={TINTA} />
      <circle cx={x - 2} cy={88 - alto * 0.38} r="2.6" fill="#FFFFFF" />
      <circle cx={x + 2.4} cy={88 + alto * 0.35} r="1.2" fill="#FFFFFF" opacity="0.85" />
    </g>
  );
}

function Cabeza({ estado, gafasPuestas }) {
  const preocupado = estado === 'preocupado';
  const alegre = estado === 'celebrando';
  const boca = {
    feliz: <path d="M87 113 Q100 125 113 113" fill="none" stroke={TINTA} strokeWidth="3.2" strokeLinecap="round" />,
    saludando: <path d="M87 113 Q100 125 113 113" fill="none" stroke={TINTA} strokeWidth="3.2" strokeLinecap="round" />,
    animando: (
      <g>
        <path d="M86 111 Q100 131 114 111 Z" fill="#7A1E2E" stroke={TINTA} strokeWidth="2.6" strokeLinejoin="round" />
        <path d="M93 119 Q100 125 107 119 Q100 115 93 119 Z" fill="#E8738A" />
      </g>
    ),
    celebrando: (
      <g>
        <path d="M84 109 Q100 136 116 109 Z" fill="#7A1E2E" stroke={TINTA} strokeWidth="2.6" strokeLinejoin="round" />
        <path d="M91 121 Q100 129 109 121 Q100 116 91 121 Z" fill="#E8738A" />
      </g>
    ),
    preocupado: <path className="h-boca-temblor" d="M88 118 Q94 111 100 116 Q106 121 112 114" fill="none" stroke={TINTA} strokeWidth="3" strokeLinecap="round" />,
  }[estado] || null;

  return (
    <g className="h-cabeza">
      {/* Orejas */}
      <path d="M48 60 Q38 30 47 6 Q72 12 80 42 Z" fill={PIEL} stroke={BORDE} strokeWidth="3" strokeLinejoin="round" />
      <path d="M55 50 Q49 30 54 17 Q66 22 71 40 Z" fill={OREJA} />
      <path d="M152 60 Q162 30 153 6 Q128 12 120 42 Z" fill={PIEL} stroke={BORDE} strokeWidth="3" strokeLinejoin="round" />
      <path d="M145 50 Q151 30 146 17 Q134 22 129 40 Z" fill={OREJA} />

      {/* Cabeza grande y redonda */}
      <ellipse cx="100" cy="78" rx="61" ry="52" fill={PIEL} stroke={BORDE} strokeWidth="3.2" />
      <ellipse cx="80" cy="56" rx="30" ry="17" fill={PIEL_CLARA} opacity="0.5" />

      {/* Cresta naranja */}
      <g className="h-cresta">
        <path d="M76 42 L67 14 L84 28 L87 1 L100 24 L109 0 L114 26 L129 10 L125 42 Z" fill={CRESTA} stroke={CRESTA_OSCURA} strokeWidth="2.4" strokeLinejoin="round" />
        <path d="M88 38 L88 14 L97 30 M108 8 L110 32 M120 20 L116 40" fill="none" stroke={CRESTA_OSCURA} strokeWidth="2" strokeLinecap="round" />
      </g>

      {/* Hocico */}
      <ellipse cx="100" cy="108" rx="31" ry="21" fill={HOCICO} stroke={BORDE} strokeWidth="2.4" />
      <ellipse cx="93" cy="103" rx="2.6" ry="3.4" fill={BORDE} />
      <ellipse cx="107" cy="103" rx="2.6" ry="3.4" fill={BORDE} />
      {boca}

      {/* Mejillas */}
      <ellipse cx="60" cy="104" rx="10" ry="6.5" fill={MEJILLA} opacity={preocupado ? 0.3 : 0.6} />
      <ellipse cx="140" cy="104" rx="10" ry="6.5" fill={MEJILLA} opacity={preocupado ? 0.3 : 0.6} />

      {/* Ojos */}
      {!gafasPuestas && (
        <g className="h-ojos">
          {alegre ? (
            <g fill="none" stroke={TINTA} strokeWidth="4" strokeLinecap="round">
              <path d="M64 92 Q72 80 80 92" />
              <path d="M120 92 Q128 80 136 92" />
            </g>
          ) : preocupado ? (
            <g>
              <ellipse cx="72" cy="87" rx="9" ry="10.5" fill="#FFFFFF" stroke={TINTA} strokeWidth="1.6" />
              <ellipse cx="128" cy="87" rx="9" ry="10.5" fill="#FFFFFF" stroke={TINTA} strokeWidth="1.6" />
              <circle cx="73" cy="90" r="5.4" fill={TINTA} />
              <circle cx="127" cy="90" r="5.4" fill={TINTA} />
              <circle cx="74.8" cy="88" r="1.9" fill="#FFFFFF" />
              <circle cx="128.8" cy="88" r="1.9" fill="#FFFFFF" />
            </g>
          ) : (
            <g>
              <Ojo x={73} />
              <Ojo x={127} />
            </g>
          )}
        </g>
      )}
      {preocupado && (
        <g>
          {/* Con las gafas puestas, las cejas quedan justo encima del marco */}
          <g transform={gafasPuestas ? 'translate(0 -6)' : undefined}>
            <path d="M61 70 Q70 65 82 70" fill="none" stroke={TINTA} strokeWidth="3.4" strokeLinecap="round" transform="rotate(-12 71 69)" />
            <path d="M139 70 Q130 65 118 70" fill="none" stroke={TINTA} strokeWidth="3.4" strokeLinecap="round" transform="rotate(12 129 69)" />
          </g>
          <path className="h-sudor" d="M150 62 Q157 73 150 77 Q143 73 150 62 Z" fill="#8FD3FF" stroke="#4BA3E3" strokeWidth="1.4" />
        </g>
      )}

      <Gafas puestas={gafasPuestas} />
    </g>
  );
}

function Confeti() {
  const piezas = [
    [30, 20, '#910048'], [168, 26, '#EAAA00'], [18, 90, '#002D72'], [182, 96, '#910048'],
    [44, 4, '#EAAA00'], [154, 2, '#002D72'], [8, 50, '#EAAA00'], [192, 60, '#002D72'],
  ];
  return (
    <g className="h-confeti">
      {piezas.map(([x, y, c], i) => (
        <rect key={i} x={x} y={y} width="7" height="11" rx="2" fill={c} style={{ animationDelay: `${(i % 4) * 0.25}s` }}
          transform={`rotate(${i * 37} ${x + 3} ${y + 5})`} />
      ))}
    </g>
  );
}

export default function Henry({ estado = 'feliz', size = 120, soloCabeza = false, className = '', titulo, gafasPuestas = true }) {
  const etiqueta = titulo || {
    feliz: 'Henry, la mascota de la UIDE, sonríe',
    animando: 'Henry, la mascota de la UIDE, te da ánimo',
    preocupado: 'Henry, la mascota de la UIDE, está preocupado',
    celebrando: 'Henry, la mascota de la UIDE, celebra',
    saludando: 'Henry, la mascota de la UIDE, saluda',
  }[estado];

  if (soloCabeza) {
    return (
      <span className={`henry henry-${estado} henry-solo-cabeza ${className}`} role="img" aria-label={etiqueta}
        style={{ width: size, height: size }}>
        <svg viewBox="30 -4 140 138" width={size} height={size}>
          <Cabeza estado={estado} gafasPuestas={gafasPuestas} />
        </svg>
      </span>
    );
  }

  return (
    <span className={`henry henry-${estado} ${className}`} role="img" aria-label={etiqueta}
      style={{ width: size, height: size * 1.15 }}>
      <svg viewBox="0 -8 200 238" width={size} height={size * 1.15}>
        <ellipse className="h-sombra" cx="100" cy="222" rx="54" ry="7" fill="#002D72" opacity="0.14" />
        <g className="h-cuerpo">
          {/* Buzo azul con capucha */}
          <path d="M58 142 Q56 126 74 122 L126 122 Q144 126 142 142 L148 190 Q149 204 134 205 L66 205 Q51 204 52 190 Z" fill={BUZO} stroke={BUZO_BORDE} strokeWidth="2.4" />
          <path d="M66 124 Q100 146 134 124 Q120 118 100 118 Q80 118 66 124 Z" fill={BUZO_OSCURO} />
          <path d="M90 134 L88 156 M110 134 L112 156" stroke="#FFFFFF" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx="88" cy="157" r="2.4" fill="#FFFFFF" />
          <circle cx="112" cy="157" r="2.4" fill="#FFFFFF" />
          <path d="M74 172 Q100 166 126 172 L124 190 Q100 194 76 190 Z" fill={BUZO_OSCURO} opacity="0.45" />

          <Pata x={76} />
          <Pata x={124} />

          <g transform="translate(62 140)"><Brazo lado="izq" conPompon={estado === 'animando'} /></g>
          <g transform="translate(138 140)"><Brazo lado="der" conPompon={estado === 'animando'} /></g>

          <Cabeza estado={estado} gafasPuestas={gafasPuestas} />
          {estado === 'celebrando' && <Confeti />}
        </g>
      </svg>
    </span>
  );
}
