import React from 'react';
import Henry from './Henry';

/** Henry dentro de una pantalla: un aviso con su cara y un texto (o un estado vacío si es compacto). */
export default function HenryAviso({ estado = 'feliz', titulo, children, accion, compacto = false, size }) {
  return (
    <div className={`henry-aviso tono-${estado} ${compacto ? 'compacto' : ''}`}>
      <Henry estado={estado} size={size || (compacto ? 70 : 78)} />
      <div className="henry-aviso-texto">
        {titulo && <strong>{titulo}</strong>}
        {children && <span>{children}</span>}
      </div>
      {accion}
    </div>
  );
}
