import { h } from "../../core/dom.js";

const HEX6 = /^#[0-9a-fA-F]{6}$/;
const VALID = /^(#[0-9a-fA-F]{3,8}|rgba?\([^)]{3,40}\)|transparent)$/;
const hex2 = (n) => Math.round(n).toString(16).padStart(2, "0");

/** Separa un color CSS en { hex: "#rrggbb", alpha: 0..1 }; null si no se entiende. */
function parse(value) {
  const v = String(value ?? "").trim();
  if (v === "transparent") return { hex: "#000000", alpha: 0 };
  if (HEX6.test(v)) return { hex: v.toLowerCase(), alpha: 1 };
  let m = /^#([0-9a-f])([0-9a-f])([0-9a-f])$/i.exec(v);
  if (m) return { hex: `#${m[1]}${m[1]}${m[2]}${m[2]}${m[3]}${m[3]}`.toLowerCase(), alpha: 1 };
  m = /^#([0-9a-f]{6})([0-9a-f]{2})$/i.exec(v);
  if (m) return { hex: `#${m[1]}`.toLowerCase(), alpha: parseInt(m[2], 16) / 255 };
  m = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:[\s,/]+([\d.]+%?))?\s*\)$/i.exec(v);
  if (m) {
    const a = m[4] === undefined ? 1 : m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
    return { hex: `#${hex2(+m[1])}${hex2(+m[2])}${hex2(+m[3])}`, alpha: Math.max(0, Math.min(1, a)) };
  }
  return null;
}

/** Une color y transparencia en el formato más simple: «#rrggbb» si es opaco, «rgba(...)» si no. */
function compose(hex, alpha) {
  if (alpha >= 1) return hex;
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${Math.round(alpha * 100) / 100})`;
}

/** Color: muestra (abre el selector), texto editable y transparencia en %. */
export default {
  kind: "color",
  render({ value, onChange }) {
    let state = parse(value) ?? { hex: "#000000", alpha: 1 };
    const fill = h("i");
    const picker = h("input", { type: "color", class: "swatch__picker", "aria-label": "Elegir color" });
    const swatch = h("span", { class: "swatch", title: "Elegir color" }, fill, picker);
    const text = h("input", { type: "text", placeholder: "#rrggbb o rgba(...)", "aria-label": "Valor del color" });
    const alpha = h("input", { type: "number", min: 0, max: 100, step: 1, "aria-label": "Transparencia (opacidad en %)" });

    const paint = (current) => {
      fill.style.background = current || "transparent";
      const parsed = parse(current);
      if (parsed) { state = parsed; picker.value = parsed.hex; if (document.activeElement !== alpha) alpha.value = Math.round(parsed.alpha * 100); }
    };
    const set = (v) => { if (document.activeElement !== text) text.value = v ?? ""; text.style.borderColor = ""; paint(v); };
    set(value);
    const commit = (color) => { text.value = color; paint(color); onChange(color); };

    picker.addEventListener("input", () => commit(compose(picker.value, state.alpha)));
    alpha.addEventListener("input", () => {
      const n = parseFloat(alpha.value);
      if (!Number.isNaN(n)) commit(compose(state.hex, Math.max(0, Math.min(100, n)) / 100));
    });
    // el texto solo se aplica cuando es un color válido (así no se envían valores a medias mientras se escribe)
    text.addEventListener("input", () => {
      const v = text.value.trim();
      text.style.borderColor = VALID.test(v) ? "" : "var(--bad)";
      if (VALID.test(v)) { paint(v); onChange(v); }
    });
    return {
      el: h("div", { class: "colorfield" }, swatch, text, h("label", { class: "numfield__box colorfield__alpha", title: "Opacidad" }, alpha, h("span", {}, "%"))),
      set,
    };
  },
};
