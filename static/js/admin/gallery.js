import { h, clear } from "../core/dom.js";
import { api } from "../core/api.js";

/** Diálogo para elegir (o subir) una imagen o un audio. Devuelve la URL elegida o null. */
export function openGallery({ kind = "image", toast = () => {} } = {}) {
  return new Promise((resolve) => {
    const grid = h("div", { class: "gallery__grid" });
    const dialog = h("dialog", { class: "gallery" });
    let result = null;

    const finish = (url) => { result = url; dialog.close(); };

    function tile(item) {
      const preview = item.kind === "image"
        ? h("img", { src: item.url, alt: item.name })
        : h("span", { class: "gallery__note" }, "♪");
      return h("button", { class: "gallery__tile", type: "button", title: item.name, onclick: () => finish(item.url) },
        preview, h("small", {}, item.name));
    }

    async function load() {
      clear(grid).append(h("p", { class: "muted" }, "Cargando…"));
      try {
        const data = await api("/api/assets");
        const items = [...data.builtin, ...data.uploads].filter((i) => i.kind === kind);
        clear(grid);
        if (!items.length) grid.append(h("p", { class: "muted" }, "Aún no hay archivos. Sube uno."));
        items.forEach((i) => grid.append(tile(i)));
      } catch (err) { toast(err.message, "error"); }
    }

    const accept = kind === "audio" ? "audio/*" : "image/*";
    const input = h("input", {
      type: "file", accept, hidden: true,
      onchange: async () => {
        const file = input.files[0];
        if (!file) return;
        const body = new FormData();
        body.append("file", file);
        try { finish((await api("/api/uploads", { method: "POST", body })).url); }
        catch (err) { toast(err.message, "error"); }
      },
    });

    dialog.append(
      h("div", { class: "gallery__head" },
        h("strong", {}, kind === "audio" ? "Elegir sonido" : "Elegir imagen"),
        h("div", {},
          h("button", { class: "btn", type: "button", onclick: () => input.click() }, "⬆ Subir archivo"),
          h("button", { class: "btn btn--ghost", type: "button", onclick: () => finish(null) }, "Cerrar"))),
      grid, input,
    );
    dialog.addEventListener("close", () => { dialog.remove(); resolve(result); });
    document.body.append(dialog);
    dialog.showModal();
    load();
  });
}
