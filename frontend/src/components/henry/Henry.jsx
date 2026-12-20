import React from 'react';
import HenryMascot from './HenryMascot';
import './Henry.css';

/*
 * Henry, la mascota de la UIDE. Desde el 20-dic-2026 se dibuja con HenryMascot (estilo vectorial plano).
 * Este componente se queda para que las pantallas sigan usando sus nombres en español:
 *
 *   feliz -> happy        preocupado -> worried     pensando -> thinking    confundido -> confused
 *   estudiando -> studying celebrando -> celebrating saludando -> greeting   graduado -> graduated
 *   animando -> happy (dar ánimo)
 *
 * También acepta directamente los nombres en inglés. soloCabeza dibuja solo la cabeza.
 * gafasPuestas le pone los lentes oscuros (son opcionales; al estudiar los lleva siempre).
 */
const EXPRESION = {
  feliz: 'happy',
  animando: 'happy',
  preocupado: 'worried',
  pensando: 'thinking',
  confundido: 'confused',
  estudiando: 'studying',
  celebrando: 'celebrating',
  saludando: 'greeting',
  graduado: 'graduated',
};

export default function Henry({ estado = 'feliz', size = 120, soloCabeza = false, className = '', titulo, gafasPuestas = false, animado = true }) {
  const expression = EXPRESION[estado] || estado;
  return (
    <HenryMascot
      expression={expression}
      size={size}
      headOnly={soloCabeza}
      glasses={gafasPuestas}
      animated={animado}
      title={titulo}
      className={`henry henry-${estado} ${className}`.trim()}
    />
  );
}
