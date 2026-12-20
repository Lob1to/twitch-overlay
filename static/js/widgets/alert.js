import { h } from "../core/dom.js";
import { createClassicPresenter } from "./_classic_presenter.js";
import { createDesignPresenter } from "./_design_presenter.js";

const OUT_MS = 450;
const MIN_DURATION_MS = 1000;

/**
 * Widget "Alerta": cola de alertas; muestra una a la vez durante el tiempo que indique su «presentador».
 *   - con `design_id` → el diseño del editor (diseño propio: tamaño, animación, sonido y duración van en él)
 *   - sin `design_id` → la tarjeta clásica configurada en el propio widget
 */
export default {
  type: "alert",

  actions: [
    { label: "▶ Probar alerta", run: ({ send }, widget) => send("alert.test", { id: widget.id }) },
  ],

  create({ widget, store, bus, mode }) {
    let cfg = widget.config;
    const id = widget.id;
    const root = h("div", { class: "sk-alert" });
    const queue = [];
    let playing = false;
    let timer = 0;
    let presenter = null;
    let presenterKind = "";

    /** Elige (o cambia) el presentador según haya o no un diseño válido elegido. */
    function choosePresenter() {
      const design = cfg.design_id ? store.designs.get(cfg.design_id) : null;
      const kind = design ? "design" : "classic";
      if (kind !== presenterKind) {
        presenter?.destroy();
        presenter = kind === "design" ? createDesignPresenter({ mode }) : createClassicPresenter({ mode });
        presenterKind = kind;
        root.replaceChildren(presenter.el);
      }
      presenter.apply(cfg, design);
    }

    function playSound({ sound, volume }) {
      if (mode !== "overlay" || !sound) return;
      const audio = new Audio(sound);
      audio.volume = Math.max(0, Math.min(1, Number(volume)));
      audio.play().catch(() => { /* el navegador puede bloquear audio sin interacción */ });
    }

    function playNext() {
      const alert = queue.shift();
      if (!alert) { playing = false; presenter.idle(); return; }
      playing = true;
      presenter.show(alert);
      presenter.animate("in");
      const timing = presenter.timing();
      playSound(timing);
      timer = setTimeout(() => {
        presenter.animate("out");
        timer = setTimeout(playNext, OUT_MS);
      }, Math.max(MIN_DURATION_MS, Number(timing.duration)));
    }

    const offAlert = bus.on("alert.play", (alert) => {
      if (alert.widget_id !== id) return;
      queue.push(alert);
      if (!playing) playNext();
    });
    // Si el diseño elegido se edita (o se borra) mientras el overlay está abierto, se redibuja en vivo.
    const offDesigns = ["design:created", "design:updated", "design:deleted", "snapshot"].map((event) => store.on(event, () => {
      choosePresenter();
      if (!playing) presenter.idle();
    }));

    choosePresenter();
    presenter.idle();

    return {
      el: root,
      update(w) { cfg = w.config; choosePresenter(); if (!playing) presenter.idle(); },
      destroy() { offAlert(); offDesigns.forEach((off) => off()); presenter.destroy(); clearTimeout(timer); },
    };
  },
};
