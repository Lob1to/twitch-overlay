import { applyBox, applyShadow, newLayerElement } from "./_common.js";
import { renderTemplate } from "../../core/template.js";
import { ALIGN, VALIGN, isSingleLine, typographyStyle } from "./_text-style.js";

const MIN_SIZE = 6;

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
    let waiting = 0;

    /** Si todavía no está en la página (miniaturas, overlay que se monta después), mide en cuanto aparezca. */
    function refitWhenAttached(tries = 60) {
      if (waiting || !last) return;
      const tick = () => {
        waiting = 0;
        if (el.isConnected) return paint(last.layer, last.vars);
        if (--tries > 0) waiting = requestAnimationFrame(tick);
      };
      waiting = requestAnimationFrame(tick);
    }

    function paint(layer, vars) {
      applyBox(el, layer);
      applyShadow(el, layer);
      el.style.overflow = layer.overflow === "clip" ? "hidden" : "visible";
      el.style.alignItems = VALIGN[layer.valign];
      el.style.justifyContent = ALIGN[layer.align];

      inner.textContent = renderTemplate(layer.text, vars);
      Object.assign(inner.style, typographyStyle(layer));
      const oneLine = isSingleLine(layer);
      inner.style.whiteSpace = oneLine ? "nowrap" : "pre-wrap";
      inner.style.width = oneLine ? "auto" : "100%";
      inner.style.maxWidth = "none";

      if (layer.overflow === "shrink") {
        const fits = () => inner.scrollWidth <= el.clientWidth + 0.5 && inner.offsetHeight <= el.clientHeight + 0.5;
        largestFit(el, inner, layer.font_size, fits);
      } else {
        inner.style.fontSize = `${layer.font_size}px`;
      }
      if (!el.isConnected && layer.overflow === "shrink") refitWhenAttached();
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
