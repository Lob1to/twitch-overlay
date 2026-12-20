import { layerRegistry } from "./registry.js";

/**
 * Dibuja un diseño de alerta (lienzo + capas). ES LA ÚNICA IMPLEMENTACIÓN DE DIBUJO:
 * el overlay de OBS, la vista previa del escenario, el editor y las miniaturas usan esto,
 * por eso un diseño se ve igual en todas partes.
 *
 *   const view = createDesignView({ mode });
 *   view.render(design, vars);   // se puede llamar muchas veces: solo se toca lo que cambió
 *   view.animate("in" | "out" | null);
 *   view.layerElement(id);       // el elemento de una capa (lo usa el editor para medir/seleccionar)
 *
 * mode: "overlay" (OBS) | "admin" (escenario del panel) | "editor" (editor de diseños)
 */
export function createDesignView({ mode = "overlay" } = {}) {
  const el = document.createElement("div");
  el.className = "sk-design";
  const live = new Map();       // id de capa -> { type, key, instance }
  let design = null;
  let vars = {};

  const ctx = { mode };

  function render(nextDesign, nextVars = vars) {
    design = nextDesign;
    vars = nextVars;
    if (!design) { el.replaceChildren(); live.clear(); return; }
    el.style.width = `${design.width}px`;
    el.style.height = `${design.height}px`;

    const varsKey = JSON.stringify(vars);
    const seen = new Set();
    design.layers.forEach((layer, index) => {
      const type = layerRegistry.get(layer.type);
      if (!type) return;
      seen.add(layer.id);
      let entry = live.get(layer.id);
      if (entry && entry.type !== layer.type) { entry.instance.el.remove(); live.delete(layer.id); entry = null; }
      if (!entry) {
        entry = { type: layer.type, key: "", instance: type.create(layer, ctx) };
        live.set(layer.id, entry);
      }
      // Primero se coloca en la página y después se dibuja: el texto «reducir» mide su caja y un elemento suelto mide 0.
      if (el.children[index] !== entry.instance.el) el.insertBefore(entry.instance.el, el.children[index] || null);
      const key = JSON.stringify(layer) + varsKey;
      if (key !== entry.key) { entry.key = key; entry.instance.update(layer, vars, ctx); }
    });
    for (const [id, entry] of live) {
      if (!seen.has(id)) { entry.instance.el.remove(); live.delete(id); }
    }
  }

  /** Las fuentes (Nunito) terminan de cargar después del primer dibujo y cambian las medidas del texto. */
  document.fonts?.ready.then(() => live.forEach((e) => e.instance.refit?.()));

  function animate(phase) {
    el.className = el.className.replace(/\banim-\S+/g, "").trim();
    const name = design?.animation;
    if (phase && name && name !== "none") el.classList.add(`anim-${name}-${phase}`);
  }

  return {
    el,
    render,
    animate,
    layerElement: (id) => live.get(id)?.instance.el ?? null,
    get design() { return design; },
  };
}
