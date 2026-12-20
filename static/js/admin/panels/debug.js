import { h } from "../../core/dom.js";

const MAX = 200;

export default {
  id: "debug", title: "Registro de eventos (depuración)", slot: "bottom", order: 0,
  mount(el, { client, store }) {
    const section = el.closest(".panel");
    const header = section.querySelector("header");
    const filter = h("input", { type: "text", placeholder: "filtrar…", style: { width: "150px", padding: "2px 8px" } });
    let paused = false;
    const pause = h("button", { class: "btn btn--small", type: "button", onclick: () => { paused = !paused; pause.textContent = paused ? "▶ Reanudar" : "⏸ Pausar"; } }, "⏸ Pausar");
    const clearBtn = h("button", { class: "btn btn--small", type: "button", onclick: () => { entries.length = 0; render(); } }, "Limpiar");
    const controls = h("div", { class: "row", hidden: true }, filter, pause, clearBtn);
    const toggle = h("button", { class: "btn btn--small", type: "button", "aria-expanded": "false", onclick: () => {
      const visible = log.hidden;
      log.hidden = !visible;
      controls.hidden = !visible;
      toggle.textContent = visible ? "Ocultar registro" : "Mostrar registro";
      toggle.setAttribute("aria-expanded", String(visible));
      if (visible) render();
    } }, "Mostrar registro");
    header.append(h("div", { class: "row" }, toggle, controls));

    const log = h("div", { class: "log", hidden: true });
    el.append(log);
    const entries = [];   // más nuevo primero

    function render() {
      const q = filter.value.trim().toLowerCase();
      const shown = entries.filter((e) => !q || `${e.name} ${JSON.stringify(e.data)}`.toLowerCase().includes(q));
      log.replaceChildren(...shown.map((e) => h("div", { class: "log__line" },
        h("span", {}, e.at.slice(11, 23)), h("b", {}, e.name),
        h("i", { title: JSON.stringify(e.data, null, 1) }, Object.entries(e.data).map(([k, v]) => `${k}=${v}`).join("  ")))));
    }
    const push = (entry) => { if (paused) return; entries.unshift(entry); entries.length = Math.min(entries.length, MAX); render(); };

    filter.addEventListener("input", render);
    client.on("debug.event", push);
    store.on("snapshot", () => {
      entries.length = 0;
      entries.push(...(store.snapshot.event_log || []).slice().reverse());
      render();
    });
  },
};
