import { h } from "../core/dom.js";
import { Emitter } from "../core/emitter.js";
import { createDesignView } from "../design/design-view.js";
import { scalesTypography, scaledTypography } from "./resize-text.js";

const MIN_ZOOM = 0.1, MAX_ZOOM = 4, MIN_SIZE = 4, SNAP_PX = 6, ROTATE_STEP = 15;
const HANDLES = [
  { id: "nw", sx: -1, sy: -1, cursor: "nwse-resize" }, { id: "n", sx: 0, sy: -1, cursor: "ns-resize" },
  { id: "ne", sx: 1, sy: -1, cursor: "nesw-resize" }, { id: "e", sx: 1, sy: 0, cursor: "ew-resize" },
  { id: "se", sx: 1, sy: 1, cursor: "nwse-resize" }, { id: "s", sx: 0, sy: 1, cursor: "ns-resize" },
  { id: "sw", sx: -1, sy: 1, cursor: "nesw-resize" }, { id: "w", sx: -1, sy: 0, cursor: "ew-resize" },
];
const round = (n) => Math.round(n);
const toRad = (deg) => (deg * Math.PI) / 180;

/** ¿Está el punto (en coordenadas del diseño) dentro de la capa, contando su rotación? */
function layerContains(layer, p) {
  const a = toRad(layer.rotation);
  const dx = p.x - (layer.x + layer.width / 2);
  const dy = p.y - (layer.y + layer.height / 2);
  const lx = dx * Math.cos(a) + dy * Math.sin(a);
  const ly = -dx * Math.sin(a) + dy * Math.cos(a);
  return Math.abs(lx) <= layer.width / 2 && Math.abs(ly) <= layer.height / 2;
}

/**
 * El lienzo del editor: dibuja el diseño con el MISMO renderer que el overlay (`design-view.js`)
 * y le superpone selección, manejadores (tamaño y rotación), guías de alineación, zoom y desplazamiento.
 * Eventos: "zoom" (número).
 */
export class Canvas extends Emitter {
  zoom = 1;
  #pan = { x: 0, y: 0 };
  #vars = {};
  #spaceDown = false;
  #gestureCount = 0;

  constructor(area, { state, onFiles }) {
    super();
    this.area = area;
    this.state = state;
    this.onFiles = onFiles;
    this.view = createDesignView({ mode: "editor" });
    this.frame = h("div", { class: "ed-frame" });
    this.guides = h("div", { class: "ed-guides" });
    this.sel = h("div", { class: "ed-sel", hidden: true },
      HANDLES.map((hd) => h("i", { class: `ed-handle ed-handle--${hd.id}`, dataset: { handle: hd.id }, style: { cursor: hd.cursor } })),
      h("i", { class: "ed-rotate", dataset: { handle: "rotate" }, title: "Rotar (Shift = de 15° en 15°)" }));
    this.world = h("div", { class: "ed-world" }, this.view.el, this.frame, this.guides, this.sel);
    area.append(this.world);

    area.addEventListener("pointerdown", (e) => this.#pointerDown(e));
    area.addEventListener("dblclick", (e) => this.#doubleClick(e));
    area.addEventListener("wheel", (e) => this.#wheel(e), { passive: false });
    area.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); area.classList.add("is-dropping"); } });
    area.addEventListener("dragleave", () => area.classList.remove("is-dropping"));
    area.addEventListener("drop", (e) => this.#drop(e));
    window.addEventListener("keydown", (e) => this.#keyDown(e));
    window.addEventListener("keyup", (e) => { if (e.code === "Space") { this.#spaceDown = false; area.classList.remove("is-panning"); } });
    new ResizeObserver(() => { if (!this.#fitted) this.fit(); }).observe(area);

    state.on("open", () => { this.#fitted = false; this.#render(); requestAnimationFrame(() => this.fit()); });
    state.on("change", () => this.#render());
    state.on("selection", () => this.#paintSelection());
  }

  #fitted = false;

  setVars(vars) { this.#vars = vars; this.#render(); }
  get design() { return this.state.design; }

  #render() {
    this.view.render(this.design, this.#vars);
    const d = this.design;
    this.frame.hidden = !d;
    if (d) Object.assign(this.frame.style, { width: `${d.width}px`, height: `${d.height}px` });
    this.#paintSelection();
  }

  // ---------------------------------------------------------------- zoom y desplazamiento
  #applyView() {
    this.world.style.transform = `translate(${this.#pan.x}px, ${this.#pan.y}px) scale(${this.zoom})`;
    this.world.style.setProperty("--z", String(1 / this.zoom));
    this.emit("zoom", this.zoom);
  }

  fit() {
    const d = this.design;
    if (!d) return;
    const margin = 56;
    const aw = this.area.clientWidth, ah = this.area.clientHeight;
    if (!aw || !ah) return;
    this.zoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, Math.min((aw - margin * 2) / d.width, (ah - margin * 2) / d.height)));
    this.#pan = { x: (aw - d.width * this.zoom) / 2, y: (ah - d.height * this.zoom) / 2 };
    this.#fitted = true;
    this.#applyView();
  }

  setZoom(next, around = null) {
    const rect = this.area.getBoundingClientRect();
    const cx = around ? around.x - rect.left : this.area.clientWidth / 2;
    const cy = around ? around.y - rect.top : this.area.clientHeight / 2;
    const zoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, next));
    const k = zoom / this.zoom;
    this.#pan = { x: cx - (cx - this.#pan.x) * k, y: cy - (cy - this.#pan.y) * k };
    this.zoom = zoom;
    this.#fitted = true;
    this.#applyView();
  }

  #wheel(e) {
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) this.setZoom(this.zoom * Math.exp(-e.deltaY * 0.0015), { x: e.clientX, y: e.clientY });
    else { this.#pan = { x: this.#pan.x - e.deltaX, y: this.#pan.y - e.deltaY }; this.#fitted = true; this.#applyView(); }
  }

  /** Posición del puntero en coordenadas del diseño (ya descontados zoom y desplazamiento). */
  #point(e) {
    const rect = this.frame.getBoundingClientRect();
    return { x: (e.clientX - rect.left) / this.zoom, y: (e.clientY - rect.top) / this.zoom };
  }

  // ---------------------------------------------------------------- selección visual
  #paintSelection() {
    const layer = this.state.layer;
    this.sel.hidden = !layer || !layer.visible;
    if (this.sel.hidden) return;
    Object.assign(this.sel.style, {
      left: `${layer.x}px`, top: `${layer.y}px`, width: `${layer.width}px`, height: `${layer.height}px`,
      transform: layer.rotation ? `rotate(${layer.rotation}deg)` : "",
    });
    this.sel.classList.toggle("is-locked", layer.locked);
  }

  #showGuides(vertical, horizontal) {
    this.guides.replaceChildren(
      ...vertical.map((x) => h("i", { class: "ed-guide ed-guide--v", style: { left: `${x}px` } })),
      ...horizontal.map((y) => h("i", { class: "ed-guide ed-guide--h", style: { top: `${y}px` } })));
  }

  // ---------------------------------------------------------------- puntero
  #hit(p) {
    const layers = this.design.layers;
    for (let i = layers.length - 1; i >= 0; i--) {
      if (layers[i].visible && !layers[i].locked && layerContains(layers[i], p)) return layers[i];
    }
    return null;
  }

  #pointerDown(e) {
    if (e.target.closest?.(".ed-textedit")) return;     // se está escribiendo sobre el lienzo: el clic es del cursor de texto
    if (!this.design || (e.button !== 0 && e.button !== 1)) return;
    const handle = e.target.closest?.("[data-handle]")?.dataset.handle;
    if (e.button === 1 || this.#spaceDown) return this.#startPan(e);
    if (handle && this.state.layer && !this.state.layer.locked) {
      return handle === "rotate" ? this.#startRotate(e) : this.#startResize(e, HANDLES.find((hd) => hd.id === handle));
    }
    const hit = this.#hit(this.#point(e));
    if (!hit) { this.state.select(null); return this.#startPan(e); }
    this.state.select(hit.id);
    this.#startMove(e, hit);
  }

  #doubleClick(e) {
    if (e.target.closest?.(".ed-textedit")) return;     // doble clic dentro del texto = seleccionar palabra
    const hit = this.design && this.#hit(this.#point(e));
    if (hit?.type === "text") this.emit("edit-text", hit.id);
    else if (hit?.type === "image") this.emit("edit-image", hit.id);
  }

  /** Arrastre genérico: llama `onMove(evento)` hasta soltar. */
  #drag(e, onMove, onEnd = () => {}) {
    e.preventDefault();
    this.area.setPointerCapture(e.pointerId);
    const move = (ev) => onMove(ev);
    const up = () => {
      this.area.removeEventListener("pointermove", move);
      this.area.removeEventListener("pointerup", up);
      this.area.removeEventListener("pointercancel", up);
      this.state.endGesture();
      this.#showGuides([], []);
      onEnd();
    };
    this.area.addEventListener("pointermove", move);
    this.area.addEventListener("pointerup", up);
    this.area.addEventListener("pointercancel", up);
  }

  #startPan(e) {
    const start = { x: e.clientX, y: e.clientY, pan: { ...this.#pan } };
    this.area.classList.add("is-panning");
    this.#drag(e, (ev) => {
      this.#pan = { x: start.pan.x + ev.clientX - start.x, y: start.pan.y + ev.clientY - start.y };
      this.#fitted = true;
      this.#applyView();
    }, () => this.area.classList.remove("is-panning"));
  }

  #startMove(e, layer) {
    if (layer.locked) return;
    const key = `move-${++this.#gestureCount}`;
    const origin = this.#point(e);
    const start = { x: layer.x, y: layer.y };
    const others = this.design.layers.filter((l) => l.id !== layer.id && l.visible);
    this.#drag(e, (ev) => {
      const p = this.#point(ev);
      let dx = p.x - origin.x, dy = p.y - origin.y;
      if (ev.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) dy = 0; else dx = 0; }
      let x = start.x + dx, y = start.y + dy;
      const guides = { v: [], h: [] };
      if (!ev.altKey) {           // Alt = sin imanes
        const snapX = this.#snap(x, layer.width, [0, this.design.width / 2, this.design.width, ...others.flatMap((o) => [o.x, o.x + o.width / 2, o.x + o.width])]);
        const snapY = this.#snap(y, layer.height, [0, this.design.height / 2, this.design.height, ...others.flatMap((o) => [o.y, o.y + o.height / 2, o.y + o.height])]);
        if (snapX) { x = snapX.value; guides.v.push(snapX.line); }
        if (snapY) { y = snapY.value; guides.h.push(snapY.line); }
      }
      this.#showGuides(guides.v, guides.h);
      this.state.patchLayer(layer.id, { x: round(x), y: round(y) }, key);
    });
  }

  /** Busca el imán más cercano para los bordes y el centro de la capa (posición `pos`, tamaño `size`). */
  #snap(pos, size, targets) {
    const threshold = SNAP_PX / this.zoom;
    let best = null;
    for (const offset of [0, size / 2, size]) {
      for (const target of targets) {
        const diff = target - (pos + offset);
        if (Math.abs(diff) <= threshold && (!best || Math.abs(diff) < Math.abs(best.diff))) best = { diff, line: target };
      }
    }
    return best ? { value: pos + best.diff, line: best.line } : null;
  }

  #startResize(e, handle) {
    const layer = { ...this.state.layer };
    const key = `resize-${++this.#gestureCount}`;
    const origin = this.#point(e);
    const cos = Math.cos(toRad(layer.rotation)), sin = Math.sin(toRad(layer.rotation));
    this.#drag(e, (ev) => {
      const p = this.#point(ev);
      const wx = p.x - origin.x, wy = p.y - origin.y;
      // el movimiento del puntero se pasa al eje de la capa (puede estar rotada)
      const dx = wx * cos + wy * sin, dy = -wx * sin + wy * cos;
      let w = layer.width + handle.sx * dx, hh = layer.height + handle.sy * dy;
      const scalesText = scalesTypography(layer, handle);
      if (handle.sx && handle.sy && (ev.shiftKey || scalesText)) {     // esquina + Shift (o texto) = mantener proporción
        const k = Math.max(w / layer.width, hh / layer.height);
        w = layer.width * k; hh = layer.height * k;
      }
      w = Math.max(MIN_SIZE, w); hh = Math.max(MIN_SIZE, hh);
      const edgeX = handle.sx ? (w - layer.width) * handle.sx : 0;     // cuánto se movió realmente el borde
      const edgeY = handle.sy ? (hh - layer.height) * handle.sy : 0;
      // el borde opuesto queda fijo: el centro se desplaza la mitad del movimiento, en coordenadas del diseño
      const cx = layer.x + layer.width / 2 + (edgeX / 2) * cos - (edgeY / 2) * sin;
      const cy = layer.y + layer.height / 2 + (edgeX / 2) * sin + (edgeY / 2) * cos;
      const patch = { width: round(w), height: round(hh), x: round(cx - w / 2), y: round(cy - hh / 2) };
      if (scalesText) Object.assign(patch, scaledTypography(layer, w / layer.width));   // la letra crece con la caja
      this.state.patchLayer(layer.id, patch, key);
    });
  }

  #startRotate(e) {
    const layer = this.state.layer;
    const key = `rotate-${++this.#gestureCount}`;
    const cx = layer.x + layer.width / 2, cy = layer.y + layer.height / 2;
    this.#drag(e, (ev) => {
      const p = this.#point(ev);
      let angle = (Math.atan2(p.y - cy, p.x - cx) * 180) / Math.PI + 90;
      if (ev.shiftKey) angle = Math.round(angle / ROTATE_STEP) * ROTATE_STEP;
      if (angle > 180) angle -= 360;
      this.state.patchLayer(layer.id, { rotation: round(angle) }, key);
    });
  }

  // ---------------------------------------------------------------- archivos y teclado
  #drop(e) {
    e.preventDefault();
    this.area.classList.remove("is-dropping");
    const files = [...(e.dataTransfer?.files || [])];
    if (files.length && this.design) this.onFiles(files, this.#point(e));
  }

  #keyDown(e) {
    if (e.target.closest?.("input, textarea, select, [contenteditable], dialog")) return;
    const mod = e.ctrlKey || e.metaKey;
    const s = this.state;
    if (e.code === "Space") { this.#spaceDown = true; this.area.classList.add("is-panning"); e.preventDefault(); return; }
    if (mod && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? s.redo() : s.undo(); return; }
    if (mod && e.key.toLowerCase() === "y") { e.preventDefault(); s.redo(); return; }
    if (mod && e.key === "0") { e.preventDefault(); this.fit(); return; }
    const layer = s.layer;
    if (!layer) return;
    if (mod && e.key.toLowerCase() === "d") { e.preventDefault(); s.duplicateLayer(layer.id); return; }
    if (e.key === "Escape") { s.select(null); return; }
    if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); s.removeLayer(layer.id); return; }
    if (!e.key.startsWith("Arrow") || layer.locked) return;
    e.preventDefault();
    const step = e.shiftKey ? 10 : 1;
    const dx = e.key === "ArrowLeft" ? -step : e.key === "ArrowRight" ? step : 0;
    const dy = e.key === "ArrowUp" ? -step : e.key === "ArrowDown" ? step : 0;
    s.patchLayer(layer.id, { x: layer.x + dx, y: layer.y + dy }, `nudge-${layer.id}`);
  }
}
