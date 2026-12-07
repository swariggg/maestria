import React, { useState } from 'react';
import { CIUDADES_ECUADOR, ciudadDeLista } from '../data/ciudadesEcuador';

const OTRA = '__OTRA__';

/**
 * Lista desplegable de ciudades de Ecuador con la opción "Otra ciudad".
 * Si elige "Otra ciudad", aparece un campo para escribirla.
 * onChange recibe el texto final de la ciudad (o '' si aún no hay).
 */
export default function CitySelect({ value, onChange, required = false, id }) {
  const enLista = ciudadDeLista(value);
  const [escribiendo, setEscribiendo] = useState(Boolean(value) && !enLista);

  const seleccion = escribiendo ? OTRA : (enLista || '');

  const elegir = (e) => {
    const v = e.target.value;
    if (v === OTRA) {
      setEscribiendo(true);
      onChange('');
    } else {
      setEscribiendo(false);
      onChange(v);
    }
  };

  return (
    <>
      <select id={id} className="form-select" value={seleccion} onChange={elegir} required={required}>
        <option value="">Seleccione su ciudad</option>
        {CIUDADES_ECUADOR.map((c) => <option key={c} value={c}>{c}</option>)}
        <option value={OTRA}>Otra ciudad (escribirla)</option>
      </select>
      {escribiendo && (
        <input
          className="form-input"
          style={{ marginTop: '8px' }}
          value={value || ''}
          placeholder="Escriba su ciudad"
          maxLength={100}
          required={required}
          autoFocus
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </>
  );
}
