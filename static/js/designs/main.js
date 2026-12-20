/** Arranque del editor de diseños (/admin/designs): conecta, monta los paneles y abre el diseño pedido en la URL. */
import { SocketClient } from "../core/ws-client.js";
import { Store } from "../core/store.js";
import { adminToken, TOKEN_KEY } from "../core/api.js";
import { loadModules } from "../core/modules.js";
import { createToaster } from "../core/toast.js";
import { createDialogs } from "../admin/dialogs.js";
import { EditorState } from "./editor-state.js";
import { Canvas } from "./canvas.js";
import { mountTopbar } from "./topbar.js";
import { mountLibrary } from "./library.js";
import { mountLayersPanel } from "./layers-panel.js";
import { mountInspector } from "./inspector.js";
import { mountTextEditing } from "./text-editing.js";
import { imageLayerOverrides, uploadImage } from "./image-tools.js";
import { openGallery } from "../admin/gallery.js";

const client = new SocketClient("/ws/admin", { token: adminToken() });
const store = new Store();
store.attach(client);
const toast = createToaster(document.getElementById("toasts"));
const dialogs = createDialogs();

async function send(type, payload = {}) {
  try { return await client.send(type, payload); }
  catch (err) { toast(err.message, "error"); return null; }
}

const fieldModules = await loadModules("admin/fields");
const editors = new Map(fieldModules.filter((m) => m.kind).map((m) => [m.kind, m]));
const ctx = { client, store, send, toast, dialogs, editors };

const state = new EditorState({ store, send });
const canvas = new Canvas(document.getElementById("canvas"), {
  state,
  async onFiles(files, point) {          // arrastrar imágenes desde el explorador al lienzo
    for (const file of files.filter((f) => f.type.startsWith("image/"))) {
      try {
        const overrides = await imageLayerOverrides(await uploadImage(file), file.name.replace(/\.[^.]+$/, ""));
        state.addLayer("image", { ...overrides, x: Math.round(point.x - overrides.width / 2), y: Math.round(point.y - overrides.height / 2) });
      } catch (err) { toast(`No se pudo subir ${file.name}: ${err.message}`, "error"); }
    }
  },
});

mountTopbar(document.getElementById("ed-top"), { state, canvas, send, dialogs });
mountLibrary(document.getElementById("ed-library"), { state, store, send, toast, dialogs });
mountLayersPanel(document.getElementById("ed-layers"), { state, store, toast });
const inspector = mountInspector(document.getElementById("ed-inspector"), { state, store, editors, ctx, dialogs });

mountTextEditing({ canvas, state });
canvas.on("edit-image", async (id) => {
  const src = await openGallery({ kind: "image", toast });
  if (src) state.patchLayer(id, { src });
});

// Al recibir el estado inicial se abre el diseño de la URL (?id=...) o, si no, el primero.
let opened = false;
store.on("snapshot", async () => {
  if (opened) return;
  opened = true;
  const wanted = new URLSearchParams(location.search).get("id");
  const first = store.designs.has(wanted) ? wanted : [...store.designs.keys()][0];
  if (first) await state.open(first);
});

window.addEventListener("beforeunload", () => { state.flush(); });
client.on("unauthorized", async () => {
  const token = await dialogs.prompt("Acceso de administrador", "", "Token de admin (ADMIN_TOKEN del archivo .env):");
  if (token) { localStorage.setItem(TOKEN_KEY, token); location.reload(); }
});
client.on("forbidden", () => toast("El servidor rechazó este origen: abre el editor desde la dirección del servidor.", "error"));
client.connect();
window.editor = { ...ctx, state, canvas };   // para depurar desde la consola del navegador
