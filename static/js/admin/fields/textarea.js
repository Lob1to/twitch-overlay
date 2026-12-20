import { h } from "../../core/dom.js";

export default {
  kind: "textarea",
  render({ value, onChange }) {
    const area = h("textarea", { rows: 3, value: value ?? "", oninput: () => onChange(area.value) });
    return { el: area, set: (v) => { area.value = v ?? ""; } };
  },
};
