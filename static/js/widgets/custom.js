import { h } from "../core/dom.js";

/** Texto o imagen estática editable desde el panel de widgets. */
export default {
  type: "custom",

  create({ widget }) {
    let cfg = widget.config;
    const text = h("div", { class: "sk-custom__text" });
    const image = h("img", { class: "sk-custom__image", alt: "" });
    const el = h("div", { class: "sk-custom" });

    function render() {
      const isImage = cfg.mode === "image";
      if (isImage) {
        if (cfg.image) {
          image.src = cfg.image;
          el.replaceChildren(image);
        } else {
          image.removeAttribute("src");
          el.replaceChildren(h("div", { class: "sk-custom__text" }, "Elige una imagen en Propiedades"));
        }
        image.style.width = `${cfg.image_width}px`;
        image.style.height = `${cfg.image_height}px`;
      } else {
        el.replaceChildren(text);
        text.textContent = cfg.text || "";
        text.style.color = cfg.text_color;
        text.style.fontSize = `${cfg.font_size}px`;
      }
    }

    render();
    return {
      el,
      update(w) { cfg = w.config; render(); },
      destroy() {},
    };
  },
};
