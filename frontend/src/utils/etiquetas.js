/*
 * Accesibilidad de formularios: une cada <label> con su campo y da nombre a los campos que no tienen uno,
 * para que los lectores de pantalla anuncien "Correo", "Ciudad", etc. y al tocar la etiqueta se enfoque el campo.
 * Las pantallas ponen la etiqueta justo antes del campo; aquí se enlazan sin tener que numerar cada uno a mano.
 */
let contador = 0;
const CAMPOS = 'input:not([type=hidden]),select,textarea';

function enlazarEtiquetas(raiz) {
  raiz.querySelectorAll('label:not([for])').forEach((etiqueta) => {
    if (etiqueta.querySelector(CAMPOS)) return; // ya envuelve su campo
    let campo = null;
    let hermano = etiqueta.nextElementSibling;
    while (hermano && !campo) {
      if (hermano.tagName === 'LABEL') break;
      campo = hermano.matches(CAMPOS) ? hermano : hermano.querySelector(CAMPOS);
      hermano = hermano.nextElementSibling;
    }
    if (!campo || campo.labels?.length) return;
    if (!campo.id) campo.id = `campo-${++contador}`;
    etiqueta.htmlFor = campo.id;
  });
}

function nombrarCamposSinEtiqueta(raiz) {
  raiz.querySelectorAll(CAMPOS).forEach((campo) => {
    if (campo.labels?.length || campo.getAttribute('aria-label') || campo.getAttribute('aria-labelledby')) return;
    // Un filtro sin etiqueta se anuncia con su primera opción ("Todos los roles", "Todos los programas"...)
    const nombre = campo.getAttribute('title') || campo.getAttribute('placeholder')
      || (campo.tagName === 'SELECT' ? campo.options[0]?.text : '');
    if (nombre) campo.setAttribute('aria-label', nombre);
  });
}

export function activarEtiquetasAccesibles() {
  let pendiente = false;
  const pasar = () => { pendiente = false; enlazarEtiquetas(document.body); nombrarCamposSinEtiqueta(document.body); };
  const observador = new MutationObserver(() => {
    if (pendiente) return;
    pendiente = true;
    requestAnimationFrame(pasar);
  });
  observador.observe(document.body, { childList: true, subtree: true });
  pasar();
  return () => observador.disconnect();
}
