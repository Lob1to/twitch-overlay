import { h } from "../../core/dom.js";

export default {
  kind: "multiselect",
  render({ spec, value, onChange }) {
    const boxes = spec.options.map((o) => {
      const box = h("input", { type: "checkbox", value: o.value, checked: (value || []).includes(o.value) });
      return { box, row: h("label", {}, box, o.label) };
    });
    const emit = () => onChange(boxes.filter((b) => b.box.checked).map((b) => b.box.value));
    boxes.forEach((b) => b.box.addEventListener("change", emit));
    return {
      el: h("div", { class: "checks" }, boxes.map((b) => b.row)),
      set: (v) => boxes.forEach((b) => { b.box.checked = (v || []).includes(b.box.value); }),
    };
  },
};
