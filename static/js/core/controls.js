import { h } from "./dom.js";

/** Botón de icono con ayuda (tooltip). */
export function iconButton(glyph, title, onclick, extraClass = "") {
  return h("button", { class: `ed-icon-btn ${extraClass}`.trim(), type: "button", title, "aria-label": title, onclick }, glyph);
}

/** Sección plegable del inspector. */
export function section(title, children, { open = true } = {}) {
  return h("details", { class: "ed-section", open }, h("summary", {}, title), h("div", { class: "ed-section__body" }, children));
}

/**
 * Número compacto con la etiqueta «arrastrable»: arrastra la letra a izquierda/derecha para
 * subir o bajar el valor (como en Figma), o escribe. Shift = pasos de 10.
 *   const box = numberBox({ label: "X", value: 10, min, max, step, onChange })  → { el, input, set(v) }
 */
export function numberBox({ label, value, min = null, max = null, step = 1, suffix = "", onChange }) {
  const input = h("input", { type: "number", value: value ?? 0, step: step ?? "any", min: min ?? undefined, max: max ?? undefined });
  const clamp = (n) => Math.min(max ?? Infinity, Math.max(min ?? -Infinity, n));
  const decimals = String(step).includes(".") ? String(step).split(".")[1].length : 0;
  const emit = (n) => { const v = clamp(Number(n.toFixed(decimals))); input.value = v; onChange(v); };

  input.addEventListener("input", () => { const n = parseFloat(input.value); if (!Number.isNaN(n)) onChange(clamp(n)); });
  input.addEventListener("change", () => { const n = parseFloat(input.value); input.value = Number.isNaN(n) ? (value ?? 0) : clamp(n); });

  const grip = h("span", { class: "numbox__label", title: "Arrastra para cambiar el valor" }, label);
  grip.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    grip.setPointerCapture(e.pointerId);
    const startX = e.clientX, startValue = parseFloat(input.value) || 0;
    const move = (ev) => emit(startValue + Math.round((ev.clientX - startX) / 2) * (ev.shiftKey ? step * 10 : step));
    const up = () => { grip.removeEventListener("pointermove", move); grip.removeEventListener("pointerup", up); };
    grip.addEventListener("pointermove", move);
    grip.addEventListener("pointerup", up);
  });
  return {
    el: h("label", { class: "numbox" }, grip, input, suffix && h("span", { class: "numbox__suffix" }, suffix)),
    input,
    set: (v) => { if (document.activeElement !== input) input.value = v ?? 0; },
  };
}
