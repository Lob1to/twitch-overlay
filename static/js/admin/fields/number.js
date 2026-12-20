import { h } from "../../core/dom.js";

/** Número: control deslizante (si el rango es razonable) y una caja con la unidad («px», «ms»...) en una sola fila. */
export default {
  kind: "number",
  render({ spec, value, onChange }) {
    const ranged = Number.isFinite(spec.min) && Number.isFinite(spec.max) && spec.max - spec.min <= 5000;
    const attrs = { min: spec.min ?? undefined, max: spec.max ?? undefined, step: spec.step ?? "any" };
    const input = h("input", { type: "number", ...attrs, value: value ?? 0, "aria-label": spec.label });
    const range = ranged ? h("input", { type: "range", ...attrs, value: value ?? 0, "aria-label": spec.label }) : null;
    const clamp = (n) => Math.min(spec.max ?? Infinity, Math.max(spec.min ?? -Infinity, n));
    const emit = (source) => {
      const n = parseFloat(source.value);
      if (Number.isNaN(n)) return;
      if (source !== input) input.value = n;
      if (range && source !== range) range.value = n;
      markActive(n);
      onChange(clamp(n));
    };
    input.addEventListener("input", () => emit(input));
    input.addEventListener("change", () => { const n = parseFloat(input.value); if (!Number.isNaN(n)) input.value = clamp(n); });
    range?.addEventListener("input", () => emit(range));
    const box = h("label", { class: "numfield__box" }, input, spec.unit && h("span", {}, spec.unit));

    // Atajos de tamaño (S / M / L...) que declara el backend en `spec.presets`; el activo se resalta.
    const chips = (spec.presets || []).map(({ value: preset, label }) =>
      h("button", { class: "chip-btn", type: "button", title: `${label} · ${preset}${spec.unit || ""}`,
        onclick: () => { input.value = preset; if (range) range.value = preset; onChange(clamp(preset)); markActive(preset); } }, label));
    const markActive = (v) => (spec.presets || []).forEach((p, i) => chips[i].classList.toggle("is-on", Number(v) === p.value));
    markActive(value);

    return {
      el: h("div", { class: "numfield-wrap" },
        chips.length > 0 && h("div", { class: "chip-row" }, chips),
        h("div", { class: `numfield${ranged ? "" : " numfield--solo"}` }, range, box)),
      set: (v) => { input.value = v ?? 0; if (range) range.value = v ?? 0; markActive(v); },
    };
  },
};
