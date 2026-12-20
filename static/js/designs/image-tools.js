import { api } from "../core/api.js";

const MAX_SIDE = 320;

/** Tamaño natural de una imagen (para que la capa nueva tenga la proporción correcta). */
function naturalSize(src) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve({ w: img.naturalWidth || 160, h: img.naturalHeight || 160 });
    img.onerror = () => resolve({ w: 160, h: 160 });
    img.src = src;
  });
}

/** Valores iniciales de una capa de imagen nueva: la imagen entra completa y con su proporción. */
export async function imageLayerOverrides(src, name = "") {
  const { w, h } = await naturalSize(src);
  const k = Math.min(1, MAX_SIDE / Math.max(w, h));
  return { src, width: Math.max(8, Math.round(w * k)), height: Math.max(8, Math.round(h * k)), fit: "contain", ...(name && { name }) };
}

/** Sube un archivo de imagen y devuelve su URL (/media/...). */
export async function uploadImage(file) {
  const body = new FormData();
  body.append("file", file);
  return (await api("/api/uploads", { method: "POST", body })).url;
}
