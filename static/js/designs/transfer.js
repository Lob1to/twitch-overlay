import { adminToken, api } from "../core/api.js";

/** Descarga un diseño exportado (.alertdesign: el diseño y sus imágenes y sonidos subidos, en un solo archivo). */
export async function downloadDesign(id) {
  const token = adminToken();
  const res = await fetch(`/api/designs/${encodeURIComponent(id)}/export`, { headers: token ? { "X-Admin-Token": token } : {} });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  const disposition = res.headers.get("Content-Disposition") || "";
  const match = /filename\*=UTF-8''([^;]+)/.exec(disposition);
  const filename = match ? decodeURIComponent(match[1]) : "diseno.alertdesign";
  const url = URL.createObjectURL(await res.blob());
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
  return filename;
}

/** Importa un archivo .alertdesign (o un .json) como diseño NUEVO. Devuelve el diseño creado. */
export async function importDesignFile(file) {
  const body = new FormData();
  body.append("file", file);
  return api("/api/designs/import", { method: "POST", body });
}
