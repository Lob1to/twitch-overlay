import { h } from "../../core/dom.js";
import { openGallery } from "../gallery.js";

export default {
  kind: "audio",
  render({ value, onChange, ctx }) {
    const url = h("input", { type: "text", placeholder: "Sin sonido", value: value ?? "" });
    let current = null;
    const play = () => { current?.pause(); if (url.value) { current = new Audio(url.value); current.play().catch(() => ctx.toast("No se pudo reproducir", "error")); } };
    url.addEventListener("input", () => onChange(url.value.trim()));
    const choose = async () => {
      const picked = await openGallery({ kind: "audio", toast: ctx.toast });
      if (picked) { url.value = picked; onChange(picked); }
    };
    return {
      el: h("div", { class: "stack" },
        h("div", { class: "row" },
          h("button", { class: "btn grow", type: "button", onclick: choose }, "Elegir / subir sonido…"),
          h("button", { class: "btn", type: "button", title: "Escuchar", onclick: play }, "▶"),
          h("button", { class: "btn btn--ghost", type: "button", title: "Quitar", onclick: () => { url.value = ""; onChange(""); } }, "✕")),
        url),
      set: (v) => { url.value = v ?? ""; },
    };
  },
};
