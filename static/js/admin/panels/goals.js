import { h, clear } from "../../core/dom.js";

export default {
  id: "goals", title: "Metas", slot: "left", order: 20,
  mount(el, { store, send, dialogs }) {
    const list = h("div", { class: "stack" });
    const rows = new Map();   // id -> { el, update(goal) }

    function row(goal) {
      const name = h("strong", {});
      const bar = h("i");
      const current = h("input", { type: "number", min: 0 });
      const target = h("input", { type: "number", min: 1 });
      const delta = h("input", { type: "number", value: 100, title: "Cantidad para sumar/restar" });
      const commit = (key, input) => () => { if (input.value !== "") send("goal.update", { id: goal.id, [key]: Number(input.value) }); };
      current.addEventListener("change", commit("current", current));
      target.addEventListener("change", commit("target", target));
      const meta = h("small", { class: "muted" });
      const el = h("div", { class: "goal" },
        h("div", { class: "row" }, name, h("span", { class: "spacer" }), meta),
        h("div", { class: "goal__bar" }, bar),
        h("div", { class: "goal__nums" }, current, h("span", { class: "muted" }, "de"), target),
        h("div", { class: "row" },
          h("button", { class: "btn btn--small", type: "button", onclick: () => send("goal.add", { id: goal.id, amount: -Math.abs(Number(delta.value) || 0) }) }, "−"),
          delta,
          h("button", { class: "btn btn--small", type: "button", onclick: () => send("goal.add", { id: goal.id, amount: Math.abs(Number(delta.value) || 0) }) }, "+"),
          h("span", { class: "spacer" }),
          h("button", { class: "btn btn--small", type: "button", onclick: async () => { if (await dialogs.confirm("Reiniciar meta", "El contador volverá a 0.")) send("goal.reset", { id: goal.id }); } }, "Reiniciar"),
          h("button", { class: "btn btn--small btn--danger", type: "button", title: "Eliminar meta", onclick: async () => { if (await dialogs.confirm("Eliminar meta", `¿Quieres eliminar «${goal.name}»?`, { danger: true, confirmLabel: "Eliminar" })) send("goal.delete", { id: goal.id }); } }, "🗑")));
      const update = (g) => {
        goal = g;
        name.textContent = g.name;
        meta.textContent = `${g.metric} · ${g.percent}%`;
        bar.style.width = `${Math.min(100, g.percent)}%`;
        if (document.activeElement !== current) current.value = g.current;
        if (document.activeElement !== target) target.value = g.target;
      };
      update(goal);
      return { el, update };
    }

    function rebuild() {
      clear(list); rows.clear();
      if (!store.goals.size) list.append(h("p", { class: "muted" }, "No hay metas todavía."));
      for (const g of store.goals.values()) { const r = row(g); rows.set(g.id, r); list.append(r.el); }
    }

    // --- crear meta ---
    const name = h("input", { type: "text", placeholder: "Nombre (p. ej. Meta de bits)" });
    const metric = h("select", {});
    const target = h("input", { type: "number", min: 1, value: 1000, title: "Objetivo" });
    const form = h("details", { class: "add" }, h("summary", {}, "＋ Nueva meta"),
      h("div", { class: "stack", style: { marginTop: "8px" } }, name, h("div", { class: "row" }, metric, target),
        h("button", { class: "btn btn--primary", type: "button", onclick: async () => {
          const g = await send("goal.create", { name: name.value || "Nueva meta", metric: metric.value, target: Number(target.value) });
          if (g) { name.value = ""; form.open = false; }
        } }, "Crear meta")));

    store.on("snapshot", () => { metric.replaceChildren(...store.metrics.map((m) => h("option", { value: m.key }, m.label))); rebuild(); });
    store.on("goal:created", rebuild);
    store.on("goal:deleted", rebuild);
    store.on("goal:updated", (g) => rows.get(g.id)?.update(g));
    el.append(list, form);
    rebuild();
  },
};
