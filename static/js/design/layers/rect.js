import { applyBox, applyShadow, applyStroke, fillCss, newLayerElement } from "./_common.js";

export default {
  type: "rect",
  create() {
    const el = newLayerElement("sk-layer--rect");
    return {
      el,
      update(layer) {
        applyBox(el, layer);
        el.style.borderRadius = `${layer.radius}px`;
        el.style.background = fillCss(layer);
        el.style.backgroundOrigin = "border-box";
        applyStroke(el, layer);
        applyShadow(el, layer);
      },
    };
  },
};
