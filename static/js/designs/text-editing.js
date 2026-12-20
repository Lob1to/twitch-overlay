import { h } from "../core/dom.js";
import { ALIGN, VALIGN, isSingleLine, typographyStyle } from "../design/layers/_text-style.js";

/**
 * Edición de texto directamente sobre el lienzo (doble clic en una capa de texto).
 * Se muestra el texto con sus {variables} tal cual (no sus valores de prueba) y un cursor visible;
 * cada tecla actualiza el diseño. Termina con Esc, Ctrl+Enter o haciendo clic fuera.
 */
export function mountTextEditing({ canvas, state }) {
  let session = null;   // { id, box, input, layerEl }

  function end() {
    if (!session) return;
    session.layerEl?.classList.remove("is-editing");
    session.box.remove();
    session = null;
    canvas.area.focus({ preventScroll: true });
  }

  /** Coloca la caja sobre la capa y copia su tipografía (el tamaño real, incluso si «reducir» lo achicó). */
  function place() {
    if (!session) return;
    const layer = state.layerById(session.id);
    if (!layer) return end();
    const { box, input, layerEl } = session;
    const rendered = layerEl?.querySelector(".sk-text");
    Object.assign(box.style, {
      left: `${layer.x}px`, top: `${layer.y}px`, width: `${layer.width}px`, height: `${layer.height}px`,
      transform: layer.rotation ? `rotate(${layer.rotation}deg)` : "",
      alignItems: VALIGN[layer.valign], justifyContent: ALIGN[layer.align],
    });
    Object.assign(input.style, typographyStyle(layer), {
      fontSize: rendered?.style.fontSize || `${layer.font_size}px`,
      caretColor: layer.color,
      whiteSpace: isSingleLine(layer) ? "pre" : "pre-wrap",
      width: isSingleLine(layer) ? "auto" : "100%",
    });
  }

  const readText = (input) => input.innerText.replace(/\n$/, "");

  function start(id) {
    const layer = state.layerById(id);
    if (!layer || layer.type !== "text" || layer.locked) return;
    if (session?.id === id) return;
    end();
    state.select(id);

    const input = h("div", { class: "ed-textedit__input", contenteditable: "plaintext-only", spellcheck: "false", role: "textbox", "aria-label": "Texto de la capa" });
    if (input.contentEditable !== "plaintext-only") input.contentEditable = "true";   // navegadores sin «plaintext-only»
    input.textContent = layer.text;
    const box = h("div", { class: "ed-textedit" }, input);
    session = { id, box, input, layerEl: canvas.view.layerElement(id) };
    session.layerEl?.classList.add("is-editing");
    canvas.world.append(box);
    place();

    input.addEventListener("input", () => state.patchLayer(id, { text: readText(input) }, `field-${id}-text`));
    input.addEventListener("paste", (e) => {      // siempre texto plano, sin formato
      e.preventDefault();
      document.execCommand("insertText", false, e.clipboardData.getData("text/plain"));
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape" || (e.key === "Enter" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); e.stopPropagation(); end(); }
    });

    input.focus();
    const range = document.createRange();
    range.selectNodeContents(input);
    range.collapse(false);                        // cursor al final del texto
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  // clic fuera de la caja = terminar (el lienzo cancela el foco al arrastrar, por eso no basta con «blur»)
  canvas.area.addEventListener("pointerdown", (e) => { if (session && !e.target.closest(".ed-textedit")) end(); }, true);
  state.on("change", place);
  state.on("selection", (id) => { if (session && id !== session.id) end(); });
  state.on("open", end);
  canvas.on("edit-text", start);
  return { start, end };
}
