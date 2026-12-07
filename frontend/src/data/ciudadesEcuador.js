// Ciudades de Ecuador para la lista desplegable del perfil y del registro.
// Están las 24 capitales de provincia y las ciudades más pobladas. Si la persona vive en otra,
// elige "Otra ciudad" y la escribe. Al tener nombres fijos, se puede contar postulantes por ciudad.
export const CIUDADES_ECUADOR = [
  'Ambato', 'Atuntaqui', 'Azogues', 'Babahoyo', 'Bahía de Caráquez', 'Baños de Agua Santa',
  'Catamayo', 'Cayambe', 'Chone', 'Cuenca', 'Daule', 'Durán', 'El Carmen', 'El Empalme',
  'Esmeraldas', 'Francisco de Orellana (El Coca)', 'Gualaceo', 'Guaranda', 'Guayaquil', 'Huaquillas',
  'Ibarra', 'Jipijapa', 'La Libertad', 'La Troncal', 'Latacunga', 'Loja', 'Macas', 'Machachi',
  'Machala', 'Manta', 'Milagro', 'Montecristi', 'Naranjal', 'Nueva Loja', 'Otavalo', 'Pasaje',
  'Pelileo', 'Playas', 'Portoviejo', 'Puerto Ayora', 'Puerto Baquerizo Moreno', 'Puyo', 'Quevedo',
  'Quito', 'Riobamba', 'Salcedo', 'Salinas', 'Samborondón', 'Sangolquí', 'Santa Elena', 'Santa Rosa',
  'Santo Domingo', 'Tena', 'Tulcán', 'Ventanas', 'Vinces', 'Yaguachi', 'Zamora',
];

const normalizar = (t) => (t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').trim().toLowerCase();

/** Devuelve la ciudad de la lista que corresponde al texto (sin importar tildes ni mayúsculas), o null. */
export function ciudadDeLista(texto) {
  const n = normalizar(texto);
  if (!n) return null;
  return CIUDADES_ECUADOR.find((c) => normalizar(c) === n) || null;
}
