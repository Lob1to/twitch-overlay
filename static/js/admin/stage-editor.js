import { h } from "../core/dom.js";
import { openGallery } from "./gallery.js";

/** Interacción con el escenario: seleccionar, arrastrar y mover con el teclado. */
const GRID = 10;
const snap = (n) => Math.round(n / GRID) * GRID;
const round1 = (n) => Math.round(n * 10) / 10;

export function attachStageEditor({ store, client, stage, send, dialogs }, viewport) {
  const menu = h("div", { class: "stage-context-menu", role: "menu", hidden: true });
  document.body.append(menu);
  let clickTimer = null;
  const rename = async (id) => {
    const widget = store.widgets.get(id);
    if (!widget) return;
    const key = store.typeOf(widget)?.fields?.some((field) => field.key === "title") ? "title"
      : store.typeOf(widget)?.fields?.some((field) => field.key === "title_template") ? "title_template" : null;
    const value = await dialogs.prompt(key ? "Editar título" : "Renombrar widget", key ? widget.config[key] : widget.name);
    if (!value?.trim()) return;
    if (key) send("widget.update", { id, config: { [key]: value.trim() } });
    else send("widget.update", { id, name: value.trim() });
  };
  const changeIcon = async (id) => {
    const widget = store.widgets.get(id);
    const spec = store.typeOf(widget)?.fields?.find((field) => field.key === "icon" && field.kind === "image");
    if (!spec) return;
    const icon = await openGallery();
    if (icon !== null) send("widget.update", { id, config: { icon } });
  };
  const duplicate = async (id) => {
    const w = store.widgets.get(id);
    if (!w) return;
    const copy = await send("widget.create", { type: w.type, name: `${w.name} (copia)`, x: w.x + 30, y: w.y + 30, config: w.config });
    if (copy) store.select(copy.id);
  };
  const remove = async (id) => {
    const w = store.widgets.get(id);
    if (w && await dialogs.confirm("Eliminar widget", `¿Quieres eliminar «${w.name}»?`, { danger: true, confirmLabel: "Eliminar" })) send("widget.delete", { id });
  };
  const hideMenu = () => { menu.hidden = true; menu.replaceChildren(); };
  const showMenu = (id, x, y) => {
    const w = store.widgets.get(id);
    if (!w) return;
    const item = (label, run, danger = false) => h("button", { type: "button", role: "menuitem", class: danger ? "is-danger" : "", onclick: () => { hideMenu(); run(id); } }, label);
    menu.replaceChildren(item("Renombrar", rename), item("Cambiar icono", changeIcon), item(w.visible ? "Ocultar" : "Mostrar", () => send("widget.update", { id, visible: !w.visible })), item("Duplicar", duplicate), item("Propiedades", () => { store.select(id); document.querySelector("#slot-right")?.scrollTo({ top: 0, behavior: "smooth" }); }), item("Eliminar", remove, true));
    menu.hidden = false;
    menu.style.left = `${Math.max(8, Math.min(x, innerWidth - menu.offsetWidth - 8))}px`;
    menu.style.top = `${Math.max(8, Math.min(y, innerHeight - menu.offsetHeight - 8))}px`;
  };
  document.addEventListener("pointerdown", (event) => { if (!menu.contains(event.target)) hideMenu(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") hideMenu(); });
  viewport.addEventListener("contextmenu", (event) => {
    const host = event.target.closest(".sk-host");
    if (!host) return;
    event.preventDefault();
    store.select(host.dataset.id);
    showMenu(host.dataset.id, event.clientX, event.clientY);
  });
  // la selección se refleja con una clase en el contenedor del widget
  const paintSelection = () => {
    stage.root.querySelectorAll(".sk-host.is-selected").forEach((el) => el.classList.remove("is-selected"));
    if (store.selectedId) stage.hostOf(store.selectedId)?.classList.add("is-selected");
  };
  store.on("selection", paintSelection);
  store.on("snapshot", paintSelection);
  store.on("widget:created", () => queueMicrotask(paintSelection));

  viewport.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    const host = e.target.closest(".sk-host");
    if (!host) { store.select(null); return; }
    const id = host.dataset.id;
    const widget = store.widgets.get(id);
    if (!widget) return;
    store.select(id);

    const editable = e.target.closest(".sk-label, .sk-icon");
    if (editable) {
      const now = Date.now();
      if (clickTimer && clickTimer.id === id && now - clickTimer.at < 400) {
        clearTimeout(clickTimer.timer);
        clickTimer = null;
        e.preventDefault();
        e.stopPropagation();
        if (editable.closest(".sk-icon")) changeIcon(id); else rename(id);
        return;
      }
      const timer = setTimeout(() => { clickTimer = null; }, 400);
      clickTimer = { id, at: now, timer };
    }

    // El tirador de la esquina cambia la escala sin afectar la posición.
    if (e.target.closest(".sk-resize-handle")) {
      e.preventDefault();
      e.stopPropagation();
      const rect = host.getBoundingClientRect();
      const origin = { x: rect.left, y: rect.top };
      const startDistance = Math.max(1, Math.hypot(e.clientX - origin.x, e.clientY - origin.y));
      const startScale = widget.scale;
      let latest = startScale;
      store.locked.add(id);
      host.setPointerCapture(e.pointerId);
      const onMove = (ev) => {
        const distance = Math.hypot(ev.clientX - origin.x, ev.clientY - origin.y);
        latest = Math.max(0.1, Math.min(6, Math.round(startScale * distance / startDistance * 1000) / 1000));
        store.patchLocal(id, { scale: latest });
      };
      const onUp = async () => {
        host.removeEventListener("pointermove", onMove);
        host.removeEventListener("pointerup", onUp);
        host.removeEventListener("pointercancel", onUp);
        await send("widget.update", { id, scale: latest });
        store.locked.delete(id);
      };
      host.addEventListener("pointermove", onMove);
      host.addEventListener("pointerup", onUp);
      host.addEventListener("pointercancel", onUp);
      return;
    }
    e.preventDefault();

    const start = { px: e.clientX, py: e.clientY, x: widget.x, y: widget.y };
    let latest = null, frame = 0, moved = false;
    store.locked.add(id);           // mientras arrastro, los ecos del servidor no pisan mi posición
    host.setPointerCapture(e.pointerId);

    const flush = () => {
      frame = 0;
      if (!latest) return;
      store.patchLocal(id, latest);
      client.fire("widget.move", { id, ...latest, commit: false });   // tiempo real hacia el overlay, sin escribir en BD
    };
    const onMove = (ev) => {
      let x = start.x + (ev.clientX - start.px) / stage.scale;
      let y = start.y + (ev.clientY - start.py) / stage.scale;
      if (ev.shiftKey) { x = snap(x); y = snap(y); }
      latest = { x: round1(x), y: round1(y) };
      moved = true;
      if (!frame) frame = requestAnimationFrame(flush);
    };
    const onUp = async () => {
      host.removeEventListener("pointermove", onMove);
      host.removeEventListener("pointerup", onUp);
      host.removeEventListener("pointercancel", onUp);
      cancelAnimationFrame(frame);
      if (moved && latest) {
        store.patchLocal(id, latest);
        await send("widget.move", { id, ...latest, commit: true });   // guarda en BD
      }
      store.locked.delete(id);
    };
    host.addEventListener("pointermove", onMove);
    host.addEventListener("pointerup", onUp);
    host.addEventListener("pointercancel", onUp);
  });

  // flechas: mover el widget seleccionado (no interfiere si se está escribiendo en un campo)
  window.addEventListener("keydown", (e) => {
    const id = store.selectedId;
    if (e.target.closest?.("input, textarea, select, [contenteditable]")) return;
    if (!id) return;
    if (["Delete", "Supr", "Backspace"].includes(e.key)) { e.preventDefault(); remove(id); return; }
    if (!e.key.startsWith("Arrow")) return;
    const widget = store.widgets.get(id);
    if (!widget) return;
    e.preventDefault();
    const step = e.shiftKey ? 10 : 1;
    const dx = e.key === "ArrowLeft" ? -step : e.key === "ArrowRight" ? step : 0;
    const dy = e.key === "ArrowUp" ? -step : e.key === "ArrowDown" ? step : 0;
    const pos = { x: widget.x + dx, y: widget.y + dy };
    store.patchLocal(id, pos);
    send("widget.move", { id, ...pos, commit: true });
  });
}
