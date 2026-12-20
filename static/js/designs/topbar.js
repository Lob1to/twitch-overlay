import { h } from "../core/dom.js";
import { SAMPLE_VARS } from "../design/sample-vars.js";
import { iconButton } from "../core/controls.js";

const STATUS = { saved: ["ok", "Guardado"], saving: ["warn", "Guardando…"], error: ["bad", "Error al guardar"] };
const BACKGROUNDS = [["teal", "Verde (como el escenario)"], ["dark", "Oscuro"], ["light", "Claro"], ["checker", "Transparente"]];

/** Reproduce el diseño como lo hará el overlay: animación de entrada, sonido, permanencia y salida. */
function createPreviewPlayer(canvas, state) {
  let timers = [];
  let audio = null;
  return function play() {
    const d = state.design;
    if (!d) return;
    timers.forEach(clearTimeout);
    audio?.pause();
    canvas.view.animate("in");
    if (d.sound) {
      audio = new Audio(d.sound);
      audio.volume = Math.max(0, Math.min(1, d.volume));
      audio.play().catch(() => {});
    }
    timers = [
      setTimeout(() => canvas.view.animate("out"), d.duration_ms),
      setTimeout(() => canvas.view.animate(null), d.duration_ms + 500),
    ];
  };
}

export function mountTopbar(el, { state, canvas, send, dialogs }) {
  const name = h("input", { class: "ed-name", type: "text", placeholder: "Nombre del diseño", "aria-label": "Nombre del diseño", disabled: true });
  name.addEventListener("input", () => name.value.trim() && state.patchSettings({ name: name.value.trim() }, "design-name"));

  const status = h("span", { class: "chip" });
  const undo = iconButton("↶", "Deshacer (Ctrl+Z)", () => state.undo());
  const redo = iconButton("↷", "Rehacer (Ctrl+Y)", () => state.redo());
  const zoomLabel = h("button", { class: "btn btn--small", type: "button", title: "Ajustar a la pantalla (Ctrl+0)", onclick: () => canvas.fit() }, "100%");
  const bg = h("select", { class: "ed-bg", title: "Fondo de la vista previa", onchange: () => canvas.area.dataset.bg = bg.value },
    BACKGROUNDS.map(([v, label]) => h("option", { value: v }, label)));
  canvas.area.dataset.bg = "teal";

  // valores de prueba de las variables para ver el diseño con texto real
  const vars = { ...SAMPLE_VARS };
  const varInput = (key, label, width) => {
    const input = h("input", { type: "text", value: vars[key], title: `Valor de {${key}} en la vista previa`, "aria-label": label, style: { width } });
    input.addEventListener("input", () => { vars[key] = key === "amount" && input.value !== "" && !Number.isNaN(Number(input.value)) ? Number(input.value) : input.value; canvas.setVars({ ...vars }); });
    return h("label", { class: "ed-var" }, `{${key}}`, input);
  };

  const play = createPreviewPlayer(canvas, state);
  const paint = () => {
    const d = state.design;
    name.disabled = !d;
    if (d && document.activeElement !== name) name.value = d.name;
    undo.disabled = !state.canUndo;
    redo.disabled = !state.canRedo;
    const [tone, label] = STATUS[state.status];
    status.replaceChildren(h("span", { class: `dot dot--${tone}` }), label);
    status.hidden = !d;
  };

  el.append(
    h("a", { class: "brand", href: "/admin", title: "Volver al escenario" }, "Overlay ", h("b", {}, "Studio")),
    h("a", { class: "btn btn--small", href: "/admin" }, "← Escenario"),
    h("span", { class: "ed-sep" }), name, status, undo, redo,
    h("span", { class: "spacer" }),
    varInput("user", "Valor de prueba de usuario", "110px"), varInput("amount", "Valor de prueba de cantidad", "56px"), varInput("message", "Valor de prueba del mensaje", "150px"),
    h("button", { class: "btn btn--small btn--primary", type: "button", title: "Ver la animación y oír el sonido", onclick: play }, "▶ Probar"),
    h("span", { class: "ed-sep" }),
    iconButton("−", "Alejar", () => canvas.setZoom(canvas.zoom / 1.25)), zoomLabel, iconButton("+", "Acercar", () => canvas.setZoom(canvas.zoom * 1.25)),
    bg);

  canvas.on("zoom", (z) => { zoomLabel.textContent = `${Math.round(z * 100)}%`; });
  ["open", "change", "status"].forEach((e) => state.on(e, paint));
  canvas.setVars({ ...vars });
  paint();
}
