import { buildCard, applyCardStyle } from "../stage/card.js";
import { renderTemplate } from "../core/template.js";

const SAMPLE = { user: "UsuarioPrueba", amount: 100, message: "¡Hola!", kind: "cheer" };
const OUT_MS = 450;

/** Widget "Alerta": cola de alertas; muestra una a la vez durante `duration_ms`. */
export default {
  type: "alert",

  actions: [
    { label: "▶ Probar alerta", run: ({ send }, widget) => send("alert.test", { id: widget.id }) },
  ],

  create({ widget, bus, mode }) {
    let cfg = widget.config;
    const id = widget.id;
    const card = buildCard();
    const queue = [];
    let playing = false;
    let timer = 0;

    const setAnim = (name) => {
      card.el.className = card.el.className.replace(/\banim-\S+/g, "").trim();
      if (name) card.el.classList.add(`anim-${cfg.animation}-${name}`);
    };

    function fill(title, text) {
      applyCardStyle(card, cfg);
      card.label.textContent = title;
      card.text.textContent = text;
      card.fill.style.setProperty("--p", "0%");
    }

    function idle() {
      setAnim(null);
      card.el.classList.remove("is-hidden", "is-ghost");
      if (mode === "admin") {   // en el editor se ve una muestra tenue para poder moverla
        fill(renderTemplate(cfg.title_template, SAMPLE), renderTemplate(cfg.message_template, SAMPLE));
        card.el.classList.add("is-ghost");
      } else {
        card.el.classList.add("is-hidden");
      }
    }

    function playNext() {
      const alert = queue.shift();
      if (!alert) { playing = false; idle(); return; }
      playing = true;
      card.el.classList.remove("is-hidden", "is-ghost");
      fill(alert.title, alert.text);
      setAnim("in");
      if (mode === "overlay" && cfg.sound) {
        const audio = new Audio(cfg.sound);
        audio.volume = Math.max(0, Math.min(1, Number(cfg.volume)));
        audio.play().catch(() => { /* el navegador puede bloquear audio sin interacción */ });
      }
      timer = setTimeout(() => {
        setAnim("out");
        timer = setTimeout(playNext, OUT_MS);
      }, Math.max(1000, Number(cfg.duration_ms)));
    }

    const off = bus.on("alert.play", (alert) => {
      if (alert.widget_id !== id) return;
      queue.push(alert);
      if (!playing) playNext();
    });
    idle();

    return {
      el: card.el,
      update(w) { cfg = w.config; if (!playing) idle(); else applyCardStyle(card, cfg); },
      destroy() { off(); clearTimeout(timer); },
    };
  },
};
