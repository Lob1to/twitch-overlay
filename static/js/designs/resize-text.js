/**
 * Reglas para redimensionar texto desde el lienzo (como Figma):
 *  - las ESQUINAS escalan el texto completo: caja y letra crecen juntas, y se ve el cambio;
 *  - los LADOS solo cambian la caja (el texto se reacomoda dentro).
 */
const FONT_MIN = 6, FONT_MAX = 400;
const clamp = (n, min, max) => Math.min(max, Math.max(min, n));

/** ¿Este manejador escala la tipografía de la capa? (esquina de un texto) */
export const scalesTypography = (layer, handle) => layer.type === "text" && handle.sx !== 0 && handle.sy !== 0;

/** Valores de tipografía de `layer` multiplicados por `k`. */
export function scaledTypography(layer, k) {
  const patch = { font_size: clamp(Math.round(layer.font_size * k * 10) / 10, FONT_MIN, FONT_MAX) };
  if (layer.letter_spacing) patch.letter_spacing = Math.round(layer.letter_spacing * k * 10) / 10;
  if (layer.outline_width) patch.outline_width = Math.round(layer.outline_width * k * 10) / 10;
  return patch;
}
