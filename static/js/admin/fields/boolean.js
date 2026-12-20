import { h } from "../../core/dom.js";

export default {
  kind: "boolean",
  inline: true,    // el inspector lo muestra en la misma fila que la etiqueta
  render({ value, onChange }) {
    const box = h("input", { type: "checkbox", checked: !!value, onchange: () => onChange(box.checked) });
    return { el: box, set: (v) => { box.checked = !!v; } };
  },
};
