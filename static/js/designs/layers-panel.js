import { h, clear } from "../core/dom.js";
import { openGallery } from "../admin/gallery.js";
import { iconButton } from "../core/controls.js";
import { imageLayerOverrides } from "./image-tools.js";

const GLYPHS = { rect: "▭", ellipse: "◯", text: "T", image: "🖼" };

/** Panel «Capas»: lista (arriba = al frente), mostrar/ocultar, bloquear, renombrar, reordenar arrastrando y botones para agregar. */
export function mountLayersPanel(el, { state, store, toast }) {
  const list = h("div", { class: "ed-layers" });
  const toolbar = h("div", { class: "ed-addbar" });
  el.append(toolbar, list);

  async function addImage() {
    const src = await openGallery({ kind: "image", toast });
    if (src) state.addLayer("image", await imageLayerOverrides(src));
  }

  function renderToolbar() {
    toolbar.replaceChildren(h("span", { class: "muted" }, "Agregar"), ...store.layerTypes.types.map((t) =>
      h("button", {
        class: "btn btn--small", type: "button", disabled: !state.design, title: `Agregar ${t.label.toLowerCase()}`,
        onclick: () => (t.key === "image" ? addImage() : state.addLayer(t.key)),
      }, `${GLYPHS[t.key] || "＋"} ${t.label}`)));
  }

  function startRename(row, layer) {
    const input = h("input", { class: "ed-layer__rename", type: "text", value: layer.name || "" });
    const done = (save) => { if (save && input.value.trim()) state.patchLayer(layer.id, { name: input.value.trim() }); renderList(); };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") done(true); if (e.key === "Escape") done(false); });
    input.addEventListener("blur", () => done(true));
    row.querySelector(".ed-layer__name").replaceWith(input);
    input.focus();
    input.select();
  }

  function renderList() {
    clear(list);
    const d = state.design;
    if (!d) return;
    if (!d.layers.length) list.append(h("p", { class: "muted ed-pad" }, "Sin capas. Agrega una forma, un texto o una imagen."));
    const last = d.layers.length - 1;
    // la lista se muestra de arriba (frente) hacia abajo (fondo): al revés que el arreglo
    [...d.layers].reverse().forEach((layer, shown) => {
      const arrayIndex = last - shown;
      const row = h("div", {
        class: `ed-layer${layer.id === state.selectedId ? " is-active" : ""}${layer.visible ? "" : " is-off"}`,
        draggable: true, dataset: { id: layer.id },
        onclick: () => state.select(layer.id),
        ondblclick: () => startRename(row, layer),
      },
      h("span", { class: "ed-layer__glyph" }, GLYPHS[layer.type] || "•"),
      h("span", { class: "ed-layer__name", title: "Doble clic para renombrar" }, layer.name || layer.type),
      iconButton(layer.locked ? "🔒" : "🔓", layer.locked ? "Desbloquear" : "Bloquear", (e) => { e.stopPropagation(); state.patchLayer(layer.id, { locked: !layer.locked }); }),
      iconButton(layer.visible ? "👁" : "🚫", layer.visible ? "Ocultar" : "Mostrar", (e) => { e.stopPropagation(); state.patchLayer(layer.id, { visible: !layer.visible }); }));

      row.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/layer", layer.id); e.dataTransfer.effectAllowed = "move"; });
      row.addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("text/layer")) { e.preventDefault(); row.classList.add("is-drop"); } });
      row.addEventListener("dragleave", () => row.classList.remove("is-drop"));
      row.addEventListener("drop", (e) => {
        e.preventDefault();
        const dragged = e.dataTransfer.getData("text/layer");
        const from = state.design.layers.findIndex((l) => l.id === dragged);
        // soltar sobre una fila = quedar justo encima de ella
        if (from >= 0 && dragged !== layer.id) state.moveLayer(dragged, from < arrayIndex ? arrayIndex : arrayIndex + 1);
      });
      list.append(row);
    });
  }

  const redraw = () => { renderToolbar(); renderList(); };
  state.on("open", redraw);
  state.on("selection", renderList);
  state.on("change", () => { if (!list.querySelector(".ed-layer__rename")) renderList(); });
  store.on("snapshot", redraw);
  redraw();
}
