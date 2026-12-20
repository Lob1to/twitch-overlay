import { h, clear } from "../core/dom.js";
import { createThumbnail } from "../design/thumbnail.js";
import { iconButton } from "../core/controls.js";
import { downloadDesign, importDesignFile } from "./transfer.js";

const FILE_ACCEPT = ".alertdesign,.zip,.json,application/zip,application/json";

/**
 * Panel «Diseños»: lista con miniaturas, crear desde una plantilla, importar (botón o arrastrando un archivo),
 * exportar, duplicar y eliminar.
 */
export function mountLibrary(el, { state, store, send, toast, dialogs }) {
  const list = h("div", { class: "ed-designs" });
  const picker = h("input", { type: "file", accept: FILE_ACCEPT, hidden: true, onchange: () => importFiles([...picker.files]) });
  const thumbs = new Map();   // id de diseño -> miniatura (se reutiliza para no redibujar todo)
  el.append(
    h("div", { class: "ed-addbar" },
      h("button", { class: "btn btn--small btn--primary", type: "button", onclick: openTemplates }, "＋ Nuevo diseño"),
      h("button", { class: "btn btn--small", type: "button", title: "Importar un diseño exportado (.alertdesign)", onclick: () => picker.click() }, "⬆ Importar")),
    list, picker);

  async function importFiles(files) {
    for (const file of files) {
      try {
        const design = await importDesignFile(file);
        toast(`Diseño «${design.name}» importado`, "ok");
        await state.open(design.id);
      } catch (err) { toast(`No se pudo importar ${file.name}: ${err.message}`, "error"); }
    }
    picker.value = "";
  }

  async function create(template, name) {
    const design = await send("design.create", { name, ...(template && { template }) });
    if (design) await state.open(design.id);
  }

  function openTemplates() {
    const dialog = h("dialog", { class: "ed-dialog" });
    const choose = (template, name) => { dialog.close(); create(template, name); };
    const card = (title, description, thumb, onclick) =>
      h("button", { class: "ed-template", type: "button", onclick }, thumb ?? h("div", { class: "thumb thumb--blank" }, "＋"), h("b", {}, title), h("small", {}, description));
    dialog.append(
      h("h2", {}, "Nuevo diseño"),
      h("p", { class: "muted" }, "Elige un punto de partida; después puedes cambiar absolutamente todo."),
      h("div", { class: "ed-templates" },
        card("En blanco", "Lienzo vacío para empezar de cero.", null, () => choose(null, "Diseño nuevo")),
        ...store.designTemplates.map((t) => card(t.label, t.description, createThumbnail(t.document, { width: 200, maxHeight: 110 }).el, () => choose(t.key, t.label)))),
      h("div", { class: "admin-dialog__actions" }, h("button", { class: "btn btn--ghost", type: "button", onclick: () => dialog.close() }, "Cancelar")));
    dialog.addEventListener("close", () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
  }

  async function remove(design) {
    if (!await dialogs.confirm("Eliminar diseño", `¿Eliminar «${design.name}»? Las alertas que lo usen volverán a la tarjeta clásica.`, { danger: true, confirmLabel: "Eliminar" })) return;
    await send("design.delete", { id: design.id });
  }

  async function exportDesign(design) {
    await state.flush();
    try { toast(`Exportado: ${await downloadDesign(design.id)}`, "ok"); }
    catch (err) { toast(`No se pudo exportar: ${err.message}`, "error"); }
  }

  function render() {
    clear(list);
    const designs = [...store.designs.values()];
    if (!designs.length) list.append(h("p", { class: "muted ed-pad" }, "Aún no hay diseños. Crea uno nuevo o importa un archivo."));
    for (const design of designs) {
      let thumb = thumbs.get(design.id);
      if (!thumb) { thumb = createThumbnail(design, { width: 84, maxHeight: 50 }); thumbs.set(design.id, thumb); }
      thumb.update(design);
      list.append(h("div", { class: `ed-design${design.id === state.design?.id ? " is-active" : ""}`, onclick: () => state.open(design.id) },
        h("div", { class: "ed-design__thumb" }, thumb.el),
        h("div", { class: "grow" }, h("div", { class: "ed-design__name" }, design.name), h("small", {}, `${design.width}×${design.height} · ${design.layers.length} capas`)),
        h("div", { class: "ed-design__actions" },
          iconButton("⧉", "Duplicar", (e) => { e.stopPropagation(); send("design.duplicate", { id: design.id }).then((d) => d && state.open(d.id)); }),
          iconButton("⬇", "Exportar (.alertdesign)", (e) => { e.stopPropagation(); exportDesign(design); }),
          iconButton("🗑", "Eliminar", (e) => { e.stopPropagation(); remove(design); }, "is-danger"))));
    }
  }

  // arrastrar un .alertdesign sobre la lista lo importa
  el.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); el.classList.add("is-dropping"); } });
  el.addEventListener("dragleave", () => el.classList.remove("is-dropping"));
  el.addEventListener("drop", (e) => { e.preventDefault(); el.classList.remove("is-dropping"); importFiles([...e.dataTransfer.files]); });

  ["snapshot", "design:created", "design:updated"].forEach((e) => store.on(e, render));
  store.on("design:deleted", (id) => { thumbs.delete(id); if (state.design?.id === id) state.close(); render(); });
  state.on("open", render);
  render();
}
