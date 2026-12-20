import { h, clear } from "../../core/dom.js";
import { numberBox, section } from "../../core/controls.js";

const SCALE_PRESETS = [[0.5, "50%"], [0.75, "75%"], [1, "100%"], [1.5, "150%"], [2, "200%"]];

const SAVE_DELAY_MS = 180;

export default {
  id: "inspector", title: "Propiedades", slot: "right", order: 10,
  mount(el, ctx) {
    const { store, registry, editors, send, toast, dialogs } = ctx;
    const pending = new Map();   // widget id -> { patch, prev, timer }
    let form = null;             // { id, controls: [{key, row, editor}], props: {...} }

    // ---------- guardado: cambio local inmediato (vista previa) + envío con pausa ----------
    function save(id, patch) {
      const w = store.widgets.get(id);
      if (!w) return;
      const p = pending.get(id) || { patch: {}, prev: {}, timer: 0 };
      for (const [key, value] of Object.entries(patch)) {
        if (key === "config") {
          for (const [ck, cv] of Object.entries(value)) {
            p.prev.config ??= {};
            if (!(ck in p.prev.config)) p.prev.config[ck] = w.config[ck];
            p.patch.config = { ...p.patch.config, [ck]: cv };
          }
        } else {
          if (!(key in p.prev)) p.prev[key] = w[key];
          p.patch[key] = value;
        }
      }
      store.patchLocal(id, patch);
      clearTimeout(p.timer);
      p.timer = setTimeout(() => flush(id), SAVE_DELAY_MS);
      pending.set(id, p);
    }

    async function flush(id) {
      const p = pending.get(id);
      if (!p) return;
      pending.delete(id);
      const result = await send("widget.update", { id, ...p.patch });
      if (!result && store.widgets.has(id)) {      // el servidor lo rechazó: volver al valor anterior
        store.patchLocal(id, p.prev);
        if (form?.id === id) form.refresh();
      }
    }

    // ---------- construcción del formulario ----------
    function build(widget) {
      const type = store.typeOf(widget);
      const def = registry.get(widget.type);
      const id = widget.id;
      const controls = [];

      // --- cabecera: nombre, posición, escala, capa ---
      const name = h("input", { type: "text", value: widget.name });
      name.addEventListener("input", () => name.value.trim() && save(id, { name: name.value }));
      const px = numberBox({ label: "X", value: widget.x, step: 1, suffix: "px", onChange: (n) => save(id, { x: n }) });
      const py = numberBox({ label: "Y", value: widget.y, step: 1, suffix: "px", onChange: (n) => save(id, { y: n }) });
      const sc = numberBox({ label: "Escala", value: widget.scale, min: 0.1, max: 6, step: 0.05, onChange: (n) => save(id, { scale: n }) });
      const zi = numberBox({ label: "Capa", value: widget.z_index, step: 1, onChange: (n) => save(id, { z_index: n }) });
      const scaleChips = SCALE_PRESETS.map(([value, label]) =>
        h("button", { class: "chip-btn", type: "button", onclick: () => { sc.set(value); sc.input.value = value; save(id, { scale: value }); } }, label));
      const visible = h("input", { type: "checkbox", checked: widget.visible, onchange: () => save(id, { visible: visible.checked }) });

      const actions = (def?.actions || []).map((a) =>
        h("button", { class: "btn", type: "button", onclick: () => a.run({ send, toast, store }, store.widgets.get(id)) }, a.label));
      const duplicate = h("button", { class: "btn", type: "button", onclick: async () => {
        const w = store.widgets.get(id);
        const copy = await send("widget.create", { type: w.type, name: `${w.name} (copia)`, x: w.x + 30, y: w.y + 30, config: w.config });
        if (copy) store.select(copy.id);
      } }, "Duplicar");
      const remove = h("button", { class: "btn btn--danger", type: "button", onclick: async () => {
        const w = store.widgets.get(id);
        if (w && await dialogs.confirm("Eliminar widget", `¿Quieres eliminar «${w.name}»?`, { danger: true, confirmLabel: "Eliminar" })) send("widget.delete", { id });
      } }, "Eliminar");

      const root = h("div", {},
        h("div", { class: "field" }, h("label", {}, `${type?.label || widget.type}`), name),
        h("div", { class: "pos" }, px.el, py.el),
        h("div", { class: "field" }, h("label", {}, "Tamaño del widget"), h("div", { class: "pos" }, sc.el, zi.el), h("div", { class: "chip-row" }, scaleChips),
          h("span", { class: "help" }, "Escala: agranda o achica todo el widget. Capa: cuál queda por encima. Arrastra la letra de cada caja para ajustar.")),
        h("div", { class: "field field--inline" }, h("label", {}, "Visible en el overlay"), visible),
        h("div", { class: "row", style: { flexWrap: "wrap", marginTop: "8px" } }, ...actions, duplicate, remove));

      // --- campos propios del tipo de widget, en secciones plegables por grupo ---
      // Un campo con `when` solo se muestra mientras otro campo tenga cierto valor (p. ej. la tarjeta clásica solo sin diseño).
      const sections = new Map();   // grupo -> { box, rows }
      for (const spec of type?.fields || []) {
        const module = editors.get(spec.kind);
        if (!module) { console.warn(`[inspector] no hay editor para campos "${spec.kind}"`); continue; }
        const editor = module.render({ spec, value: widget.config[spec.key], ctx, onChange: (v) => save(id, { config: { [spec.key]: v } }) });
        const row = h("div", { class: `field${module.inline ? " field--inline" : ""}` }, h("label", {}, spec.label), editor.el, spec.help && h("span", { class: "help" }, spec.help));
        if (!sections.has(spec.group)) {
          const body = h("div");
          sections.set(spec.group, { box: section(spec.group, [body], { open: sections.size < 3 }), body, rows: [] });
        }
        const entry = sections.get(spec.group);
        entry.body.append(row);
        entry.rows.push(row);
        controls.push({ key: spec.key, spec, row, editor, entry });
      }
      sections.forEach(({ box }) => root.append(box));

      const applyConditions = (config) => {
        for (const c of controls) c.row.hidden = !!c.spec.when && config[c.spec.when.key] !== c.spec.when.value;
        sections.forEach(({ box, rows }) => { box.hidden = rows.every((row) => row.hidden); });
      };
      applyConditions(widget.config);

      // Sincroniza los controles con el estado actual (p. ej. otro admin cambió algo), sin pisar lo que se está escribiendo.
      const refresh = () => {
        const w = store.widgets.get(id);
        if (!w) return;
        const idle = (node) => !node.contains(document.activeElement);
        if (idle(name)) name.value = w.name;
        px.set(w.x); py.set(w.y); sc.set(w.scale); zi.set(w.z_index);
        visible.checked = w.visible;
        for (const c of controls) if (idle(c.row)) c.editor.set?.(w.config[c.key]);
        applyConditions(w.config);
      };
      return { id, root, refresh };
    }

    function render() {
      form = null;
      clear(el);
      const widget = store.widgets.get(store.selectedId);
      if (!widget) {
        el.append(h("div", { class: "empty" }, "Selecciona un widget en el escenario o en la lista para editarlo."));
        return;
      }
      form = build(widget);
      el.append(form.root);
    }

    store.on("selection", render);
    store.on("snapshot", render);
    store.on("widget:deleted", (id) => { if (form?.id === id) render(); });
    store.on("widget:updated", (w) => { if (form?.id === w.id) form.refresh(); });
    render();
  },
};
