/**
 * Piezas que comparten todos los tipos de capa. El prefijo «_» evita que el servidor lo liste como una capa.
 *
 * Contrato de un tipo de capa (un archivo por tipo en esta carpeta):
 *   { type, create(layer, ctx) -> { el, update(layer, vars, ctx) } }
 * `vars` son los valores de {user} {amount}... y `ctx.mode` es "overlay" | "admin" | "editor".
 */

/** Posición, tamaño, rotación, opacidad y visibilidad: igual para todas las capas. */
export function applyBox(el, layer) {
  const s = el.style;
  s.left = `${layer.x}px`;
  s.top = `${layer.y}px`;
  s.width = `${layer.width}px`;
  s.height = `${layer.height}px`;
  s.opacity = String(layer.opacity);
  s.transform = layer.rotation ? `rotate(${layer.rotation}deg)` : "";
  s.display = layer.visible ? "" : "none";
}

/** Relleno liso o degradado lineal de dos colores. */
export function fillCss(layer) {
  return layer.gradient ? `linear-gradient(${layer.fill_angle}deg, ${layer.fill}, ${layer.fill_end})` : layer.fill;
}

/** Borde que queda DENTRO de la forma (como en Figma): no cambia el tamaño de la capa. */
export function applyStroke(el, layer) {
  el.style.border = layer.stroke_width > 0 ? `${layer.stroke_width}px solid ${layer.stroke_color}` : "none";
}

/** Sombra que sigue la forma real (también en texto y en imágenes con transparencia). */
export function applyShadow(el, layer) {
  el.style.filter = layer.shadow
    ? `drop-shadow(${layer.shadow_x}px ${layer.shadow_y}px ${layer.shadow_blur}px ${layer.shadow_color})`
    : "";
}

export function newLayerElement(extraClass = "") {
  const el = document.createElement("div");
  el.className = `sk-layer ${extraClass}`.trim();
  return el;
}
