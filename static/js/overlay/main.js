import { Emitter } from "../core/emitter.js";
import { SocketClient } from "../core/ws-client.js";
import { Store } from "../core/store.js";
import { Stage } from "../stage/stage.js";
import { loadWidgetRegistry } from "../stage/registry.js";

const params = new URLSearchParams(location.search);
const client = new SocketClient("/ws/overlay", { key: params.get("key") });
const store = new Store();
const bus = new Emitter();
store.attach(client);
client.on("alert.play", (alert) => bus.emit("alert.play", alert));

const registry = await loadWidgetRegistry();
// El lienzo 1920x1080 ocupa toda la fuente de navegador; con OBS en 16:9 coincide
// píxel a píxel con el lienzo del editor. Si la fuente tiene otra proporción se adapta.
new Stage(document.getElementById("viewport"), { store, bus, registry, mode: "overlay", fit: "stretch" });

if (params.has("debug")) {
  const dot = document.getElementById("debug-dot");
  dot.hidden = false;
  client.on("open", () => dot.classList.add("on"));
  client.on("close", () => dot.classList.remove("on"));
}
if (params.has("bg")) document.body.style.background = params.get("bg") || "#2a6b6b";

client.on("unauthorized", () => console.error("[overlay] clave inválida: revisa ?key= en la URL"));
client.connect();
