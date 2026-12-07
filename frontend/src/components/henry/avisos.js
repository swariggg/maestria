/**
 * Las pantallas le avisan a Henry (el compañero del costado) que pasó algo, por ejemplo una entrega.
 * Devuelve false si Henry no está en pantalla (solo acompaña a los postulantes),
 * para que la pantalla muestre su propio mensaje.
 */
export function avisarHenry({ estado = 'celebrando', texto }) {
  if (typeof window === 'undefined' || !window.__henryCompanero) return false;
  window.dispatchEvent(new CustomEvent('henry-aviso', { detail: { estado, texto } }));
  return true;
}
