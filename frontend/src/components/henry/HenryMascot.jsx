import React, { useId } from 'react';
import './HenryMascot.css';

/*
 * Henry, la mascota de la UIDE, en estilo vectorial plano (diseño aprobado el 20-dic-2026).
 *
 * Un solo dibujo con ocho expresiones. Solo cambian la cara, la pose de las patas delanteras y los accesorios;
 * la cabeza, los ojos, el hocico, la crin, el cuerpo y el buzo son siempre los mismos.
 *
 *   <HenryMascot expression="happy" size={120} />
 *
 * expression: happy | worried | thinking | confused | studying | celebrating | greeting | graduated
 * size:       ancho en píxeles (el alto es size * 1.1)
 * animated:   false lo deja quieto (además respeta prefers-reduced-motion)
 * glasses:    true le pone los lentes oscuros (studying los lleva siempre)
 * headOnly:   true dibuja solo la cabeza (esquinas de tarjetas, botones pequeños)
 * title:      texto para lectores de pantalla
 *
 * El dibujo usa un sistema de 620 x 670 (x de 20 a 640, y de 20 a 690). Cada parte que se anima es un grupo con
 * su propio punto de giro, definido en HenryMascot.css.
 */

export const EXPRESIONES = ['happy', 'worried', 'thinking', 'confused', 'studying', 'celebrating', 'greeting', 'graduated'];

const T = '#482712';          // contorno
const PIEL = '#D88535';
const CRIN = '#754423';
const HOCICO = '#FDDBA2';
const CLARO = '#FBDCA2';      // interior de orejas y lucero
const MEJILLA = '#FAA269';
const CASCO = '#5D290D';
const BUZO = '#2458B3';
const BUZO_OSCURO = '#1B4593';
const TOGA = '#1D2A4D';
const TOGA_OSCURA = '#141D38';
const DORADO = '#EAAA00';
const GUINDA = '#910048';

const ETIQUETAS = {
  happy: 'Henry, la mascota de la UIDE, está feliz',
  worried: 'Henry, la mascota de la UIDE, está preocupado',
  thinking: 'Henry, la mascota de la UIDE, está pensando',
  confused: 'Henry, la mascota de la UIDE, está confundido',
  studying: 'Henry, la mascota de la UIDE, está estudiando',
  celebrating: 'Henry, la mascota de la UIDE, celebra',
  greeting: 'Henry, la mascota de la UIDE, te saluda',
  graduated: 'Henry, la mascota de la UIDE, se graduó',
};

/* Isotipo oficial de la U (trazos copiados sin cambios de public/uide-isotipo.svg) sobre un parche blanco */
function Distintivo() {
  return (
    <g transform="translate(276 410)">
      <rect x="0" y="0" width="46" height="52" rx="12" fill="#FFFFFF" strokeWidth="4" />
      <g transform="translate(9.5 6) scale(0.212)">
        <g transform="translate(-399.3 -315.9)" stroke="none">
          <path fill="#960048" d="M 522.988281 440.640625 C 522.730469 440.640625 522.511719 440.824219 522.460938 441.066406 C 517.957031 455.078125 504.800781 465.335938 489.40625 465.40625 C 470.226562 465.488281 454.644531 449.90625 454.558594 430.570312 L 454.5625 338.101562 L 399.339844 315.886719 L 399.386719 434.269531 C 399.488281 457.753906 412.382812 478.183594 431.375 488.878906 L 431.375 488.886719 L 432.582031 489.574219 C 450.703125 499.894531 472.9375 499.835938 491.007812 489.417969 L 491.003906 489.414062 C 508.621094 479.902344 521.144531 462.09375 523.519531 441.207031 C 523.519531 441.191406 523.519531 441.175781 523.523438 441.160156 C 523.511719 440.875 523.28125 440.640625 522.988281 440.640625 " />
          <path fill="#EBA900" d="M 468.742188 343.804688 L 468.742188 426.113281 C 468.808594 441.4375 481.183594 453.890625 496.460938 453.824219 C 511.664062 453.757812 524 441.199219 523.933594 425.875 L 523.933594 366.007812 Z M 468.742188 343.804688 " />
        </g>
      </g>
    </g>
  );
}

function Cola() {
  return (
    <g className="hm-cola">
      <path d="M440 487 C478 450 540 438 576 473 C606 503 612 561 592 596 C576 626 540 638 512 626 C538 607 554 580 548 549 C540 519 516 508 492 519 C474 526 458 522 440 510 Z" fill={CRIN} />
      <path d="M522 484 C560 498 580 542 570 584" fill="none" strokeWidth="4" />
    </g>
  );
}

function Cuerpo() {
  return (
    <g>
      <path d="M150 360 C110 426 90 519 85 589 C83 624 100 642 130 642 L420 642 C455 642 472 612 467 566 C462 496 430 426 380 370 Z" fill={PIEL} />
      <path d="M258 640 C258 584 300 542 356 545" fill="none" strokeWidth="4" />
      <path d="M236 640 C234 607 258 589 288 593 C312 598 324 619 322 642 Z" fill={CASCO} stroke="none" />
    </g>
  );
}

function Ropa({ toga }) {
  const color = toga ? TOGA : BUZO;
  const oscuro = toga ? TOGA_OSCURA : BUZO_OSCURO;
  return (
    <g>
      <path d="M146 364 C116 408 98 457 92 505 C150 533 230 538 300 526 C380 517 432 505 458 491 C450 438 424 399 384 366 Z" fill={color} />
      <path d="M95 486 C150 513 230 518 300 506 C380 497 432 486 455 472 L458 491 C432 505 380 517 300 526 C230 538 150 533 92 505 Z" fill={oscuro} />
      {toga ? (
        <g fill={DORADO} strokeWidth="4">
          <path d="M184 384 L174 522 L202 524 L214 386 Z" />
          <path d="M236 384 L252 518 L280 512 L262 382 Z" />
        </g>
      ) : (
        <g>
          <path d="M196 386 C198 404 197 420 194 434 M226 384 C228 402 229 416 232 430" fill="none" stroke="#F4F1EA" strokeWidth="6" />
          <circle cx="194" cy="438" r="6" fill="#F4F1EA" strokeWidth="3" />
          <circle cx="232" cy="434" r="6" fill="#F4F1EA" strokeWidth="3" />
        </g>
      )}
      <Distintivo />
    </g>
  );
}

/* Pata delantera dentro de su manga. lejana: la de atrás (detrás de la cabeza); cercana: la de adelante. */
function Brazo({ lado, toga, uid, children }) {
  const color = toga ? TOGA : BUZO;
  const oscuro = toga ? TOGA_OSCURA : BUZO_OSCURO;
  const lejana = lado === 'l';
  const pata = lejana
    ? 'M168 484 C166 542 164 589 166 624 C167 640 178 649 196 649 L224 649 C240 649 246 635 242 619 C238 584 236 542 236 494 Z'
    : 'M98 484 C86 542 72 589 68 621 C66 638 78 648 100 648 L132 648 C148 648 154 635 152 619 C152 584 158 542 164 494 Z';
  const clip = `hm-clip-${lado}-${uid}`;
  return (
    <g className={`hm-brazo hm-brazo-${lado}`}>
      <clipPath id={clip}><path d={pata} /></clipPath>
      <path d={pata} fill={PIEL} />
      <g clipPath={`url(#${clip})`}><rect x="50" y={lejana ? 607 : 605} width="210" height="60" fill={CASCO} stroke="none" /></g>
      <path d={pata} fill="none" />
      {lejana ? (
        <g>
          <path d="M160 436 C176 426 226 430 240 448 C241 500 241 548 245 598 L162 598 C160 548 160 494 160 436 Z" fill={color} stroke="none" />
          <path d="M161 470 C160 520 160 560 162 598 L245 598 C241 560 240 520 241 476" fill="none" />
          <path d="M162 578 L244 578 L245 600 L162 600 Z" fill={oscuro} />
        </g>
      ) : (
        <g>
          <path d="M112 430 C126 420 164 428 172 446 C166 500 158 548 157 598 L64 598 C72 548 92 488 112 430 Z" fill={color} stroke="none" />
          <path d="M112 430 C92 488 72 548 64 598 L157 598 C158 560 163 516 170 476" fill="none" />
          <path d="M67 578 L157 578 L157 600 L64 600 Z" fill={oscuro} />
        </g>
      )}
      {children}
    </g>
  );
}

function Crin() {
  return (
    <g className="hm-crin">
      <path d="M326 126 C396 134 448 196 462 258 C472 296 500 318 514 330 C478 338 456 328 444 318 C454 348 474 370 488 380 C450 386 414 372 398 356 C392 376 380 390 362 398 L296 380 Z" fill={CRIN} />
      <path d="M400 200 C424 242 434 282 450 314 M368 262 C386 300 400 332 412 354" fill="none" strokeWidth="4" />
    </g>
  );
}

const OJOS = {
  // [x, y] de cada ojo
  normal: [[112, 246], [292, 262]],
  arriba: [[118, 236], [298, 252]],
  abajo: [[110, 254], [290, 270]],
};

function Ojos({ forma }) {
  if (forma === 'felices') {
    return (
      <g className="hm-ojos" fill="none" strokeWidth="7">
        <path d="M96 252 Q112 230 128 252" />
        <path d="M276 268 Q292 246 308 268" />
      </g>
    );
  }
  const pos = OJOS[forma] || OJOS.normal;
  return (
    <g className="hm-ojos" fill={T} stroke="none">
      {pos.map(([cx, cy]) => (
        <g key={cx} className="hm-ojo">
          <ellipse cx={cx} cy={cy} rx="15" ry="20" />
        </g>
      ))}
    </g>
  );
}

const BOCAS = {
  sonrisa: <path d="M164 336 Q186 356 210 338" fill="none" strokeWidth="6" />,
  abierta: (
    <g>
      <path d="M160 332 Q187 378 216 332 Z" fill="#8A2F1E" strokeWidth="5" />
      <path d="M172 352 Q188 368 204 352 Q188 344 172 352 Z" fill="#F07C6C" stroke="none" />
    </g>
  ),
  grande: (
    <g>
      <path d="M152 328 Q188 392 224 328 Z" fill="#8A2F1E" strokeWidth="5" />
      <path d="M168 356 Q188 378 208 356 Q188 346 168 356 Z" fill="#F07C6C" stroke="none" />
    </g>
  ),
  ondulada: <path className="hm-boca-tiembla" d="M166 346 Q174 336 182 344 Q190 352 198 344 Q206 336 212 344" fill="none" strokeWidth="5" />,
  pensando: <path d="M176 344 Q192 338 208 346" fill="none" strokeWidth="5" />,
  torcida: <path d="M168 348 Q186 344 208 336" fill="none" strokeWidth="5" />,
  neutra: <path d="M174 342 Q188 350 202 342" fill="none" strokeWidth="5" />,
};

const CEJAS = {
  preocupadas: <g fill="none" strokeWidth="6"><path d="M90 214 Q110 208 130 198" /><path d="M272 214 Q292 220 312 230" /></g>,
  alzadas: <g fill="none" strokeWidth="6"><path d="M94 204 Q112 192 132 200" /><path d="M274 220 Q294 210 314 220" /></g>,
  una: <g fill="none" strokeWidth="6"><path d="M92 202 Q112 184 134 196" /><path d="M274 234 L312 236" /></g>,
  concentradas: <g fill="none" strokeWidth="6"><path d="M92 208 Q112 214 132 214" /><path d="M272 230 Q292 230 312 224" /></g>,
};

function Lentes() {
  return (
    <g className="hm-lentes">
      <path d="M154 250 L254 258 M334 262 L372 246" fill="none" stroke="#1C1B22" strokeWidth="9" />
      <circle cx="112" cy="248" r="44" fill="#1C1B22" stroke="#1C1B22" strokeWidth="7" />
      <circle cx="292" cy="262" r="44" fill="#1C1B22" stroke="#1C1B22" strokeWidth="7" />
      <path className="hm-brillo-lente" d="M86 228 Q98 214 116 212 M266 242 Q278 228 296 226" fill="none" stroke="#FFFFFF" strokeWidth="7" opacity=".5" />
    </g>
  );
}

function Birrete() {
  return (
    <g className="hm-birrete">
      <path d="M150 104 C190 80 290 80 330 104 L324 140 C282 124 200 124 156 140 Z" fill={TOGA} />
      <path d="M100 86 L240 40 L380 86 L240 132 Z" fill={TOGA} />
      <path d="M100 86 L240 40 L380 86" fill="none" stroke="#3A4A7A" strokeWidth="3" />
      <g className="hm-borla">
        <path d="M240 86 C290 90 340 92 368 96 L370 150" fill="none" stroke={DORADO} strokeWidth="6" />
        <path d="M358 148 L382 148 L388 186 L352 186 Z" fill={DORADO} strokeWidth="4" />
      </g>
      <circle cx="240" cy="86" r="9" fill={DORADO} strokeWidth="4" />
    </g>
  );
}

function Diploma() {
  // Va en la punta de la pata cercana y gira con ella
  return (
    <g className="hm-diploma">
      <rect x="40" y="604" width="140" height="38" rx="19" fill="#FFFDF6" strokeWidth="5" />
      <ellipse cx="172" cy="623" rx="9" ry="17" fill="#EFE6CF" strokeWidth="4" />
      <rect x="98" y="602" width="18" height="42" fill={GUINDA} strokeWidth="4" />
    </g>
  );
}

function Libro() {
  return (
    <g className="hm-libro">
      <path d="M58 532 Q126 506 182 530 Q238 506 306 532 L306 610 Q238 588 182 612 Q126 588 58 610 Z" fill={GUINDA} />
      <path d="M68 530 Q128 510 182 534 L182 600 Q128 580 68 598 Z" fill="#FFFDF6" strokeWidth="4" />
      <path d="M182 534 Q236 510 296 530 L296 598 Q236 580 182 600 Z" fill="#FFFDF6" strokeWidth="4" />
      <path d="M88 550 Q124 538 162 552 M88 568 Q124 556 162 570 M202 552 Q240 538 276 550 M202 570 Q240 556 276 568" fill="none" stroke="#C9BBA0" strokeWidth="4" />
      <path className="hm-hoja" d="M182 534 Q232 514 286 532 L286 596 Q232 580 182 600 Z" fill="#FFF8E6" strokeWidth="4" />
    </g>
  );
}

function Estrella({ x, y, r, color, className }) {
  const puntos = Array.from({ length: 10 }, (_, i) => {
    const a = (Math.PI / 5) * i - Math.PI / 2;
    const radio = i % 2 ? r * 0.45 : r;
    return `${(x + Math.cos(a) * radio).toFixed(1)},${(y + Math.sin(a) * radio).toFixed(1)}`;
  }).join(' ');
  return <polygon className={className} points={puntos} fill={color} strokeWidth="4" />;
}

function Confeti() {
  const piezas = [
    [40, 70, GUINDA], [520, 120, DORADO], [90, -10, '#2458B3'], [460, 10, GUINDA],
    [590, 200, '#2458B3'], [-10, 170, DORADO], [300, -30, DORADO], [600, 60, GUINDA],
  ];
  return (
    <g className="hm-confeti" stroke="none">
      {piezas.map(([x, y, c], i) => (
        <rect key={i} x={x} y={y} width="16" height="26" rx="4" fill={c}
          style={{ animationDelay: `${(i % 4) * 0.3}s` }} transform={`rotate(${i * 41} ${x + 8} ${y + 13})`} />
      ))}
      <Estrella x={500} y={250} r={22} color={DORADO} className="hm-destello" />
      <Estrella x={0} y={330} r={18} color={DORADO} className="hm-destello hm-destello-2" />
    </g>
  );
}

function Brillos() {
  return (
    <g>
      <Estrella x={470} y={60} r={20} color={DORADO} className="hm-destello" />
      <Estrella x={540} y={150} r={13} color={DORADO} className="hm-destello hm-destello-2" />
      <Estrella x={-20} y={420} r={15} color={DORADO} className="hm-destello hm-destello-3" />
    </g>
  );
}

function Nube() {
  return (
    <g className="hm-nube">
      <circle cx="372" cy="128" r="10" fill="#FFFFFF" strokeWidth="4" />
      <circle cx="404" cy="88" r="16" fill="#FFFFFF" strokeWidth="4" />
      <path d="M430 40 C420 6 456 -16 484 -4 C500 -30 548 -26 556 4 C590 4 600 44 576 60 C588 86 552 104 530 92 C514 114 470 112 460 92 C432 98 414 66 430 40 Z" fill="#FFFFFF" strokeWidth="5" />
      <g fill={T} stroke="none">
        <circle className="hm-punto" cx="474" cy="44" r="8" />
        <circle className="hm-punto hm-punto-2" cx="504" cy="44" r="8" />
        <circle className="hm-punto hm-punto-3" cx="534" cy="44" r="8" />
      </g>
    </g>
  );
}

function Pregunta() {
  return (
    <g className="hm-pregunta">
      <path d="M452 90 C452 40 540 34 544 84 C546 114 512 122 504 140 L502 158" fill="none" stroke={T} strokeWidth="30" strokeLinecap="round" />
      <path d="M452 90 C452 40 540 34 544 84 C546 114 512 122 504 140 L502 158" fill="none" stroke={GUINDA} strokeWidth="19" strokeLinecap="round" />
      <circle cx="502" cy="198" r="16" fill={GUINDA} strokeWidth="5" />
    </g>
  );
}

function Gota() {
  return <path className="hm-gota" d="M30 170 Q48 204 30 216 Q12 204 30 170 Z" fill="#8FD3FF" stroke="#3A8FD0" strokeWidth="4" />;
}

const CARA = {
  happy: { ojos: 'normal', boca: 'abierta' },
  worried: { ojos: 'abajo', boca: 'ondulada', cejas: 'preocupadas' },
  thinking: { ojos: 'arriba', boca: 'pensando', cejas: 'alzadas' },
  confused: { ojos: 'normal', boca: 'torcida', cejas: 'una' },
  studying: { ojos: 'abajo', boca: 'neutra', cejas: 'concentradas' },
  celebrating: { ojos: 'felices', boca: 'grande' },
  greeting: { ojos: 'normal', boca: 'abierta' },
  graduated: { ojos: 'felices', boca: 'abierta' },
};

function Cabeza({ expresion, lentes }) {
  const cara = CARA[expresion] || CARA.happy;
  return (
    <g className="hm-cabeza">
      <g className="hm-oreja hm-oreja-i">
        <path d="M96 178 C80 122 85 76 100 50 C132 60 162 86 178 118 Z" fill={PIEL} />
        <path d="M110 150 C104 116 106 92 113 76 C130 90 145 106 151 124 Z" fill={CLARO} stroke="none" />
      </g>
      <g className="hm-oreja hm-oreja-d">
        <path d="M298 104 C320 78 360 54 396 50 C406 90 396 136 376 168 Z" fill={PIEL} />
        <path d="M320 108 C340 92 362 80 382 74 C387 100 382 124 372 144 Z" fill={CLARO} stroke="none" />
      </g>
      <path d="M58 300 C30 230 62 140 160 106 C222 86 300 90 350 120 C412 156 426 232 406 292 C390 340 350 372 290 382 L170 386 C110 382 74 346 58 300 Z" fill={PIEL} stroke="none" />
      <ellipse cx="74" cy="282" rx="24" ry="22" fill={MEJILLA} stroke="none" />
      <ellipse cx="332" cy="304" rx="24" ry="22" fill={MEJILLA} stroke="none" />
      <path d="M174 172 C196 186 210 198 216 204 C226 194 246 180 260 174 C256 206 240 234 216 246 C196 232 180 206 174 172 Z" fill={CLARO} stroke="none" />
      <path d="M190 262 C250 262 276 286 276 322 C276 362 240 388 190 388 C140 388 104 362 104 322 C104 286 130 262 190 262 Z" fill={HOCICO} stroke="none" />
      <ellipse cx="152" cy="306" rx="5.5" ry="7" fill={T} stroke="none" />
      <ellipse cx="224" cy="308" rx="5.5" ry="7" fill={T} stroke="none" />
      <g className="hm-boca">{BOCAS[cara.boca]}</g>
      <path d="M58 300 C30 230 62 140 160 106 C222 86 300 90 350 120 C412 156 426 232 406 292 C390 340 350 372 290 382 L170 386 C110 382 74 346 58 300 Z" fill="none" />
      <Ojos forma={cara.ojos} />
      <g className="hm-copete">
        <path d="M134 136 C140 84 190 50 250 50 C306 50 346 80 352 130 C352 150 348 164 342 174 C330 160 316 152 300 152 C298 166 290 176 280 182 C270 166 256 158 240 156 C238 176 228 192 214 200 C204 182 190 170 174 166 C172 176 166 184 156 188 C144 176 134 160 134 136 Z" fill={CRIN} />
        <path d="M226 84 C236 104 240 128 238 150 M290 84 C302 102 306 126 300 148" fill="none" strokeWidth="4" />
      </g>
      {cara.cejas && CEJAS[cara.cejas]}
      {lentes && <Lentes />}
      {expresion === 'graduated' && <Birrete />}
      {expresion === 'worried' && <Gota />}
    </g>
  );
}

export default function HenryMascot({
  expression = 'happy', size = 120, animated = true, glasses = false, headOnly = false, title, className = '',
}) {
  const expresion = EXPRESIONES.includes(expression) ? expression : 'happy';
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '');
  const lentes = glasses || expresion === 'studying';
  const toga = expresion === 'graduated';
  const etiqueta = title || ETIQUETAS[expresion];
  const clases = `hm hm-${expresion} ${animated ? '' : 'hm-quieto'} ${headOnly ? 'hm-solo-cabeza' : ''} ${className}`.trim();

  if (headOnly) {
    return (
      <span className={clases} role="img" aria-label={etiqueta} style={{ width: size, height: size }}>
        <svg viewBox="30 20 500 420" width={size} height={size} aria-hidden="true">
          <g stroke={T} strokeWidth="5.5" strokeLinejoin="round" strokeLinecap="round">
            <Crin />
            <Cabeza expresion={expresion} lentes={lentes} />
          </g>
        </svg>
      </span>
    );
  }

  return (
    <span className={clases} role="img" aria-label={etiqueta} style={{ width: size, height: size * 1.1 }}>
      <svg viewBox="-60 -60 740 770" width={size} height={size * 1.1} aria-hidden="true">
        <ellipse className="hm-sombra" cx="280" cy="664" rx="210" ry="18" fill="#2A1A10" opacity="0.1" />
        <g className="hm-todo" stroke={T} strokeWidth="5.5" strokeLinejoin="round" strokeLinecap="round">
          <Cola />
          <Cuerpo />
          <Ropa toga={toga} />
          <Brazo lado="l" toga={toga} uid={uid} />
          <Crin />
          <Cabeza expresion={expresion} lentes={lentes} />
          <Brazo lado="c" toga={toga} uid={uid}>
            {expresion === 'graduated' && <Diploma />}
          </Brazo>
          {expresion === 'studying' && <Libro />}
          {expresion === 'thinking' && <Nube />}
          {expresion === 'confused' && <Pregunta />}
          {expresion === 'celebrating' && <Confeti />}
          {expresion === 'graduated' && <Brillos />}
        </g>
      </svg>
    </span>
  );
}
