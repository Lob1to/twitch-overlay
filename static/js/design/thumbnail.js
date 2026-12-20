import { h } from "../core/dom.js";
import { createDesignView } from "./design-view.js";
import { SAMPLE_VARS } from "./sample-vars.js";

/**
 * Miniatura de un diseño, dibujada con el mismo renderer que el overlay.
 *   const thumb = createThumbnail(design, { width: 120 });  thumb.el  ·  thumb.update(design)
 */
export function createThumbnail(design, { width = 120, maxHeight = 90 } = {}) {
  const view = createDesignView({ mode: "admin" });
  const box = h("div", { class: "thumb" }, view.el);
  view.el.style.transformOrigin = "0 0";
  view.el.style.position = "absolute";

  function update(next) {
    view.render(next, SAMPLE_VARS);
    const scale = Math.min(width / next.width, maxHeight / next.height);
    view.el.style.transform = `scale(${scale})`;
    box.style.width = `${next.width * scale}px`;
    box.style.height = `${next.height * scale}px`;
  }
  update(design);
  return { el: box, update };
}
