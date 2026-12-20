/**
 * Tipos de capa disponibles (los archivos de /static/js/design/layers/, la lista la da el servidor).
 * Es un módulo con `await` de nivel superior: quien lo importe ya lo tiene cargado.
 */
async function loadLayerRegistry() {
  const urls = await (await fetch("/api/ui-modules/design/layers")).json();
  const registry = new Map();
  await Promise.all(urls.map(async (url) => {
    try {
      const mod = (await import(url)).default;
      if (mod?.type) registry.set(mod.type, mod);
      else console.warn(`[design] ${url} no exporta {type, create}`);
    } catch (err) {
      console.error(`[design] no se pudo cargar ${url}`, err);
    }
  }));
  return registry;
}

export const layerRegistry = await loadLayerRegistry();
