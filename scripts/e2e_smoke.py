#!/usr/bin/env python
"""Prueba de humo en un navegador real (Chromium vía Playwright).

Levanta su propio servidor con una base temporal (no toca tu carpeta data/), abre el panel y el overlay,
y comprueba el flujo completo. Uso:

    pip install playwright && playwright install chromium
    python scripts/e2e_smoke.py [--screenshots carpeta]
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.async_api import Error as PlaywrightError, async_playwright

ROOT = Path(__file__).resolve().parents[1]
CHECKS: list[tuple[bool, str]] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    CHECKS.append((ok, label))
    print(f"  {'✔' if ok else '✘'} {label}" + (f"  → {detail}" if detail and not ok else ""))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def server(**env):
    """Servidor real en un puerto libre y con datos temporales; se apaga al salir."""
    port = free_port()
    with tempfile.TemporaryDirectory(prefix="streamkit-e2e-") as data:
        full_env = {**os.environ, "STREAMKIT_DATA_DIR": data, "SEED_DEMO": "true", "LOG_LEVEL": "WARNING",
                    "ADMIN_TOKEN": "", "OVERLAY_KEY": "", "BASE_URL": f"http://localhost:{port}", **env}
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "streamkit.web.asgi:app", "--port", str(port)],
                                cwd=ROOT, env=full_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(f"http://localhost:{port}/api/health", timeout=1)
                    break
                except Exception:  # noqa: BLE001
                    if proc.poll() is not None:
                        raise RuntimeError(proc.stderr.read().decode())
                    time.sleep(0.25)
            else:
                raise RuntimeError("el servidor no arrancó")
            yield f"http://localhost:{port}"
        finally:
            proc.terminate()
            proc.wait(timeout=10)


SUMMARY_JS = """Array.from(document.querySelectorAll('.sk-host')).map(h => ({
  type: h.dataset.type, label: h.querySelector('.sk-label')?.textContent || '',
  text: h.querySelector('.sk-pill__text')?.textContent || '',
  shown: h.querySelector('.sk-card') ? getComputedStyle(h.querySelector('.sk-card')).visibility !== 'hidden' : true,
  complete: !!h.querySelector('.is-complete'), transform: h.style.transform }))"""


async def wait_for(page, js: str, timeout: float = 6.0):
    """Espera a que una expresión JS sea verdadera (devuelve su valor)."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            value = await page.evaluate(js)
            if value:
                return value
        except PlaywrightError:      # la página se está recargando (p. ej. tras escribir el token)
            pass
        await asyncio.sleep(0.1)
    return False


async def flow(browser, base: str, shots: Path | None) -> None:
    print("\n1) Flujo completo (sin token)")
    ctx = await browser.new_context(viewport={"width": 1600, "height": 900})
    admin, overlay = await ctx.new_page(), await ctx.new_page()
    await overlay.set_viewport_size({"width": 960, "height": 540})
    problems: list[str] = []
    for page, name in ((admin, "admin"), (overlay, "overlay")):
        page.on("pageerror", lambda e, n=name: problems.append(f"[{n}] {e}"))
        page.on("console", lambda m, n=name: problems.append(f"[{n}] {m.text}") if m.type == "error" else None)
        page.on("requestfailed", lambda r, n=name: problems.append(f"[{n}] falló {r.url}"))

    await admin.goto(f"{base}/admin")
    await overlay.goto(f"{base}/overlay?bg=%232a6b6b&debug")
    await admin.wait_for_selector(".sk-host")
    await overlay.wait_for_selector(".sk-host")
    check(await wait_for(admin, "document.querySelector('.chip')?.textContent.includes('En vivo')"), "el panel se conecta")

    start = {w["label"] or w["type"]: w for w in await overlay.evaluate(SUMMARY_JS)}
    check(start["META DE BITS"]["text"] == "0 / 2000" and start["META DE SUBS"]["text"] == "0 / 100", "las metas arrancan en 0")
    check(all(not w["shown"] for w in await overlay.evaluate(SUMMARY_JS) if w["type"] == "alert"), "las alertas empiezan ocultas")

    await admin.evaluate("studio.send('event.simulate', {kind:'cheer', user:'Pepito', amount:500, message:'vamos'})")
    ok = await wait_for(overlay, "Array.from(document.querySelectorAll('.sk-pill__text')).some(e => e.textContent === '500 / 2000')")
    check(ok, "un cheer de 500 bits sube la meta en el overlay (500 / 2000)")
    ok = await wait_for(overlay, "Array.from(document.querySelectorAll('.sk-label')).some(e => e.textContent === '500 BITS')")
    check(ok, "y dispara la alerta de bits")
    if shots:
        await overlay.screenshot(path=str(shots / "overlay_cheer.png"))

    await admin.evaluate("studio.send('event.simulate', {kind:'subscribe', user:'Ana'})")
    check(await wait_for(overlay, "Array.from(document.querySelectorAll('.sk-pill__text')).some(e => e.textContent === '1 / 100')"),
          "un sub sube la meta de subs (1 / 100)")
    check(await wait_for(overlay, "Array.from(document.querySelectorAll('.sk-pill__text')).some(e => e.textContent === 'Ana se ha suscrito')"),
          "y dispara la alerta de subs")

    await admin.evaluate("studio.send('goal.update', {id: [...studio.store.goals.values()].find(g => g.metric === 'subs').id, target: 1})")
    check(await wait_for(overlay, "!!document.querySelector('.sk-card.is-complete')"), "al llegar al objetivo la meta se marca como cumplida")

    before = (await overlay.evaluate(SUMMARY_JS))[0]["transform"]
    host = admin.locator(".sk-host").first
    box = await host.bounding_box()
    await admin.mouse.move(box["x"] + 20, box["y"] + 10)
    await admin.mouse.down()
    await admin.mouse.move(box["x"] + 220, box["y"] + 130, steps=8)
    moved_live = await wait_for(overlay, f"document.querySelector('.sk-host').style.transform !== {before!r}")
    check(moved_live, "arrastrar en el admin mueve el widget en el overlay en vivo (aún sin soltar)")
    await admin.mouse.up()
    await asyncio.sleep(0.4)
    if shots:
        await admin.screenshot(path=str(shots / "admin.png"))
    check(not problems, "sin errores en la consola del navegador", "; ".join(problems))
    await ctx.close()


async def token_flow(browser, base: str) -> None:
    print("\n2) Con ADMIN_TOKEN y OVERLAY_KEY")
    ctx = await browser.new_context()
    page = await ctx.new_page()
    dialogs: list[str] = []

    async def on_dialog(d):
        dialogs.append(d.message)
        await d.accept("s3cret")        # el usuario escribe el token

    page.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
    await page.goto(f"{base}/admin")
    ok = await wait_for(page, "document.querySelectorAll('.sk-host').length > 0", timeout=8)
    check(bool(dialogs), "el panel pide el token en vez de quedarse reconectando")
    check(ok, "con el token correcto el panel carga")

    overlay = await ctx.new_page()
    await overlay.goto(f"{base}/overlay?key=mal")
    await asyncio.sleep(1)
    check(await overlay.evaluate("document.querySelectorAll('.sk-host').length") == 0, "el overlay con clave incorrecta no muestra nada")
    await overlay.goto(f"{base}/overlay?key=k3y")
    check(await wait_for(overlay, "document.querySelectorAll('.sk-host').length > 0"), "el overlay con la clave correcta sí")
    await ctx.close()


async def main(shots: Path | None) -> int:
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        with server() as base:
            await flow(browser, base, shots)
        with server(ADMIN_TOKEN="s3cret", OVERLAY_KEY="k3y") as base:
            await token_flow(browser, base)
        await browser.close()
    failed = [label for ok, label in CHECKS if not ok]
    print(f"\n{len(CHECKS) - len(failed)}/{len(CHECKS)} comprobaciones correctas")
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path, help="carpeta donde guardar capturas")
    sys.exit(asyncio.run(main(parser.parse_args().screenshots)))
