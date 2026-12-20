import { h } from "../../core/dom.js";
import { openGallery } from "../gallery.js";

export default {
  kind: "image",
  render({ value, onChange, ctx }) {
    const preview = h("img", { class: "preview-img", alt: "" });
    const url = h("input", { type: "text", placeholder: "/static/icons/... o URL https://", value: value ?? "" });
    const show = (v) => { if (v) { preview.src = v; preview.style.visibility = ""; } else preview.style.visibility = "hidden"; };
    show(value);

    url.addEventListener("input", () => { show(url.value); onChange(url.value.trim()); });
    const choose = async () => {
      const picked = await openGallery({ kind: "image", toast: ctx.toast });
      if (picked) { url.value = picked; show(picked); onChange(picked); }
    };
    const clear = () => { url.value = ""; show(""); onChange(""); };
    return {
      el: h("div", { class: "stack" },
        h("div", { class: "row" }, preview, h("button", { class: "btn grow", type: "button", onclick: choose }, "Elegir / subir imagen…"),
          h("button", { class: "btn btn--ghost", type: "button", title: "Quitar", onclick: clear }, "✕")),
        url),
      set: (v) => { url.value = v ?? ""; show(v); },
    };
  },
};
