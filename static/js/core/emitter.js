export class Emitter {
  #listeners = new Map();

  on(event, fn) {
    if (!this.#listeners.has(event)) this.#listeners.set(event, new Set());
    this.#listeners.get(event).add(fn);
    return () => this.#listeners.get(event)?.delete(fn);
  }

  emit(event, data) {
    this.#listeners.get(event)?.forEach((fn) => {
      try { fn(data); } catch (err) { console.error(`[emitter] error en "${event}"`, err); }
    });
  }
}
