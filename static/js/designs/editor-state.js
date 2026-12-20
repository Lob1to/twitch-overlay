import { Emitter } from "../core/emitter.js";
import { newLayerId } from "./ids.js";

const HISTORY_LIMIT = 100;
const SAVE_DELAY_MS = 350;
const COALESCE_MS = 900;
const clone = (value) => JSON.parse(JSON.stringify(value));

/**
 * Estado del editor: el diseño que se está editando (copia de trabajo), la capa seleccionada,
 * deshacer/rehacer y guardado automático. Toda modificación pasa por `mutate`.
 *
 * Eventos: "open" (se abrió otro diseño), "change" (cambió el documento), "selection", "status" ("saved"|"saving"|"error").
 */
export class EditorState extends Emitter {
  design = null;          // { id, name, width, height, animation, duration_ms, sound, volume, layers }
  selectedId = null;
  status = "saved";
  #undo = [];
  #redo = [];
  #lastKey = null;
  #keyTimer = 0;
  #saveTimer = 0;

  constructor({ store, send }) {
    super();
    this.store = store;
    this.send = send;
  }

  // ---------------------------------------------------------------- abrir / cerrar
  async open(id) {
    await this.flush();
    const design = this.store.designs.get(id);
    this.design = design ? clone(design) : null;
    this.selectedId = null;
    this.#undo = [];
    this.#redo = [];
    this.#lastKey = null;
    this.emit("open", this.design);
  }

  close() { this.design = null; this.selectedId = null; this.emit("open", null); }

  get layer() { return this.design?.layers.find((l) => l.id === this.selectedId) ?? null; }
  layerById(id) { return this.design?.layers.find((l) => l.id === id) ?? null; }
  get canUndo() { return this.#undo.length > 0; }
  get canRedo() { return this.#redo.length > 0; }

  select(id) {
    if (this.selectedId === id) return;
    this.selectedId = id;
    this.emit("selection", id);
  }

  // ---------------------------------------------------------------- cambios
  /**
   * Aplica un cambio al documento. `key` agrupa cambios seguidos del mismo gesto
   * (arrastrar, escribir...) para que «Deshacer» los revierta de una vez.
   */
  mutate(change, key = null) {
    if (!this.design) return;
    if (key === null || key !== this.#lastKey) this.#pushHistory();
    this.#lastKey = key;
    clearTimeout(this.#keyTimer);
    if (key !== null) this.#keyTimer = setTimeout(() => { this.#lastKey = null; }, COALESCE_MS);
    change(this.design);
    this.#changed();
  }

  /** Termina un gesto (p. ej. al soltar el mouse): el siguiente cambio será un paso nuevo de «Deshacer». */
  endGesture() { this.#lastKey = null; }

  patchLayer(id, patch, key = null) {
    this.mutate((d) => Object.assign(d.layers.find((l) => l.id === id) ?? {}, patch), key);
  }

  patchSettings(patch, key = null) { this.mutate((d) => Object.assign(d, patch), key); }

  addLayer(type, overrides = {}) {
    const spec = this.store.layerTypes.types.find((t) => t.key === type);
    if (!spec || !this.design) return null;
    const layer = { id: newLayerId(), type };
    for (const field of spec.fields) layer[field.key] = field.default;
    const same = this.design.layers.filter((l) => l.type === type).length + 1;
    Object.assign(layer, { name: `${spec.label} ${same}` }, overrides);
    // la capa nueva aparece centrada, salvo que quien la crea indique dónde (p. ej. al soltar una imagen en el lienzo)
    if (overrides.x === undefined) layer.x = Math.round((this.design.width - layer.width) / 2);
    if (overrides.y === undefined) layer.y = Math.round((this.design.height - layer.height) / 2);
    this.mutate((d) => d.layers.push(layer));
    this.select(layer.id);
    return layer;
  }

  removeLayer(id) {
    this.mutate((d) => { d.layers = d.layers.filter((l) => l.id !== id); });
    if (this.selectedId === id) this.select(null);
  }

  duplicateLayer(id) {
    const source = this.layerById(id);
    if (!source) return;
    const copy = { ...clone(source), id: newLayerId(), name: `${source.name || source.type} (copia)`, x: source.x + 20, y: source.y + 20 };
    this.mutate((d) => d.layers.splice(d.layers.indexOf(this.layerById(id)) + 1, 0, copy));
    this.select(copy.id);
  }

  /** Cambia el orden de apilado: `toIndex` es la posición en el arreglo (0 = fondo). */
  moveLayer(id, toIndex) {
    this.mutate((d) => {
      const from = d.layers.findIndex((l) => l.id === id);
      if (from < 0) return;
      const [layer] = d.layers.splice(from, 1);
      d.layers.splice(Math.max(0, Math.min(d.layers.length, toIndex)), 0, layer);
    });
  }

  // ---------------------------------------------------------------- deshacer / rehacer
  undo() { this.#travel(this.#undo, this.#redo); }
  redo() { this.#travel(this.#redo, this.#undo); }

  #travel(from, to) {
    if (!from.length || !this.design) return;
    to.push(JSON.stringify(this.design));
    this.design = JSON.parse(from.pop());
    this.#lastKey = null;
    if (this.selectedId && !this.layerById(this.selectedId)) this.select(null);
    this.#changed();
  }

  #pushHistory() {
    this.#undo.push(JSON.stringify(this.design));
    if (this.#undo.length > HISTORY_LIMIT) this.#undo.shift();
    this.#redo = [];
  }

  // ---------------------------------------------------------------- guardado
  #changed() {
    this.emit("change", this.design);
    this.#setStatus("saving");
    clearTimeout(this.#saveTimer);
    this.#saveTimer = setTimeout(() => this.flush(), SAVE_DELAY_MS);
  }

  /** Envía ya los cambios pendientes (al cambiar de diseño o cerrar la página). */
  async flush() {
    if (!this.#saveTimer || !this.design) return;
    clearTimeout(this.#saveTimer);
    this.#saveTimer = 0;
    const { id, ...document } = this.design;
    const saved = await this.send("design.update", { id, ...document });
    this.#setStatus(!saved ? "error" : this.#saveTimer ? "saving" : "saved");
  }

  #setStatus(status) {
    if (this.status === status) return;
    this.status = status;
    this.emit("status", status);
  }
}
