import { h, clear } from "../../core/dom.js";

export default {
  id: "widgets", title: "Widgets", slot: "left", order: 10,
  mount(el, { store, send }) {
    const list = h("div", { class: "list" });
    const menu = h("details", { class: "add" }, h("summary", {}, "＋ Agregar widget"));
    el.append(list, menu);

    function renderList() {
      clear(list);
      const items = [...store.widgets.values()].sort((a, b) => a.z_index - b.z_index);
      if (!items.length) list.append(h("p", { class: "muted" }, "Aún no hay widgets."));
      for (const w of items) {
        const type = store.typeOf(w);
        list.append(h("div", {
          class: `item${w.id === store.selectedId ? " is-active" : ""}${w.visible ? "" : " is-off"}`,
          onclick: () => store.select(w.id),
        },
        h("div", { class: "grow" }, h("div", { class: "item__name" }, w.name), h("small", {}, type?.label || w.type)),
        h("button", {
          class: "item__eye", type: "button", title: w.visible ? "Ocultar" : "Mostrar",
          onclick: (e) => { e.stopPropagation(); send("widget.update", { id: w.id, visible: !w.visible }); },
        }, w.visible ? "👁" : "🚫")));
      }
    }

    // La posición se coloca en cascada para que los widgets nuevos no queden uno encima de otro.
    function nextPosition(type) {
      const same = [...store.widgets.values()].filter((w) => w.type === type.key).length;
      const [x, y] = type.default_position;
      return { x, y: y + (same * 140) % 840 };
    }

    async function add(type, preset) {
      const config = { ...(preset?.config || {}) };
      if (preset?.goal) {                       // un preset de meta crea primero su meta
        const goal = await send("goal.create", preset.goal);
        if (!goal) return;
        config.goal_id = goal.id;
      }
      const w = await send("widget.create", { type: type.key, name: preset?.name || type.label, config, ...nextPosition(type) });
      if (w) { store.select(w.id); menu.open = false; }
    }

    function renderMenu() {
      menu.replaceChildren(h("summary", {}, "＋ Agregar widget"));
      for (const type of store.widgetTypes) {
        menu.append(
          h("div", { class: "add__type" }, `${type.label} — ${type.description}`),
          h("div", { class: "add__chips" },
            ...type.presets.map((p) => h("button", { class: "btn btn--small", type: "button", onclick: () => add(type, p) }, p.label)),
            h("button", { class: "btn btn--small btn--ghost", type: "button", onclick: () => add(type, null) }, "En blanco")),
        );
      }
    }

    ["snapshot", "widget:created", "widget:updated", "widget:deleted", "selection"].forEach((e) => store.on(e, renderList));
    store.on("snapshot", renderMenu);
    renderList();
  },
};
