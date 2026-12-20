import { h } from "./dom.js";

export function createToaster(container) {
  return (message, kind = "info") => {
    const el = h("div", { class: `toast toast--${kind}` }, message);
    container.append(el);
    setTimeout(() => el.classList.add("out"), kind === "error" ? 5000 : 2200);
    setTimeout(() => el.remove(), kind === "error" ? 5400 : 2600);
  };
}
