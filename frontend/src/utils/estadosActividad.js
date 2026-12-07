import { CheckCircle2, Clock, RotateCcw, XCircle, Lock, Circle, AlertTriangle } from 'lucide-react';

// Cómo se muestra cada estado de una actividad del postulante (tablero, agenda y entregas)
export const ESTADOS = {
  PENDIENTE: { label: 'Por entregar', icon: Circle, color: 'var(--color-navy)' },
  POR_CORREGIR: { label: 'Por corregir', icon: RotateCcw, color: 'var(--status-warning-text)' },
  EN_REVISION: { label: 'Entregada, en revisión', icon: Clock, color: 'var(--text-sec)' },
  APROBADA: { label: 'Aprobada', icon: CheckCircle2, color: 'var(--status-success-text)' },
  RECHAZADA: { label: 'Rechazada', icon: XCircle, color: 'var(--status-danger-text)' },
  VENCIDA: { label: 'Vencida sin entregar', icon: AlertTriangle, color: 'var(--status-danger-text)' },
  PROXIMA: { label: 'Aún no abre', icon: Lock, color: 'var(--text-sec)' },
};

// Colores de la marca UIDE para distinguir cada curso
export const COLORES = [
  { color: '#910048', tinte: '#F7E6EE' },
  { color: '#002D72', tinte: '#E6ECF5' },
  { color: '#B07F00', tinte: '#FDF5DC' },
  { color: '#5B2C6F', tinte: '#F1E9F5' },
  { color: '#00737A', tinte: '#E3F3F4' },
];

export const TIPOS = { ASIGNACION: 'Asignación', PRUEBA: 'Prueba', PROYECTO: 'Proyecto', INDIVIDUAL: 'Asignación' };

/** La siguiente actividad que el postulante puede entregar (la que vence primero). */
export function siguienteParaEntregar(actividades) {
  return [...actividades]
    .filter((a) => ['PENDIENTE', 'POR_CORREGIR'].includes(a.estado) && a.dias_restantes >= 0)
    .sort((x, y) => new Date(x.fecha_limite) - new Date(y.fecha_limite))[0] || null;
}
