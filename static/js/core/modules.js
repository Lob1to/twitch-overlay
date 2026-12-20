/** Importa todos los módulos JS de una carpeta (el servidor entrega la lista) y devuelve sus exports por defecto. */
export async function loadModules(folder) {
  const urls = await (await fetch(`/api/ui-modules/${folder}`)).json();
  const loaded = await Promise.all(urls.map(async (url) => {
    try { return (await import(url)).default; } catch (err) { console.error(`[modules] ${url}`, err); return null; }
  }));
  return loaded.filter(Boolean);
}
