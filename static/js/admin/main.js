/** Arranque del panel admin: conecta, carga módulos (widgets, editores de campo, paneles) y los monta. */
import { Emitter } from "../core/emitter.js";
import { SocketClient } from "../core/ws-client.js";
import { Store } from "../core/store.js";
import { adminToken, TOKEN_KEY } from "../core/api.js";
import { loadModules } from "../core/modules.js";
import { createToaster } from "../core/toast.js";
import { h } from "../core/dom.js";
import { Stage } from "../stage/stage.js";
import { loadWidgetRegistry } from "../stage/registry.js";
import { attachStageEditor } from "./stage-editor.js";
import { createDialogs } from "./dialogs.js";

const client = new SocketClient("/ws/admin", { token: adminToken() });
const store = new Store();
const bus = new Emitter();
store.attach(client);
client.on("alert.play", (alert) => bus.emit("alert.play", alert));

const toast = createToaster(document.getElementById("toasts"));
const dialogs = createDialogs();

/** Envía un comando; si falla avisa con un aviso y devuelve null (nunca lanza). */
async function send(type, payload = {}) {
  try { return await client.send(type, payload); }
  catch (err) { toast(err.message, "error"); return null; }
}

const [registry, fieldModules, panelModules] = await Promise.all([
  loadWidgetRegistry(), loadModules("admin/fields"), loadModules("admin/panels"),
]);
const editors = new Map(fieldModules.filter((m) => m.kind).map((m) => [m.kind, m]));

const stage = new Stage(document.getElementById("viewport"), { store, bus, registry, mode: "admin" });
const ctx = { client, store, bus, stage, registry, editors, send, toast, dialogs };
attachStageEditor(ctx, document.getElementById("viewport"));

// ---- paneles: cada módulo declara { id, title, slot, order, mount(el, ctx) } ----
const slots = { top: "slot-top", left: "slot-left", right: "slot-right", bottom: "slot-bottom" };
for (const panel of panelModules.sort((a, b) => (a.order ?? 50) - (b.order ?? 50))) {
  const target = document.getElementById(slots[panel.slot]);
  if (!target) { console.warn(`[admin] panel "${panel.id}" con slot desconocido: ${panel.slot}`); continue; }
  const body = h("div", { class: panel.slot === "top" ? "row" : "panel__body" });
  if (panel.slot === "top") target.append(body);
  else target.append(h("section", { class: "panel", dataset: { panel: panel.id } }, h("header", {}, h("h3", {}, panel.title || panel.id), panel.headerExtra?.(ctx)), body));
  try { panel.mount(body, ctx); } catch (err) { console.error(`[admin] panel "${panel.id}"`, err); body.textContent = "⚠ error al cargar este panel"; }
}

client.on("unauthorized", async () => {
  const token = await dialogs.prompt("Acceso de administrador", "", "Token de admin (ADMIN_TOKEN del archivo .env):");
  if (token) { localStorage.setItem(TOKEN_KEY, token); location.reload(); }
  else toast("Falta el token de admin. Recarga la página para volver a intentarlo.", "error");
});
client.on("forbidden", () => toast(
  "El servidor rechazó este origen. Abre el panel desde la misma dirección que el servidor "
  + "(o agrega esta dirección a ALLOWED_ORIGINS en .env).", "error"));
client.connect();
window.studio = ctx;   // para depurar desde la consola del navegador
