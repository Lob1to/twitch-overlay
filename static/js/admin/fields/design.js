import { h } from "../../core/dom.js";
import { createThumbnail } from "../../design/thumbnail.js";

/** Selector del diseño de una alerta: lista de diseños con miniatura, y atajo al editor. */
export default {
  kind: "design",
  render({ value, onChange, ctx }) {
    const { store } = ctx;
    let current = value ?? "";
    const select = h("select", { onchange: () => { current = select.value; onChange(current); paint(); } });
    const preview = h("div", { class: "design-pick__preview" });
    const edit = h("a", { class: "btn btn--small", target: "_blank", title: "Abre el editor de diseños en otra pestaña" }, "✎ Editar este diseño");
    const create = h("a", { class: "btn btn--small btn--ghost", href: "/admin/designs", target: "_blank" }, "＋ Crear diseño");
    let thumb = null;

    function paint() {
      const design = store.designs.get(current);
      preview.replaceChildren();
      thumb = null;
      if (design) { thumb = createThumbnail(design, { width: 300, maxHeight: 130 }); preview.append(thumb.el); }
      else preview.append(h("small", { class: "muted" }, "Se usa la tarjeta clásica configurada abajo."));
      edit.hidden = !design;
      if (design) edit.href = `/admin/designs?id=${encodeURIComponent(design.id)}`;
    }
    function fill() {
      select.replaceChildren(h("option", { value: "" }, "— Tarjeta clásica (sin diseño) —"),
        ...[...store.designs.values()].map((d) => h("option", { value: d.id }, d.name)));
      select.value = store.designs.has(current) ? current : "";
      paint();
    }
    fill();
    ["design:created", "design:updated", "design:deleted", "snapshot"].forEach((e) => store.on(e, () => { if (select.isConnected) fill(); }));
    return {
      el: h("div", { class: "stack" }, select, preview, h("div", { class: "row" }, edit, create)),
      set: (v) => { current = v ?? ""; select.value = store.designs.has(current) ? current : ""; paint(); },
    };
  },
};
