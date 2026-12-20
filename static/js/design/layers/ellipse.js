import { applyBox, applyShadow, applyStroke, fillCss, newLayerElement } from "./_common.js";

export default {
  type: "ellipse",
  create() {
    const el = newLayerElement("sk-layer--ellipse");
    el.style.borderRadius = "50%";
    return {
      el,
      update(layer) {
        applyBox(el, layer);
        el.style.background = fillCss(layer);
        el.style.backgroundOrigin = "border-box";
        applyStroke(el, layer);
        applyShadow(el, layer);
      },
    };
  },
};
