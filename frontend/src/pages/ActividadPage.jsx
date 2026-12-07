import React, { useState, useEffect } from 'react';
import { ArrowLeft } from 'lucide-react';
import { api } from '../services/api';
import ActividadPanel from '../components/ActividadPanel';
import { ActividadSkeleton } from '../components/Skeleton';
import '../components/ActividadPanel.css';

/**
 * Página de una actividad: su descripción, fechas, intentos y el lugar para subir el archivo.
 * Se llega desde el dashboard (pendientes y calendario); "Volver" regresa a la pantalla de origen.
 * `destino` = { cursoId, actividadId, inscripcionId, curso }.
 */
export default function ActividadPage({ destino, volverA = 'al Dashboard', onVolver, onIrACurso }) {
  const [actividad, setActividad] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setActividad(null); setError(null);
    if (!destino) return;
    api.getActivities(destino.cursoId)
      .then((lista) => {
        const a = lista.find((x) => x.id === destino.actividadId);
        if (a) setActividad(a); else setError('No se encontró la actividad. Puede que ya no esté disponible.');
      })
      .catch((e) => setError(e.message));
  }, [destino]);

  return (
    <div>
      <button type="button" className="btn btn-outline ap-volver" onClick={onVolver}>
        <ArrowLeft size={16} /> <span>Volver {volverA}</span>
      </button>

      {destino?.curso && <div className="ap-curso">{destino.curso}</div>}

      {error && <div className="notice-danger">{error}</div>}
      {!actividad && !error && <div className="card ap-pagina"><ActividadSkeleton /></div>}

      {actividad && (
        <div className="card ap-pagina">
          <ActividadPanel actividad={actividad} inscripcionId={destino.inscripcionId} onIrACurso={onIrACurso} />
        </div>
      )}
    </div>
  );
}
