import { h } from "../../core/dom.js";

/** Contrato de un editor de campo: { kind, render({spec, value, onChange, ctx}) -> { el, set(value) } } */
export default {
  kind: "text",
  render({ value, onChange }) {
    const input = h("input", { type: "text", value: value ?? "", oninput: () => onChange(input.value) });
    return { el: input, set: (v) => { input.value = v ?? ""; } };
  },
};
