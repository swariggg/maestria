import React from 'react';
import './Henry.css';

/*
 * Henry, la mascota de la UIDE: caballito de arcilla sentado y mirando de frente (acabado suave, con volumen y sin
 * contornos duros), cabeza grande y redonda, hocico crema, copete café en ondas, melena larga con puntas que asoma
 * por los dos lados, cola gruesa con rizo y cascos oscuros. Lleva su buzo azul (las patas delanteras son las mangas)
 * y las gafas de sol oscuras de marco azul. Con gafasPuestas={false} las lleva subidas a la frente y se le ven los
 * ojos grandes.
 *
 * El dibujo está hecho en un sistema de 640 x 640 con el centro del cuerpo en x = 300 y se acomoda al lienzo con la
 * transformación ESCALA. Las partes que van por pares (orejas, melena) se dibujan una vez y se reflejan.
 *
 * estado:
 *   feliz       sonríe y respira (estado de reposo)
 *   animando    levanta las dos patas con pompones de la UIDE, para dar ánimo
 *   preocupado  cejas de preocupación, gota de sudor, boca temblorosa y tiembla
 *   celebrando  salta con las patas arriba y confeti
 *   saludando   levanta una pata para saludar
 * soloCabeza: dibuja solo la cabeza (para esquinas de tarjetas).
 */

const ESCALA = 'translate(-41 -23.35) scale(0.43)';
const ESPEJO = 'translate(600 0) scale(-1 1)';             // refleja respecto de x = 300
const ESPEJO_CORTO = 'translate(300 0) scale(-0.75 1) translate(-300 0)'; // reflejo más angosto (melena del lado izquierdo)

const MELENA_CLARA = '#C27B4B';
const MELENA_OSCURA = '#4F2108';
const BUZO_OSCURO = '#1A50B0';
const BUZO_BORDE = '#0E3B8C';
const MARCO = '#2463D1';
const TINTA = '#2B1A10';
const LINEA = '#7A3E1E';

/* Degradados que dan el aspecto de arcilla; los ids son fijos porque todos los Henry usan los mismos */
function Defs() {
  return (
    <defs>
      <radialGradient id="hn-piel" cx="0.4" cy="0.32" r="0.8">
        <stop offset="0" stopColor="#F3B160" />
        <stop offset="0.55" stopColor="#E99949" />
        <stop offset="1" stopColor="#C97C31" />
      </radialGradient>
      <radialGradient id="hn-hocico" cx="0.4" cy="0.3" r="0.85">
        <stop offset="0" stopColor="#FDE9C2" />
        <stop offset="0.6" stopColor="#FADCA6" />
        <stop offset="1" stopColor="#EDBE82" />
      </radialGradient>
      <linearGradient id="hn-melena" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0" stopColor="#B96F40" />
        <stop offset="0.55" stopColor="#8A4521" />
        <stop offset="1" stopColor="#66300F" />
      </linearGradient>
      <linearGradient id="hn-melena-atras" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#86421C" />
        <stop offset="1" stopColor="#552509" />
      </linearGradient>
      <linearGradient id="hn-cola" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#7A3A18" />
        <stop offset="1" stopColor="#4A1F07" />
      </linearGradient>
      <linearGradient id="hn-buzo" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0" stopColor="#3A7CEB" />
        <stop offset="1" stopColor="#1B52B8" />
      </linearGradient>
      <radialGradient id="hn-casco" cx="0.4" cy="0.3" r="0.9">
        <stop offset="0" stopColor="#9A5528" />
        <stop offset="1" stopColor="#6A3015" />
      </radialGradient>
      <radialGradient id="hn-oreja" cx="0.5" cy="0.3" r="0.8">
        <stop offset="0" stopColor="#A5522A" />
        <stop offset="1" stopColor="#6E2E10" />
      </radialGradient>
      <radialGradient id="hn-ojo" cx="0.45" cy="0.4" r="0.7">
        <stop offset="0" stopColor="#4A4A36" />
        <stop offset="0.55" stopColor="#262618" />
        <stop offset="1" stopColor="#0E0B06" />
      </radialGradient>
    </defs>
  );
}

/* Pata delantera: manga del buzo con puño blanco y casco. Cuelga desde el hombro (0,0); el CSS la mueve según el estado. */
function Brazo({ lado, conPompon }) {
  const ancho = 30;
  const largo = 132;
  const izq = lado === 'izq';
  return (
    <g className={`h-brazo h-brazo-${lado}`}>
      <rect x={-ancho} y="-22" width={ancho * 2} height={largo + 22} rx={ancho * 0.85} fill="url(#hn-buzo)" />
      <rect x={izq ? -ancho : ancho * 0.55} y="-6" width={ancho * 0.45} height={largo - 8} rx="10" fill={BUZO_OSCURO} opacity={izq ? 0.14 : 0.3} />
      <path d={`M${izq ? ancho - 2 : -ancho + 2} 6 C ${izq ? ancho + 1 : -ancho - 1} 40, ${izq ? ancho + 1 : -ancho - 1} 90, ${izq ? ancho - 2 : -ancho + 2} ${largo - 4}`}
        fill="none" stroke={BUZO_BORDE} strokeWidth="3" opacity="0.2" strokeLinecap="round" />
      <rect x={-ancho - 3} y={largo - 6} width={(ancho + 3) * 2} height="22" rx="11" fill="#FFFFFF" />
      <rect x={-ancho - 3} y={largo + 6} width={(ancho + 3) * 2} height="10" rx="5" fill="#D5DCEA" opacity="0.7" />
      <path d={`M${-ancho + 1} ${largo + 8} L${-ancho + 1} ${largo + 36} Q${-ancho + 1} ${largo + 48} ${-ancho + 14} ${largo + 48} L${ancho - 14} ${largo + 48} Q${ancho - 1} ${largo + 48} ${ancho - 1} ${largo + 36} L${ancho - 1} ${largo + 8} Z`}
        fill="url(#hn-casco)" />
      <ellipse cx={-ancho * 0.35} cy={largo + 26} rx={ancho * 0.4} ry="5" fill="#FFFFFF" opacity="0.14" />
      {conPompon && (
        <g className="h-pompon" transform={`translate(0 ${largo + 52}) scale(2.4)`}>
          {Array.from({ length: 16 }, (_, i) => {
            const a = (i / 16) * Math.PI * 2;
            const largoP = i % 2 ? 11 : 15;
            const [fuerte, suave] = izq ? ['#910048', '#C83D82'] : ['#EAAA00', '#F7D163'];
            return (
              <line key={i} x1="0" y1="0" x2={Math.sin(a) * largoP} y2={Math.cos(a) * largoP}
                stroke={i % 2 ? suave : fuerte} strokeWidth="5" strokeLinecap="round" />
            );
          })}
        </g>
      )}
    </g>
  );
}

function Cola() {
  // Cola gruesa y esponjosa que asoma por el lado derecho, sube y se enrolla hacia afuera
  return (
    <g transform="translate(-72 8)">
      <g className="h-cola">
        <path d="M470 468 C 460 412, 498 370, 546 370 C 598 370, 622 420, 606 474 C 598 504, 600 528, 580 546 C 566 536, 548 540, 532 546 C 548 530, 560 512, 560 488 C 560 466, 536 454, 514 468 C 502 476, 490 482, 470 468 Z"
          fill="url(#hn-cola)" />
        <path d="M488 440 C 498 406, 534 386, 566 396 C 596 408, 604 446, 594 476" fill="none" stroke={MELENA_CLARA} strokeWidth="6" strokeLinecap="round" opacity="0.3" />
      </g>
    </g>
  );
}

function MechonesMelena() {
  // Mechones ondulados con punta que caen detrás de la oreja y del cuello (lado derecho; el izquierdo es su reflejo)
  return (
    <>
      <path d="M340 96 L 372 96 C 410 100, 440 138, 436 174 C 424 164, 410 156, 392 154 L 340 160 Z" fill="url(#hn-melena-atras)" />
      <path d="M340 150 L 384 150 C 426 160, 456 200, 447 236 C 430 222, 412 210, 392 208 L 340 214 Z" fill="url(#hn-melena-atras)" />
      <path d="M340 204 L 390 204 C 428 218, 448 256, 430 276 C 416 264, 402 256, 390 258 L 340 264 Z" fill="url(#hn-melena-atras)" />
      <path d="M340 254 L 388 254 C 424 268, 448 292, 440 310 C 428 308, 410 302, 388 306 L 340 312 Z" fill="url(#hn-melena-atras)" />
      <path d="M330 290 L 376 290 C 410 306, 436 330, 420 356 C 404 358, 384 352, 340 346 Z" fill="url(#hn-melena-atras)" />
      <path d="M402 122 C 426 142, 436 160, 432 172 M410 192 C 430 207, 440 220, 440 232 M408 242 C 424 254, 430 266, 426 274" fill="none" stroke={MELENA_CLARA} strokeWidth="4" strokeLinecap="round" opacity="0.32" />
    </>
  );
}

function MelenaAtras() {
  return (
    <g>
      <g transform="translate(22 0)"><g className="h-melena"><MechonesMelena /></g></g>
      <g transform={ESPEJO_CORTO}><g transform="translate(22 0)"><g className="h-melena"><MechonesMelena /></g></g></g>
    </g>
  );
}

function Gafas({ puestas }) {
  // Gafas de sol oscuras: puestas sobre los ojos o subidas a la frente
  return (
    <g className="h-gafas" transform={puestas ? undefined : 'translate(300 112) scale(0.6) translate(-300 -218)'}>
      <path d="M194 208 L 180 202 M406 208 L 420 202" stroke={MARCO} strokeWidth="10" strokeLinecap="round" fill="none" />
      <circle cx="242" cy="218" r="48" fill="#1B2233" stroke={MARCO} strokeWidth="11" />
      <circle cx="358" cy="218" r="48" fill="#1B2233" stroke={MARCO} strokeWidth="11" />
      <path d="M290 208 Q 300 194 310 208" fill="none" stroke={MARCO} strokeWidth="10" strokeLinecap="round" />
      <path d="M210 198 Q 222 178 246 174 M326 198 Q 338 178 362 174" fill="none" stroke="#FFFFFF" strokeWidth="6" strokeLinecap="round" opacity="0.55" />
      <path d="M262 242 Q 268 236 276 234 M378 242 Q 384 236 392 234" fill="none" stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round" opacity="0.18" />
    </g>
  );
}

function Oreja() {
  // Oreja de la derecha: borde claro y el interior café; la izquierda es su reflejo
  return (
    <g transform="rotate(8 370 140)">
      <path d="M336 124 C 330 84, 348 54, 374 54 C 400 56, 410 92, 402 124 C 396 142, 378 150, 360 146 C 346 142, 338 134, 336 124 Z" fill="url(#hn-piel)" />
      <path d="M356 88 C 360 72, 382 72, 386 92 C 388 112, 380 130, 368 136 C 358 130, 352 108, 356 88 Z" fill="url(#hn-oreja)" />
    </g>
  );
}

function Ojos({ alegre, preocupado }) {
  if (alegre) {
    return (
      <g fill="none" stroke={TINTA} strokeWidth="11" strokeLinecap="round">
        <path d="M204 240 Q 240 186 276 240" />
        <path d="M324 240 Q 360 186 396 240" />
      </g>
    );
  }
  return (
    <g>
      {[240, 360].map((cx) => (
        <g key={cx}>
          <ellipse cx={cx} cy="218" rx="38" ry="42" fill="url(#hn-ojo)" />
          <ellipse cx={cx + 1} cy={preocupado ? 224 : 222} rx={preocupado ? 17 : 21} ry={preocupado ? 19 : 23} fill="#050302" />
          <circle cx={cx - 14} cy="205" r="8.5" fill="#FFFFFF" />
          <circle cx={cx + 16} cy="238" r="3.8" fill="#FFFFFF" opacity="0.7" />
        </g>
      ))}
    </g>
  );
}

function Cabeza({ estado, gafasPuestas }) {
  const preocupado = estado === 'preocupado';
  const alegre = estado === 'celebrando';
  const boca = {
    feliz: <path d="M256 316 Q 300 342 344 316" fill="none" stroke={LINEA} strokeWidth="5" strokeLinecap="round" />,
    saludando: <path d="M256 316 Q 300 342 344 316" fill="none" stroke={LINEA} strokeWidth="5" strokeLinecap="round" />,
    animando: (
      <g>
        <path d="M250 308 Q 300 366 350 308 Z" fill="#7A1E2E" stroke={LINEA} strokeWidth="4.5" strokeLinejoin="round" />
        <path d="M274 338 Q 300 352 326 338 Q 300 322 274 338 Z" fill="#E8738A" />
      </g>
    ),
    celebrando: (
      <g>
        <path d="M244 306 Q 300 376 356 306 Z" fill="#7A1E2E" stroke={LINEA} strokeWidth="4.5" strokeLinejoin="round" />
        <path d="M270 340 Q 300 358 330 340 Q 300 322 270 340 Z" fill="#E8738A" />
      </g>
    ),
    preocupado: <path className="h-boca-temblor" d="M258 332 Q 272 316 288 326 Q 306 338 322 324 Q 334 314 344 322" fill="none" stroke={LINEA} strokeWidth="5" strokeLinecap="round" />,
  }[estado] || null;

  return (
    <g className="h-cabeza">
      {/* Orejas: la de la derecha y su reflejo */}
      <Oreja />
      <g transform={ESPEJO}><Oreja /></g>

      {/* Cabeza grande y redonda */}
      <path d="M188 236 C 180 162, 226 106, 300 104 C 374 106, 420 162, 412 236 C 408 296, 366 338, 300 340 C 234 338, 192 296, 188 236 Z" fill="url(#hn-piel)" />
      <ellipse cx="300" cy="150" rx="74" ry="26" fill="#FFFFFF" opacity="0.12" />
      <path d="M406 214 C 414 276, 380 326, 322 338 C 366 322, 398 288, 406 214 Z" fill="#B96F2B" opacity="0.18" />

      {/* Hocico crema, con sus narices y la sonrisa */}
      <path d="M222 290 C 222 254, 258 240, 300 240 C 342 240, 378 254, 378 290 C 378 324, 344 342, 300 342 C 256 342, 222 324, 222 290 Z" fill="url(#hn-hocico)" />
      <ellipse cx="274" cy="262" rx="28" ry="9" fill="#FFFFFF" opacity="0.35" transform="rotate(-8 274 262)" />
      <ellipse cx="274" cy="283" rx="12" ry="8" fill="#8A4A28" transform="rotate(-20 274 283)" />
      <ellipse cx="326" cy="283" rx="12" ry="8" fill="#8A4A28" transform="rotate(20 326 283)" />
      {boca}

      {/* Ojos grandes y brillantes (quedan detrás de las gafas oscuras) */}
      <g className="h-ojos"><Ojos alegre={alegre} preocupado={preocupado} /></g>

      {/* Cejitas: se ven con las gafas arriba; preocupado las arquea hacia arriba */}
      {!preocupado && (
        <path d="M222 168 Q 238 156 256 164 M344 164 Q 362 156 378 168" fill="none" stroke="#6A3015" strokeWidth="8" strokeLinecap="round" />
      )}

      {/* Copete: tres ondas que caen sobre la frente y una punta que sale hacia la izquierda */}
      <g className="h-cresta">
        <path d="M188 140 C 196 108, 238 84, 300 82 C 362 84, 404 108, 412 146 C 414 164, 402 178, 386 178 C 368 178, 360 166, 354 156 C 346 182, 328 196, 306 194 C 284 192, 276 180, 270 170 C 262 188, 244 196, 224 190 C 208 184, 200 168, 198 160 C 194 156, 190 150, 188 140 Z" fill="url(#hn-melena)" />
        <path d="M228 102 C 264 86, 334 86, 378 114 M214 132 C 252 114, 342 114, 394 142" fill="none" stroke={MELENA_CLARA} strokeWidth="6" strokeLinecap="round" opacity="0.45" />
        <path d="M270 170 C 266 150, 272 134, 284 124 M354 156 C 350 140, 356 128, 368 120 M224 190 C 214 172, 214 158, 222 148" fill="none" stroke={MELENA_OSCURA} strokeWidth="5" strokeLinecap="round" opacity="0.2" />
      </g>

      <Gafas puestas={gafasPuestas} />

      {/* Cejas de preocupación: encima de las gafas, sobre el copete */}
      {preocupado && (
        <g fill="none" strokeLinecap="round">
          <path d="M206 152 Q 238 136 274 122 M394 152 Q 362 136 326 122" stroke="#2E1204" strokeWidth="11" />
          <path className="h-sudor" d="M406 150 Q 424 178 406 190 Q 388 178 406 150 Z" fill="#8FD3FF" stroke="#4BA3E3" strokeWidth="4" />
        </g>
      )}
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
        <svg viewBox="18 -8 140 134" width={size} height={size}>
          <Defs />
          <g transform={ESCALA}>
            <MelenaAtras />
            <Cabeza estado={estado} gafasPuestas={gafasPuestas} />
          </g>
        </svg>
      </span>
    );
  }

  return (
    <span className={`henry henry-${estado} ${className}`} role="img" aria-label={etiqueta}
      style={{ width: size, height: size * 1.15 }}>
      <svg viewBox="0 -8 200 238" width={size} height={size * 1.15}>
        <Defs />
        <ellipse className="h-sombra" cx="88" cy="222" rx="62" ry="7" fill="#002D72" opacity="0.14" />
        <g className="h-cuerpo">
          <g transform={ESCALA}>
            <Cola />
            <MelenaAtras />

            {/* Cuerpo sentado: el buzo azul con capucha cubre el torso */}
            <path d="M258 338 C 226 360, 206 420, 196 480 C 190 516, 190 540, 192 548 L 408 548 C 410 540, 410 516, 404 480 C 394 420, 374 360, 342 338 Q 300 366 258 338 Z" fill="url(#hn-buzo)" />
            <path d="M342 342 C 376 362, 396 420, 404 480 C 410 516, 410 540, 408 548 L 386 548 C 392 510, 388 450, 366 392 C 358 372, 350 356, 340 346 Z" fill={BUZO_OSCURO} opacity="0.3" />
            <path d="M192 530 L 408 530 L 410 552 L 190 552 Z" fill={BUZO_OSCURO} />
            <path d="M200 540 L 400 540" stroke="#3A7CEB" strokeWidth="3" opacity="0.5" />
            {/* Capucha arrugada alrededor del cuello y cordones */}
            <path d="M232 340 C 262 384, 338 384, 368 340 C 360 318, 330 316, 300 322 C 270 316, 240 318, 232 340 Z" fill={BUZO_OSCURO} />
            <path d="M291 372 L 289 440 M309 372 L 311 440" stroke="#FFFFFF" strokeWidth="6" strokeLinecap="round" />
            <circle cx="289" cy="445" r="6" fill="#FFFFFF" />
            <circle cx="311" cy="445" r="6" fill="#FFFFFF" />
            {/* Cascos traseros: asoman a los lados, debajo del buzo */}
            <path d="M190 550 C 190 570, 206 580, 236 580 L 236 550 Z" fill="url(#hn-casco)" />
            <path d="M410 550 C 410 570, 394 580, 364 580 L 364 550 Z" fill="url(#hn-casco)" />
            <ellipse cx="214" cy="562" rx="12" ry="4" fill="#FFFFFF" opacity="0.14" />
            <ellipse cx="386" cy="562" rx="12" ry="4" fill="#FFFFFF" opacity="0.14" />

            <g transform="translate(254 394)"><Brazo lado="izq" conPompon={estado === 'animando'} /></g>
            <g transform="translate(346 394)"><Brazo lado="der" conPompon={estado === 'animando'} /></g>

            <Cabeza estado={estado} gafasPuestas={gafasPuestas} />
          </g>
          {estado === 'celebrando' && <Confeti />}
        </g>
      </svg>
    </span>
  );
}
