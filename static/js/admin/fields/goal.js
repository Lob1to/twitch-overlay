import { h } from "../../core/dom.js";

/** Selector de la meta enlazada. Se mantiene al día cuando se crean o borran metas. */
export default {
  kind: "goal",
  render({ value, onChange, ctx }) {
    let current = value ?? "";
    const select = h("select", { onchange: () => { current = select.value; onChange(current); } });
    const fill = () => {
      select.replaceChildren(h("option", { value: "" }, "— elige una meta —"),
        ...[...ctx.store.goals.values()].map((g) => h("option", { value: g.id }, `${g.name} (${g.metric})`)));
      select.value = current;
    };
    fill();
    ["goal:created", "goal:updated", "goal:deleted", "snapshot"].forEach((e) => ctx.store.on(e, () => { if (select.isConnected) fill(); }));
    return { el: select, set: (v) => { current = v ?? ""; select.value = current; } };
  },
};
