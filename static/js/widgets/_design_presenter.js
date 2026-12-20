import { createDesignView } from "../design/design-view.js";
import { SAMPLE_VARS } from "../design/sample-vars.js";

/** «Presentador» de una alerta con un diseño del editor. Mismo contrato que `_classic_presenter.js`. */
export function createDesignPresenter({ mode }) {
  const view = createDesignView({ mode });
  let design = null;
  let vars = SAMPLE_VARS;

  const redraw = () => view.render(design, vars);

  return {
    el: view.el,
    /** Se llama al crear y cada vez que cambia la configuración del widget o el diseño elegido. */
    apply(_cfg, nextDesign) { design = nextDesign; redraw(); },
    idle() {
      vars = SAMPLE_VARS;
      redraw();
      view.animate(null);
      view.el.classList.remove("is-hidden", "is-ghost");
      view.el.classList.add(mode === "admin" ? "is-ghost" : "is-hidden");
    },
    show(alert) {
      vars = { ...SAMPLE_VARS, ...alert.variables };
      redraw();
      view.el.classList.remove("is-hidden", "is-ghost");
    },
    animate: view.animate,
    timing: () => ({ duration: design.duration_ms, sound: design.sound, volume: design.volume }),
    destroy() {},
  };
}
