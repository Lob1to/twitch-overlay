import { applyBox, applyShadow, applyStroke, newLayerElement } from "./_common.js";

export default {
  type: "image",
  create() {
    const el = newLayerElement("sk-layer--image");
    const img = document.createElement("img");
    img.alt = "";
    img.draggable = false;
    el.append(img);
    return {
      el,
      update(layer, _vars, ctx) {
        applyBox(el, layer);
        el.style.borderRadius = `${layer.radius}px`;
        el.style.overflow = "hidden";
        applyStroke(el, layer);
        applyShadow(el, layer);
        if (img.getAttribute("src") !== layer.src) {
          if (layer.src) img.setAttribute("src", layer.src); else img.removeAttribute("src");
        }
        img.style.objectFit = layer.fit;
        img.style.transform = layer.flip_x ? "scaleX(-1)" : "";
        img.style.visibility = layer.src ? "" : "hidden";
        // Sin imagen elegida: en el editor se ve un recuadro de ayuda; en el overlay, nada.
        el.classList.toggle("is-empty", !layer.src && ctx.mode === "editor");
      },
    };
  },
};
