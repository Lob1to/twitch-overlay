export const TOKEN_KEY = "overlay-admin-token";

export function adminToken() {
  const fromUrl = new URLSearchParams(location.search).get("token");
  if (fromUrl) localStorage.setItem(TOKEN_KEY, fromUrl);
  return fromUrl || localStorage.getItem(TOKEN_KEY) || "";
}

/** fetch con el token de admin y errores legibles. */
export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = adminToken();
  if (token) headers["X-Admin-Token"] = token;
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch { /* sin cuerpo JSON */ }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json();
}
