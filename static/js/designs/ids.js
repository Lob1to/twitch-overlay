/** Id corto para capas nuevas (el servidor acepta letras, números, «_» y «-», hasta 24). */
export function newLayerId() {
  return Math.random().toString(36).slice(2, 10);
}
