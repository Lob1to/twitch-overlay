import { h } from "../core/dom.js";

/** Tarjeta base (título + píldora + icono) que comparten la meta y la alerta. */
export function buildCard() {
  const label = h("div", { class: "sk-label" });
  const fill = h("div", { class: "sk-pill__fill" });
  const text = h("span", { class: "sk-pill__text" });
  const pill = h("div", { class: "sk-pill" }, fill, text);
  const img = h("img", { alt: "", draggable: false });
  const icon = h("div", { class: "sk-icon" }, img);
  const el = h("div", { class: "sk-card" }, h("div", { class: "sk-body" }, label, pill), icon);
  return { el, label, pill, fill, text, icon, img };
}

/** Aplica la configuración visual común (colores, tamaños, alineación). */
export function applyCardStyle(card, cfg) {
  const s = card.el.style;
  s.setProperty("--label-bg", cfg.label_bg);
  s.setProperty("--label-text", cfg.label_text);
  s.setProperty("--panel-bg", cfg.panel_bg);
  s.setProperty("--panel-text", cfg.panel_text);
  s.setProperty("--icon-bg", cfg.icon_bg);
  if (cfg.progress_color) s.setProperty("--progress", cfg.progress_color);
  s.setProperty("--icon", `${cfg.icon_size}px`);
  s.fontSize = `${cfg.font_size}px`;
  card.el.classList.toggle("is-left", cfg.align === "left");
  if (card.img.getAttribute("src") !== cfg.icon) card.img.setAttribute("src", cfg.icon || "");
  card.icon.style.display = cfg.icon ? "" : "none";
}
