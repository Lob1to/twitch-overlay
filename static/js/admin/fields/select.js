import { h } from "../../core/dom.js";

export default {
  kind: "select",
  render({ spec, value, onChange }) {
    const select = h("select", { onchange: () => onChange(select.value) },
      spec.options.map((o) => h("option", { value: o.value, selected: o.value === value }, o.label)));
    return { el: select, set: (v) => { select.value = v; } };
  },
};
