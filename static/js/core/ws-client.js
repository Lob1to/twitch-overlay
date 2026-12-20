import { Emitter } from "./emitter.js";

/**
 * Cliente WebSocket con reconexión. Emite un evento por cada `type` recibido, más:
 *   "open", "close", "*" (todos los mensajes), y dos que detienen los reintentos:
 *   "unauthorized" (token/clave incorrectos, código 4401) y "forbidden" (origen no permitido, código 4403).
 * `send(type, payload)` devuelve una promesa que se resuelve con el `ack` del servidor.
 */
export class SocketClient extends Emitter {
  constructor(path, params = {}) {
    super();
    this.path = path;
    this.params = params;
    this.ws = null;
    this.pending = new Map();
    this.nextId = 1;
    this.retry = 0;
    this.stopped = false;
  }

  get url() {
    const qs = new URLSearchParams(Object.entries(this.params).filter(([, v]) => v)).toString();
    const scheme = location.protocol === "https:" ? "wss" : "ws";
    return `${scheme}://${location.host}${this.path}${qs ? `?${qs}` : ""}`;
  }

  connect() {
    this.stopped = false;
    const ws = new WebSocket(this.url);
    this.ws = ws;
    ws.onopen = () => { this.retry = 0; this.emit("open"); };
    ws.onmessage = (ev) => this.#handle(ev.data);
    ws.onclose = (ev) => {
      this.#rejectAll(new Error("Conexión cerrada"));
      this.emit("close", ev.code);
      if (ev.code === 4401) { this.stopped = true; this.emit("unauthorized"); return; }
      if (ev.code === 4403) { this.stopped = true; this.emit("forbidden"); return; }
      if (!this.stopped) setTimeout(() => this.connect(), Math.min(5000, 400 * 2 ** this.retry++));
    };
    ws.onerror = () => ws.close();
  }

  send(type, payload = {}) {
    return new Promise((resolve, reject) => {
      if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return reject(new Error("Sin conexión con el servidor"));
      const id = String(this.nextId++);
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ type, payload, id }));
    });
  }

  /** Envío sin esperar respuesta (arrastres: no queremos acumular promesas). */
  fire(type, payload = {}) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify({ type, payload }));
  }

  #handle(raw) {
    let msg;
    try { msg = JSON.parse(raw); } catch { return console.warn("[ws] mensaje no válido", raw); }
    const waiting = msg.id != null ? this.pending.get(msg.id) : null;
    if (waiting && (msg.type === "ack" || msg.type === "error")) {
      this.pending.delete(msg.id);
      if (msg.type === "ack") waiting.resolve(msg.payload);
      else waiting.reject(new Error(msg.payload?.message || "Error"));
      return;
    }
    this.emit(msg.type, msg.payload);
    this.emit("*", msg);
  }

  #rejectAll(err) {
    this.pending.forEach((p) => p.reject(err));
    this.pending.clear();
  }
}
