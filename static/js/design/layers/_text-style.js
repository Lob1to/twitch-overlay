/**
 * Tipografía de una capa de texto. La usan el renderer (`text.js`) y el editor en línea del lienzo
 * (`designs/text-editing.js`), así lo que escribes se ve con la misma letra que tendrá en el overlay.
 */
export const FONTS = {
  nunito: "Nunito, 'Segoe UI', system-ui, sans-serif",
  sans: "system-ui, 'Segoe UI', Arial, sans-serif",
  serif: "Georgia, 'Times New Roman', serif",
  mono: "ui-monospace, 'Cascadia Mono', Consolas, monospace",
  display: "Impact, 'Arial Black', 'Segoe UI', sans-serif",
};
export const ALIGN = { left: "flex-start", center: "center", right: "flex-end" };
export const VALIGN = { top: "flex-start", middle: "center", bottom: "flex-end" };

/** Estilo del texto sin el tamaño de letra (ese depende de si «reducir» lo achicó para que quepa). */
export function typographyStyle(layer) {
  return {
    textAlign: layer.align,
    fontFamily: FONTS[layer.font] || FONTS.nunito,
    fontWeight: layer.font_weight,
    fontStyle: layer.italic ? "italic" : "normal",
    color: layer.color,
    lineHeight: String(layer.line_height),
    letterSpacing: `${layer.letter_spacing}px`,
    textTransform: layer.uppercase ? "uppercase" : "none",
    webkitTextStroke: layer.outline_width > 0 ? `${layer.outline_width}px ${layer.outline_color}` : "0",
    paintOrder: "stroke fill",
  };
}

/** Una caja que solo da para una o dos líneas se trata como «una línea»: el nombre se achica en vez de partirse. */
export function isSingleLine(layer) {
  return layer.height < layer.font_size * layer.line_height * 1.9;
}
