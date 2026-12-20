/** Plantillas {variable} — mismo comportamiento que el backend. */
export function renderTemplate(template, values) {
  return String(template ?? "").replace(/\{(\w+)\}/g, (match, key) => (key in values ? String(values[key]) : match));
}
