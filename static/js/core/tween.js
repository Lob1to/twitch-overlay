/** Anima un número de `from` a `to`. Devuelve una función para cancelar. */
export function tween(from, to, ms, onFrame) {
  const start = performance.now();
  let raf = 0;
  const ease = (t) => 1 - Math.pow(1 - t, 3);
  const tick = (now) => {
    const t = Math.min(1, (now - start) / ms);
    onFrame(Math.round(from + (to - from) * ease(t)));
    if (t < 1) raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(raf);
}
