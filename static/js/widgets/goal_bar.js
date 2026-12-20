import { buildCard, applyCardStyle } from "../stage/card.js";
import { tween } from "../core/tween.js";
import { renderTemplate } from "../core/template.js";

/** Widget "Meta": muestra el progreso de una meta y lo anima cuando cambia. */
export default {
  type: "goal_bar",

  create({ widget, store }) {
    let cfg = widget.config;
    const card = buildCard();
    let shown = null;       // valor mostrado ahora (puede ir a mitad de animación)
    let cancel = () => {};

    const fmt = (n) => Number(n).toLocaleString("es");
    const percent = (g, value) => (g.target ? Math.min(100, (value / g.target) * 100) : 0);

    function paint(goal, value) {
      const done = value >= goal.target;
      card.el.classList.toggle("is-complete", done);   // brillo suave al llegar al objetivo
      card.text.textContent = done && cfg.complete_text
        ? cfg.complete_text
        : renderTemplate(cfg.counter_template, {
          current: fmt(value), target: fmt(goal.target), percent: Math.round((value / goal.target) * 100) || 0,
        });
      card.fill.style.setProperty("--p", `${cfg.show_progress ? percent(goal, value) : 0}%`);
    }

    function render({ animate }) {
      applyCardStyle(card, cfg);
      card.label.textContent = cfg.title;
      const goal = store.goals.get(cfg.goal_id);
      cancel();
      if (!goal) {
        shown = null;
        card.el.classList.remove("is-complete");
        card.text.textContent = cfg.goal_id ? "Meta no encontrada" : "Elige una meta";
        card.fill.style.setProperty("--p", "0%");
        return;
      }
      if (shown === null || !animate || shown === goal.current) {
        shown = goal.current;
        paint(goal, shown);
        return;
      }
      card.pill.classList.remove("sk-bump"); void card.pill.offsetWidth; card.pill.classList.add("sk-bump");
      card.icon.classList.remove("sk-bump"); void card.icon.offsetWidth; card.icon.classList.add("sk-bump");
      const from = shown;
      cancel = tween(from, goal.current, 900, (v) => { shown = v; paint(goal, v); });
    }

    const refresh = (goal) => { if (!goal || goal.id === cfg.goal_id) render({ animate: true }); };
    const offs = [
      store.on("goal:updated", refresh),
      store.on("goal:created", refresh),
      store.on("goal:deleted", () => render({ animate: false })),
      store.on("snapshot", () => render({ animate: false })),
    ];
    render({ animate: false });

    return {
      el: card.el,
      update(w) { cfg = w.config; render({ animate: false }); },
      destroy() { cancel(); offs.forEach((off) => off()); },
    };
  },
};
