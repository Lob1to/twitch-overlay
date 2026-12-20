import { h } from "../../core/dom.js";

const HEX6 = /^#[0-9a-fA-F]{6}$/;
const VALID = /^(#[0-9a-fA-F]{3,8}|rgba?\([^)]{3,40}\)|transparent)$/;

export default {
  kind: "color",
  render({ value, onChange }) {
    const fill = h("i");
    const swatch = h("span", { class: "swatch" }, fill);
    const picker = h("input", { type: "color", value: HEX6.test(value) ? value : "#000000" });
    const text = h("input", { type: "text", value: value ?? "", placeholder: "#rrggbb o rgba(...)" });
    const paint = (v) => { fill.style.background = v || "transparent"; };
    paint(value);

    picker.addEventListener("input", () => { text.value = picker.value; paint(picker.value); onChange(picker.value); });
    // el texto solo se aplica cuando es un color válido (así no se envían valores a medias mientras se escribe)
    text.addEventListener("input", () => {
      const v = text.value.trim();
      text.style.borderColor = VALID.test(v) ? "" : "var(--bad)";
      if (!VALID.test(v)) return;
      paint(v);
      if (HEX6.test(v)) picker.value = v;
      onChange(v);
    });
    return {
      el: h("div", { class: "row" }, swatch, h("div", { class: "grow" }, text), picker),
      set: (v) => { text.value = v ?? ""; text.style.borderColor = ""; paint(v); if (HEX6.test(v)) picker.value = v; },
    };
  },
};
