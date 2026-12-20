import { h } from "../core/dom.js";

/**
 * Escenario virtual de 1920x1080 que se escala para caber en su contenedor.
 * Mantiene sincronizados los widgets del store con instancias DOM (una por widget).
 * mode: "overlay" (OBS) | "admin" (vista previa editable)
 */
export class Stage {
  constructor(viewport, { store, bus, registry, mode, width = 1920, height = 1080, fit = "contain" }) {
    this.viewport = viewport;
    this.store = store;
    this.bus = bus;
    this.registry = registry;
    this.mode = mode;
    this.width = width;
    this.height = height;
    this.fitMode = fit;
    this.scale = 1;
    this.items = new Map();   // id -> { host, instance, configKey }

    this.root = h("div", { class: "sk-stage", style: { width: `${width}px`, height: `${height}px` } });
    viewport.append(this.root);

    store.on("snapshot", () => this.#rebuild());
    store.on("widget:created", (w) => this.#add(w));
    store.on("widget:updated", (w) => this.#update(w));
    store.on("widget:deleted", (id) => this.#remove(id));
    new ResizeObserver(() => this.fit()).observe(viewport);
    this.#rebuild();
    this.fit();
  }

  hostOf(id) { return this.items.get(id)?.host; }

  fit() {
    const vw = this.viewport.clientWidth || this.width;
    const vh = this.viewport.clientHeight || this.height;
    if (this.fitMode === "stretch") {
      const sx = vw / this.width;
      const sy = vh / this.height;
      this.scale = sx;
      Object.assign(this.root.style, {
        transform: `scale(${sx}, ${sy})`, left: "0px", top: "0px",
      });
      return;
    }
    this.scale = this.fitMode === "none" ? 1 : Math.min(vw / this.width, vh / this.height);
    const left = Math.max(0, (vw - this.width * this.scale) / 2);
    const top = Math.max(0, (vh - this.height * this.scale) / 2);
    Object.assign(this.root.style, { transform: `scale(${this.scale})`, left: `${left}px`, top: `${top}px` });
  }

  #rebuild() {
    [...this.items.keys()].forEach((id) => this.#remove(id));
    this.store.widgets.forEach((w) => this.#add(w));
  }

  #add(widget) {
    if (this.items.has(widget.id)) return this.#update(widget);
    const host = h("div", { class: "sk-host", dataset: { id: widget.id, type: widget.type } });
    const definition = this.registry.get(widget.type);
    let instance;
    try {
      instance = definition.create({ widget, store: this.store, bus: this.bus, mode: this.mode });
    } catch (err) {
      console.error(`[stage] fallo creando ${widget.type}`, err);
    }
    if (!instance) instance = { el: h("div", { style: { color: "#f66", font: "14px sans-serif" } }, `⚠ ${widget.type}`), update() {}, destroy() {} };
    host.append(instance.el);
    if (this.mode === "admin") {
      host.append(h("button", { class: "sk-resize-handle", type: "button", title: "Cambiar tamaño", "aria-label": "Cambiar tamaño del widget" }));
    }
    this.root.append(host);
    this.items.set(widget.id, { host, instance, configKey: JSON.stringify(widget.config) });
    this.#place(host, widget);
  }

  #update(widget) {
    const item = this.items.get(widget.id);
    if (!item) return this.#add(widget);
    this.#place(item.host, widget);
    const key = JSON.stringify(widget.config);
    if (key !== item.configKey) {          // mover un widget no vuelve a pintar su contenido
      item.configKey = key;
      try { item.instance.update(widget); } catch (err) { console.error(`[stage] update ${widget.type}`, err); }
    }
  }

  #remove(id) {
    const item = this.items.get(id);
    if (!item) return;
    try { item.instance.destroy?.(); } catch (err) { console.error(err); }
    item.host.remove();
    this.items.delete(id);
  }

  #place(host, widget) {
    host.style.transform = `translate(${widget.x}px, ${widget.y}px) scale(${widget.scale})`;
    host.style.zIndex = String(widget.z_index);
    if (this.mode === "overlay") host.style.display = widget.visible ? "" : "none";
    else host.classList.toggle("is-off", !widget.visible);
  }
}
