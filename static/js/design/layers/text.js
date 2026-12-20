import { applyBox, applyShadow, newLayerElement } from "./_common.js";
import { renderTemplate } from "../../core/template.js";

const FONTS = {
  nunito: "Nunito, 'Segoe UI', system-ui, sans-serif",
  sans: "system-ui, 'Segoe UI', Arial, sans-serif",
  serif: "Georgia, 'Times New Roman', serif",
  mono: "ui-monospace, 'Cascadia Mono', Consolas, monospace",
  display: "Impact, 'Arial Black', 'Segoe UI', sans-serif",
};
const MIN_SIZE = 6;
const ALIGN = { left: "flex-start", center: "center", right: "flex-end" };
const VALIGN = { top: "flex-start", middle: "center", bottom: "flex-end" };

/** Mayor tamaño de letra (hasta `max`) con el que el texto cabe en la caja. Búsqueda binaria: pocas mediciones. */
function largestFit(box, inner, max, fits) {
  let low = MIN_SIZE, high = max;
  inner.style.fontSize = `${high}px`;
  if (fits()) return high;
  while (high - low > 0.5) {
    const mid = (low + high) / 2;
    inner.style.fontSize = `${mid}px`;
    if (fits()) low = mid; else high = mid;
  }
  return low;
}

export default {
  type: "text",
  create() {
    const el = newLayerElement("sk-layer--text");
    const inner = document.createElement("div");
    inner.className = "sk-text";
    el.append(inner);
    let last = null;

    function paint(layer, vars) {
      applyBox(el, layer);
      applyShadow(el, layer);
      el.style.overflow = layer.overflow === "clip" ? "hidden" : "visible";
      el.style.alignItems = VALIGN[layer.valign];
      el.style.justifyContent = ALIGN[layer.align];

      inner.textContent = renderTemplate(layer.text, vars);
      Object.assign(inner.style, {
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
      });
      // Una caja que solo da para una o dos líneas se trata como «una línea»: el nombre se achica en vez de partirse.
      const oneLine = layer.height < layer.font_size * layer.line_height * 1.9;
      inner.style.whiteSpace = oneLine ? "nowrap" : "pre-wrap";
      inner.style.width = oneLine ? "auto" : "100%";
      inner.style.maxWidth = "none";

      if (layer.overflow === "shrink") {
        const fits = () => inner.scrollWidth <= el.clientWidth + 0.5 && inner.offsetHeight <= el.clientHeight + 0.5;
        largestFit(el, inner, layer.font_size, fits);
      } else {
        inner.style.fontSize = `${layer.font_size}px`;
      }
    }

    return {
      el,
      update(layer, vars) {
        last = { layer, vars };
        paint(layer, vars);
      },
      /** Las fuentes terminan de cargar después del primer dibujo: se vuelve a medir. */
      refit() { if (last) paint(last.layer, last.vars); },
    };
  },
};
