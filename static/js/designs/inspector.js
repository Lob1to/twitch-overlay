import { h, clear } from "../core/dom.js";
import { iconButton, numberBox, section } from "../core/controls.js";

// Estas claves las edita el bloque «Posición y tamaño» (no el formulario genérico).
const GEOMETRY = new Set(["x", "y", "width", "height", "rotation"]);
const HANDLED = new Set([...GEOMETRY, "name", "visible", "locked"]);
const CANVAS_PRESETS = [
  ["Compacta", 480, 160], ["Estándar", 720, 240], ["Grande", 960, 320], ["Pantalla completa", 1920, 1080],
];
const ALIGNMENTS = [
  ["⇤", "Alinear a la izquierda", (l, d) => ({ x: 0 })], ["⇹", "Centrar horizontalmente", (l, d) => ({ x: Math.round((d.width - l.width) / 2) })],
  ["⇥", "Alinear a la derecha", (l, d) => ({ x: d.width - l.width })], ["⤒", "Alinear arriba", (l, d) => ({ y: 0 })],
  ["⇳", "Centrar verticalmente", (l, d) => ({ y: Math.round((d.height - l.height) / 2) })], ["⤓", "Alinear abajo", (l, d) => ({ y: d.height - l.height })],
];

/** Panel derecho: propiedades de la capa seleccionada o, sin selección, ajustes del diseño (lienzo, animación, sonido). */
export function mountInspector(el, { state, store, editors, ctx, dialogs }) {
  let form = null;   // { kind, id, sync() }

  /** Fila de un campo genérico con el editor que le toca (color, texto, imagen, sonido...). */
  function fieldRow(spec, value, onChange, controls) {
    const module = editors.get(spec.kind);
    if (!module) return null;
    const editor = module.render({ spec, value, ctx, onChange });
    const row = h("div", { class: `field${module.inline ? " field--inline" : ""}`, dataset: { key: spec.key } },
      h("label", {}, spec.label), editor.el, spec.help && h("span", { class: "help" }, spec.help));
    controls.push({ spec, row, editor });
    return row;
  }

  /** Reparte los campos en secciones por grupo, en el orden en que los declara el backend. */
  function groupedFields(specs, source, onChange, controls) {
    const groups = new Map();
    for (const spec of specs) {
      const row = fieldRow(spec, source[spec.key], (v) => onChange(spec.key, v), controls);
      if (!row) continue;
      if (!groups.has(spec.group)) groups.set(spec.group, []);
      groups.get(spec.group).push(row);
    }
    return [...groups].map(([title, rows], i) => section(title, rows, { open: i < 4 }));
  }

  /** Muestra/oculta los campos condicionales y sincroniza valores sin pisar lo que se esté escribiendo. */
  function syncControls(controls, source) {
    for (const { spec, row, editor } of controls) {
      row.hidden = !!spec.when && source[spec.when.key] !== spec.when.value;
      if (!row.contains(document.activeElement)) editor.set?.(source[spec.key]);
    }
  }

  // ---------------------------------------------------------------- ajustes del diseño
  function buildDesign(design) {
    const controls = [];
    const onChange = (key, value) => state.patchSettings({ [key]: value }, `setting-${key}`);
    const presets = h("div", { class: "ed-chips" }, CANVAS_PRESETS.map(([label, w, hh]) =>
      h("button", { class: "btn btn--small", type: "button", title: `${w} × ${hh}`, onclick: () => state.patchSettings({ width: w, height: hh }) }, label)));
    const root = h("div", {},
      h("div", { class: "ed-title" }, "Diseño", h("small", {}, "Nada seleccionado: aquí van los ajustes generales")),
      section("Tamaño predefinido", presets),
      ...groupedFields(store.layerTypes.settings, design, onChange, controls));
    return { root, sync: () => syncControls(controls, state.design) };
  }

  // ---------------------------------------------------------------- capa seleccionada
  function geometryBlock(layer) {
    const id = layer.id;
    const patch = (p) => state.patchLayer(id, p, `geo-${id}-${Object.keys(p).join()}`);
    let ratioLocked = false;
    const boxes = {
      x: numberBox({ label: "X", value: layer.x, min: -2000, max: 4000, onChange: (v) => patch({ x: v }) }),
      y: numberBox({ label: "Y", value: layer.y, min: -2000, max: 4000, onChange: (v) => patch({ y: v }) }),
      rotation: numberBox({ label: "∠", value: layer.rotation, min: -360, max: 360, suffix: "°", onChange: (v) => patch({ rotation: v }) }),
      width: numberBox({ label: "An", value: layer.width, min: 1, max: 4000, onChange: (v) => {
        const l = state.layerById(id);
        patch(ratioLocked ? { width: v, height: Math.max(1, Math.round(v * l.height / l.width)) } : { width: v });
      } }),
      height: numberBox({ label: "Al", value: layer.height, min: 1, max: 4000, onChange: (v) => {
        const l = state.layerById(id);
        patch(ratioLocked ? { height: v, width: Math.max(1, Math.round(v * l.width / l.height)) } : { height: v });
      } }),
    };
    const lock = iconButton("🔗", "Mantener proporción al cambiar el tamaño", () => {
      ratioLocked = !ratioLocked;
      lock.classList.toggle("is-on", ratioLocked);
    });
    const align = h("div", { class: "ed-align" }, ALIGNMENTS.map(([glyph, title, compute]) =>
      iconButton(glyph, title, () => patch(compute(state.layerById(id), state.design)))));
    const root = section("Posición y tamaño", [
      h("div", { class: "ed-grid2" }, boxes.x.el, boxes.y.el),
      h("div", { class: "ed-grid2 ed-grid2--link" }, boxes.width.el, boxes.height.el, lock),
      h("div", { class: "ed-grid2" }, boxes.rotation.el, h("span")),
      align,
    ]);
    return { root, sync: (l) => Object.entries(boxes).forEach(([key, box]) => box.set(l[key])) };
  }

  function buildLayer(layer) {
    const id = layer.id;
    const spec = store.layerTypes.types.find((t) => t.key === layer.type);
    const controls = [];
    const onChange = (key, value) => state.patchLayer(id, { [key]: value }, `field-${id}-${key}`);

    const name = h("input", { type: "text", value: layer.name, placeholder: spec?.label, "aria-label": "Nombre de la capa" });
    name.addEventListener("input", () => state.patchLayer(id, { name: name.value }, `field-${id}-name`));
    const visible = h("input", { type: "checkbox", checked: layer.visible, onchange: () => state.patchLayer(id, { visible: visible.checked }) });
    const locked = h("input", { type: "checkbox", checked: layer.locked, onchange: () => state.patchLayer(id, { locked: locked.checked }) });
    const last = () => state.design.layers.length - 1;
    const index = () => state.design.layers.findIndex((l) => l.id === id);
    const actions = h("div", { class: "ed-actions" },
      iconButton("⬆", "Subir una capa", () => state.moveLayer(id, index() + 1)),
      iconButton("⬇", "Bajar una capa", () => state.moveLayer(id, index() - 1)),
      iconButton("⤒", "Traer al frente", () => state.moveLayer(id, last())),
      iconButton("⤓", "Enviar al fondo", () => state.moveLayer(id, 0)),
      iconButton("⧉", "Duplicar (Ctrl+D)", () => state.duplicateLayer(id)),
      iconButton("🗑", "Eliminar (Supr)", async () => {
        if (await dialogs.confirm("Eliminar capa", `¿Eliminar «${state.layerById(id)?.name || spec?.label}»?`, { danger: true, confirmLabel: "Eliminar" })) state.removeLayer(id);
      }, "is-danger"));

    const geometry = geometryBlock(layer);
    const own = spec.fields.filter((f) => !HANDLED.has(f.key));
    const root = h("div", {},
      h("div", { class: "ed-title" }, spec.label, h("small", {}, "Capa seleccionada")),
      h("div", { class: "field" }, h("label", {}, "Nombre"), name),
      h("div", { class: "ed-flags" },
        h("label", {}, visible, "Visible"), h("label", {}, locked, "Bloqueada")),
      actions, geometry.root,
      ...groupedFields(own, layer, onChange, controls));

    return {
      root,
      sync() {
        const l = state.layerById(id);
        if (!l) return;
        if (document.activeElement !== name) name.value = l.name;
        visible.checked = l.visible;
        locked.checked = l.locked;
        geometry.sync(l);
        syncControls(controls, l);
      },
    };
  }

  // ---------------------------------------------------------------- ciclo de vida
  function render() {
    form = null;
    clear(el);
    if (!state.design) { el.append(h("div", { class: "empty" }, "Elige un diseño de la lista o crea uno nuevo.")); return; }
    const layer = state.layer;
    form = layer ? { ...buildLayer(layer), id: layer.id } : { ...buildDesign(state.design), id: null };
    el.append(form.root);
    form.sync();
  }

  state.on("open", render);
  state.on("selection", render);
  state.on("change", () => {
    if (form && form.id !== null && !state.layerById(form.id)) return render();
    form?.sync();
  });
  // Enfoca un campo cuando el lienzo lo pide (doble clic en un texto)
  const focusField = (key) => {
    const input = [...el.querySelectorAll(".field")].find((row) => row.dataset.key === key)?.querySelector("textarea, input");
    input?.focus();
    input?.select?.();
  };
  render();
  return { focusField };
}
