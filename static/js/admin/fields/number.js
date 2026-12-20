import { h } from "../../core/dom.js";

export default {
  kind: "number",
  render({ spec, value, onChange }) {
    const ranged = Number.isFinite(spec.min) && Number.isFinite(spec.max) && spec.max - spec.min <= 5000;
    const attrs = { min: spec.min ?? undefined, max: spec.max ?? undefined, step: spec.step ?? "any" };
    const input = h("input", { type: "number", ...attrs, value: value ?? 0 });
    const range = ranged ? h("input", { type: "range", ...attrs, value: value ?? 0 }) : null;
    const emit = (source) => {
      const n = parseFloat(source.value);
      if (Number.isNaN(n)) return;
      if (source !== input) input.value = n;
      if (range && source !== range) range.value = n;
      onChange(n);
    };
    input.addEventListener("input", () => emit(input));
    range?.addEventListener("input", () => emit(range));
    return {
      el: h("div", { class: "stack" }, input, range),
      set: (v) => { input.value = v ?? 0; if (range) range.value = v ?? 0; },
    };
  },
};
