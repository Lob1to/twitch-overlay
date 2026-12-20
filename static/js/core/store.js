import { Emitter } from "./emitter.js";

/**
 * Estado del cliente (widgets, metas, diseños, catálogos), alimentado por los mensajes del servidor.
 * Eventos: "snapshot", "widget:created|updated|deleted", "goal:created|updated|deleted",
 *          "design:created|updated|deleted", "selection".
 */
export class Store extends Emitter {
  widgets = new Map();
  goals = new Map();
  designs = new Map();
  layerTypes = { types: [], settings: [] };   // solo el admin los recibe
  designTemplates = [];
  alertVariables = [];
  widgetTypes = [];
  eventKinds = [];
  metrics = [];
  meta = {};
  snapshot = {};
  selectedId = null;
  locked = new Set();   // widgets que se están arrastrando localmente: no pisar su posición

  attach(client) {
    client.on("state.snapshot", (p) => this.applySnapshot(p));
    client.on("widget.created", (w) => this.upsertWidget(w, "widget:created"));
    client.on("widget.updated", (w) => this.upsertWidget(w, "widget:updated"));
    client.on("widget.deleted", ({ id }) => this.removeWidget(id));
    client.on("goal.created", (g) => this.upsertGoal(g, "goal:created"));
    client.on("goal.updated", (g) => this.upsertGoal(g, "goal:updated"));
    client.on("goal.deleted", ({ id }) => this.removeGoal(id));
    client.on("design.created", (d) => this.upsertDesign(d));
    client.on("design.updated", (d) => this.upsertDesign(d));
    client.on("design.deleted", ({ id }) => this.removeDesign(id));
  }

  applySnapshot(p) {
    this.snapshot = p;
    this.widgets = new Map((p.widgets || []).map((w) => [w.id, w]));
    this.goals = new Map((p.goals || []).map((g) => [g.id, g]));
    this.designs = new Map((p.designs || []).map((d) => [d.id, d]));
    this.layerTypes = p.layer_types || { types: [], settings: [] };
    this.designTemplates = p.design_templates || [];
    this.alertVariables = p.alert_variables || [];
    this.widgetTypes = p.widget_types || [];
    this.eventKinds = p.event_kinds || [];
    this.metrics = p.metrics || [];
    this.meta = p.meta || {};
    if (this.selectedId && !this.widgets.has(this.selectedId)) this.selectedId = null;
    this.emit("snapshot", this);
  }

  upsertWidget(w, event) {
    const previous = this.widgets.get(w.id);
    const next = this.locked.has(w.id) && previous ? { ...w, x: previous.x, y: previous.y } : w;
    this.widgets.set(w.id, next);
    this.emit(previous ? "widget:updated" : "widget:created", next);
  }

  /** Cambio optimista (antes de que el servidor confirme). `patch.config` se mezcla. */
  patchLocal(id, patch) {
    const w = this.widgets.get(id);
    if (!w) return;
    const next = { ...w, ...patch, config: { ...w.config, ...(patch.config || {}) } };
    this.widgets.set(id, next);
    this.emit("widget:updated", next);
  }

  removeWidget(id) {
    if (!this.widgets.delete(id)) return;
    if (this.selectedId === id) this.select(null);
    this.emit("widget:deleted", id);
  }

  upsertGoal(g) {
    const existed = this.goals.has(g.id);
    this.goals.set(g.id, g);
    this.emit(existed ? "goal:updated" : "goal:created", g);
  }

  removeGoal(id) {
    if (this.goals.delete(id)) this.emit("goal:deleted", id);
  }

  upsertDesign(d) {
    const existed = this.designs.has(d.id);
    this.designs.set(d.id, d);
    this.emit(existed ? "design:updated" : "design:created", d);
  }

  removeDesign(id) {
    if (this.designs.delete(id)) this.emit("design:deleted", id);
  }

  select(id) {
    if (this.selectedId === id) return;
    this.selectedId = id;
    this.emit("selection", id);
  }

  typeOf(widget) {
    return this.widgetTypes.find((t) => t.key === widget.type);
  }
}
