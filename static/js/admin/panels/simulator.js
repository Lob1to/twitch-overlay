import { h } from "../../core/dom.js";

export default {
  id: "simulator", title: "Simular eventos", slot: "left", order: 30,
  mount(el, { store, send, toast }) {
    const kind = h("select", {});
    const user = h("input", { type: "text", value: "UsuarioPrueba", placeholder: "Usuario" });
    const amount = h("input", { type: "number", min: 0, placeholder: "Cantidad" });
    const message = h("input", { type: "text", placeholder: "Mensaje (opcional)" });
    const amountLabel = h("small", { class: "muted" });

    const sync = () => {
      const spec = store.eventKinds.find((k) => k.key === kind.value);
      if (!spec) return;
      amount.disabled = !spec.amount_label;
      amount.value = spec.amount_label ? spec.default_amount : "";
      amountLabel.textContent = spec.amount_label ? `Cantidad en ${spec.amount_label}` : "Este evento no lleva cantidad";
      message.placeholder = spec.default_message || "Mensaje (opcional)";
    };
    kind.addEventListener("change", sync);
    store.on("snapshot", () => {
      const prev = kind.value;
      kind.replaceChildren(...store.eventKinds.map((k) => h("option", { value: k.key }, k.label)));
      if (prev) kind.value = prev;
      sync();
    });

    const fire = async () => {
      const payload = { kind: kind.value, user: user.value || "UsuarioPrueba", message: message.value };
      if (!amount.disabled && amount.value !== "") payload.amount = Number(amount.value);
      if (await send("event.simulate", payload)) toast("Evento enviado", "ok");
    };

    el.append(h("div", { class: "stack" },
      h("p", { class: "muted", style: { margin: 0 } }, "Funciona igual que un evento real de Twitch: suma a las metas y dispara las alertas."),
      kind, user, amount, amountLabel, message,
      h("button", { class: "btn btn--primary", type: "button", onclick: fire }, "Enviar evento")));
  },
};
