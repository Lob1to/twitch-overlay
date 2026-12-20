import { h } from "../core/dom.js";

/** Diálogos propios del administrador. Este módulo no se carga en el overlay público. */
export function createDialogs() {
  const root = h("div", { class: "admin-dialog-layer", "aria-live": "polite" });
  document.body.append(root);
  let active = null;

  function open({ title, message, value = "", input = false, confirmLabel = "Aceptar", cancelLabel = "Cancelar", danger = false }) {
    if (active) active.close(null);
    return new Promise((resolve) => {
      const dialog = h("dialog", { class: "admin-dialog" });
      const field = input ? h("input", { class: "admin-dialog__input", type: "text", value, "aria-label": title }) : null;
      let settled = false;
      const finish = (result) => {
        if (settled) return;
        settled = true;
        dialog.close();
        dialog.remove();
        if (active?.dialog === dialog) active = null;
        resolve(result);
      };
      const cancel = cancelLabel ? h("button", { class: "btn btn--ghost", type: "button", onclick: () => finish(null) }, cancelLabel) : null;
      const accept = h("button", { class: `btn${danger ? " btn--danger" : " btn--primary"}`, type: "button", onclick: () => finish(input ? field.value : true) }, confirmLabel);
      dialog.append(
        h("div", { class: "admin-dialog__mark", "aria-hidden": "true" }, danger ? "!" : "✦"),
        h("h2", { class: "admin-dialog__title" }, title),
        message && h("p", { class: "admin-dialog__message" }, message),
        field,
        h("div", { class: "admin-dialog__actions" }, cancel, accept),
      );
      dialog.addEventListener("cancel", (event) => { event.preventDefault(); finish(null); });
      field?.addEventListener("keydown", (event) => {
        if (event.key !== "Enter") return;
        event.preventDefault();
        finish(field.value);
      });
      dialog.addEventListener("click", (event) => { if (event.target === dialog) finish(null); });
      dialog.addEventListener("close", () => { if (!settled) finish(null); });
      root.append(dialog);
      active = { dialog, close: finish };
      dialog.showModal();
      if (field) { field.focus(); field.select(); }
      else accept.focus();
    });
  }

  return {
    confirm: (title, message, options = {}) => open({ title, message, ...options }).then(Boolean),
    prompt: (title, value = "", message = "") => open({ title, value, message, input: true }),
    alert: (title, message = "") => open({ title, message, confirmLabel: "Entendido", cancelLabel: null }).then(() => true),
  };
}
