/**
 * Carga todos los módulos de /static/js/widgets/ (la lista la da el servidor).
 * Un módulo de widget exporta por defecto:
 *   { type, create({widget, store, bus, mode}) -> { el, update(widget), destroy() }, actions? }
 */
export async function loadWidgetRegistry() {
  const urls = await (await fetch("/api/ui-modules/widgets")).json();
  const registry = new Map();
  await Promise.all(urls.map(async (url) => {
    try {
      const mod = (await import(url)).default;
      if (mod?.type) registry.set(mod.type, mod);
      else console.warn(`[registry] ${url} no exporta {type, create}`);
    } catch (err) {
      console.error(`[registry] no se pudo cargar ${url}`, err);
    }
  }));
  return registry;
}
