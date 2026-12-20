import { h } from "../../core/dom.js";
import { adminToken } from "../../core/api.js";

const LABELS = {
  not_configured: ["warn", "Twitch sin configurar"],
  disconnected: ["warn", "Twitch sin conectar"],
  connecting: ["warn", "Conectando con Twitch…"],
  connected: ["ok", "Twitch conectado"],
  reconnecting: ["warn", "Reconectando con Twitch…"],
  error: ["bad", "Twitch: requiere atención"],
};

export default {
  id: "topbar", slot: "top", order: 0,
  mount(el, { client, store, send, toast, dialogs }) {
    const conn = h("span", { class: "chip" });
    const twitch = h("span", { class: "chip" });
    const actions = h("span", { class: "row" });

    const paintConn = (open) => {
      conn.replaceChildren(h("span", { class: `dot ${open ? "dot--ok" : "dot--bad"}` }), open ? "En vivo" : "Sin conexión");
    };
    function paintTwitch(s) {
      if (!s) return;
      const [tone, label] = LABELS[s.state] || ["warn", s.state];
      const detail = s.state === "connected" ? ` · ${s.login}` : "";
      const problems = Object.entries(s.failed || {}).map(([k, v]) => `${k}: ${v}`);
      twitch.replaceChildren(h("span", { class: `dot dot--${tone}` }), label + detail);
      twitch.title = [s.error, ...problems].filter(Boolean).join("\n");
      const token = adminToken();
      const loginUrl = `/auth/twitch/login${token ? `?token=${encodeURIComponent(token)}` : ""}`;
      actions.replaceChildren(
        s.configured
          ? h("a", { class: "btn btn--small btn--primary", href: loginUrl }, s.login ? "Cambiar cuenta" : "Conectar Twitch")
          : h("span", { class: "muted" }, "Falta TWITCH_CLIENT_ID/SECRET en .env"),
        s.login && h("button", { class: "btn btn--small", type: "button", onclick: () => send("twitch.reconnect") }, "Reconectar"),
        s.login && h("button", {
          class: "btn btn--small btn--danger", type: "button", onclick: async () => {
            if (await dialogs.confirm("Desconectar Twitch", "Se olvidará la cuenta conectada.", { danger: true, confirmLabel: "Desconectar" })) await send("twitch.disconnect");
          }
        }, "Desconectar"),
      );
    }

    const copyOverlay = async () => {
      const key = store.meta.overlay_key;
      const url = `${location.origin}/overlay${key ? `?key=${encodeURIComponent(key)}` : ""}`;
      try { await navigator.clipboard.writeText(url); toast("URL del overlay copiada", "ok"); }
      catch { await dialogs.prompt("URL del overlay", url, "Copia esta dirección para usarla en OBS."); }
    };

    el.append(
      h("span", { class: "brand" }, "Overlay ", h("b", {}, "Studio")),
      conn, twitch, actions, h("span", { class: "spacer" }),
      h("a", { class: "btn btn--small", href: "/admin/designs", title: "Crear y editar los diseños de las alertas" }, "🎨 Editor de diseños"),
      h("a", { class: "btn btn--small", href: "/overlay?bg=%232a6b6b&debug", target: "_blank" }, "Abrir overlay ↗"),
      h("button", { class: "btn btn--small btn--primary", type: "button", onclick: copyOverlay, title: "Pégala en OBS como «Fuente de navegador» de 1920×1080" }, "Copiar URL para OBS"),
    );
    paintConn(false);
    client.on("open", () => paintConn(true));
    client.on("close", () => paintConn(false));
    client.on("state.snapshot", (p) => paintTwitch(p.twitch));
    client.on("twitch.status", paintTwitch);
  },
};
