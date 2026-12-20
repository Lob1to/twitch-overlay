import { buildCard, applyCardStyle } from "../stage/card.js";
import { renderTemplate } from "../core/template.js";
import { SAMPLE_VARS } from "../design/sample-vars.js";

/**
 * «Presentador» de la tarjeta clásica (título + píldora + icono).
 * Contrato común con el de diseños: { el, apply, idle, show, animate, timing, destroy } (ver widgets/alert.js).
 */
export function createClassicPresenter({ mode }) {
  const card = buildCard();
  let cfg = null;

  const setAnim = (phase) => {
    card.el.className = card.el.className.replace(/\banim-\S+/g, "").trim();
    if (phase) card.el.classList.add(`anim-${cfg.animation}-${phase}`);
  };

  function fill(title, text) {
    applyCardStyle(card, cfg);
    card.label.textContent = title;
    card.text.textContent = text;
    card.fill.style.setProperty("--p", "0%");
  }

  return {
    el: card.el,
    apply(nextCfg) { cfg = nextCfg; applyCardStyle(card, cfg); },
    idle() {
      setAnim(null);
      card.el.classList.remove("is-hidden", "is-ghost");
      if (mode === "admin") {   // en el escenario se ve una muestra tenue para poder moverla
        fill(renderTemplate(cfg.title_template, SAMPLE_VARS), renderTemplate(cfg.message_template, SAMPLE_VARS));
        card.el.classList.add("is-ghost");
      } else {
        card.el.classList.add("is-hidden");
      }
    },
    show(alert) {
      card.el.classList.remove("is-hidden", "is-ghost");
      fill(alert.title, alert.text);
    },
    animate: setAnim,
    timing: () => ({ duration: cfg.duration_ms, sound: cfg.sound, volume: cfg.volume }),
    destroy() {},
  };
}
