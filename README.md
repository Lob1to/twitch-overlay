# Overlay Studio

Overlay para Twitch con **metas** (bits, subs, follows…) y **alertas** que se actualizan en tiempo real,
más un **panel de administración** para personalizarlo todo y mover los elementos por la pantalla mientras transmites.

- **FastAPI**: HTTP, WebSockets y la conexión con Twitch (EventSub).
- **Django**: persistencia (ORM + migraciones) y un admin de datos en `/db/admin/`.
- **Arquitectura DDD** en piezas pequeñas: cada cosa nueva (widget, métrica, evento, campo, panel) es **un archivo**.

---

## Inicio rápido

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # Windows: copy .env.example .env
uvicorn streamkit.web.asgi:app --port 8000
```

| Dirección | Para qué |
|---|---|
| `http://localhost:8000/admin` | Panel: arrastrar widgets, editar propiedades, simular eventos, ver el registro |
| `http://localhost:8000/overlay` | Lo que ve el público (esta es la URL que va en OBS) |
| `http://localhost:8000/db/admin/` | Admin de Django con los datos (ver «Django admin») |
| `http://localhost:8000/api/health` | Estado y lista de comandos registrados |

La primera vez se crean cuatro widgets de ejemplo (metas de subs y bits, y sus alertas). Para empezar vacío: `SEED_DEMO=false`.
Las migraciones se aplican solas al arrancar.

### Probar sin Twitch
En el panel, bloque **Simular eventos**: el evento entra por el mismo camino que uno real (suma a las metas y dispara alertas).

---

## Poner el overlay en OBS

1. En OBS: **Fuentes → + → Navegador**.
2. URL: botón **«Copiar URL para OBS»** del panel (incluye `?key=` si definiste `OVERLAY_KEY`).
3. Tamaño: **1920 × 1080**. El fondo es transparente.

Parámetros opcionales de la URL del overlay: `?bg=%232a6b6b` (color de fondo para probar en un navegador) y `?debug` (punto verde/rojo de conexión).

> **Sonidos:** OBS los reproduce sin problema. En un navegador normal, Chrome los bloquea hasta que hagas clic en la página una vez.

---

## Conectar con Twitch

1. Entra a <https://dev.twitch.tv/console/apps> → **Register Your Application**.
2. **OAuth Redirect URL**: `http://localhost:8000/auth/twitch/callback` (debe coincidir exactamente con `TWITCH_REDIRECT_URI`; por defecto es `BASE_URL` + `/auth/twitch/callback`).
3. Categoría cualquiera, tipo de cliente **Confidential**. Copia el *Client ID* y genera un *Client Secret*.
4. Ponlos en `.env` (`TWITCH_CLIENT_ID`, `TWITCH_CLIENT_SECRET`) y reinicia.
5. En el panel pulsa **Conectar Twitch** y acepta los permisos con la cuenta del canal.

Permisos que se piden (se calculan solos a partir de los eventos registrados): `bits:read`, `channel:read:subscriptions`, `moderator:read:followers`.
Eventos que escucha: cheers, subs, resubs, subs regaladas, follows y raids. Los tokens se renuevan solos, y si la conexión se cae reintenta con espera creciente.

El indicador de la barra superior muestra el estado; al pasar el mouse sobre él ves los detalles (p. ej. un evento al que le falta un permiso).

---

## Configuración (`.env`)

| Variable | Qué hace |
|---|---|
| `BASE_URL` | Dirección pública del servidor (para el callback de Twitch). Por defecto `http://localhost:8000` |
| `ADMIN_TOKEN` | Si lo defines, el panel y su API piden este token. **Obligatorio si expones el servidor fuera de tu PC** |
| `OVERLAY_KEY` | Si lo defines, el overlay solo se conecta con `?key=…` |
| `ALLOWED_ORIGINS` | Hosts extra desde los que se acepta el panel (ver «Seguridad»), separados por coma |
| `TWITCH_CLIENT_ID` / `TWITCH_CLIENT_SECRET` | Credenciales de tu app de Twitch |
| `DJANGO_ADMIN_USER` / `DJANGO_ADMIN_PASSWORD` | Crea un superusuario para `/db/admin/` al arrancar |
| `SEED_DEMO` | `true` crea los widgets de ejemplo si la base está vacía |
| `LOG_LEVEL` | `INFO` (por defecto) o `DEBUG` |
| `STREAMKIT_DATA_DIR` | Carpeta de datos (base SQLite, subidas). Por defecto `./data` |

Tus datos viven en `data/` (base de datos, imágenes y sonidos subidos, clave de Django). **Respáldala, y no la subas a git** (ya está en `.gitignore`, igual que `.env`).

---

## Seguridad

- Por defecto el servidor escucha solo en tu PC. Aun así, **cualquier página web abierta en tu navegador** podría intentar hablarle a `localhost`. Por eso el panel rechaza peticiones y WebSockets cuya cabecera `Origin` no coincida con el servidor (cierre con código 4403).
  Si abres el panel desde otro nombre (un túnel, un proxy inverso), agrega ese host a `ALLOWED_ORIGINS`.
- Si el servidor es alcanzable desde internet o desde otras personas de tu red, **define `ADMIN_TOKEN`**. El arranque avisa si `BASE_URL` no es local y no hay token.
- El token viaja en la URL (`?token=`) del WebSocket y de algunos enlaces, así que puede quedar en los registros del servidor. Es razonable para uso personal; detrás de un proxy, no lo registres.
- El overlay es de solo lectura: aunque alguien tenga su URL no puede ejecutar comandos ni ve datos de Twitch.
- Los archivos subidos (imágenes `png jpg gif webp svg`, sonidos `mp3 ogg wav`, máx. 8 MB) se sirven aislados con una política de seguridad que impide ejecutar scripts, incluso dentro de un SVG.
- Los tokens de Twitch se guardan en la base SQLite **sin cifrar** (es una app local); el admin de Django nunca los muestra.

---

## Arquitectura

Un **contexto** (bounded context) por carpeta, con las mismas capas dentro:

```
streamkit/
├── shared/            núcleo: EventBus, errores, ids, protección de origen / token
├── stream_events/     "algo pasó en el stream" (cheer, sub, follow…): ingesta única + simulador
├── twitch/            OAuth + EventSub → traduce a StreamEvent        ← catálogo: 1 archivo por evento
├── goals/             metas y sus métricas (bits, subs, follows)       ← 1 archivo por métrica
├── widgets/           piezas colocables en el escenario 1920×1080      ← 1 archivo por tipo de widget
├── designs/           diseños de alerta (lienzo + capas), export/import ← 1 archivo por tipo de capa y por plantilla
├── alerts/            decide qué alerta se dispara con cada evento
├── assets/            iconos incluidos y archivos subidos
├── realtime/          WebSockets: hub, comandos, snapshots, proyecciones, registro de depuración
└── web/               composición: app, contenedor, config (lo ÚNICO que conoce a todos)

<contexto>/domain/          reglas puras (sin FastAPI ni Django)
<contexto>/application/     casos de uso, una clase por acción
<contexto>/infrastructure/  adaptadores (Django ORM, HTTP de Twitch…)
<contexto>/presentation/    traducción a/desde mensajes WebSocket o HTTP
<contexto>/module.py        setup(container): conecta el contexto con el resto
```

Reglas que mantienen todo desacoplado:

- **Los contextos no se importan entre sí.** Se hablan con **eventos de dominio** (`EventBus`) o con servicios que publican en el contenedor (`c.provide(...)` / `c.require(...)`).
- **Un solo camino para los eventos:** Twitch y el simulador producen un `StreamEvent` → `IngestStreamEvent` → `StreamEventReceived`. Metas y alertas solo reaccionan a eso.
- **Dominio sin frameworks:** los repositorios son interfaces; Django es un adaptador intercambiable (hay uno en memoria para pruebas).
- **El frontend se arma solo:** el servidor entrega las listas de módulos de `static/js/widgets`, `admin/fields` y `admin/panels`; agregar un archivo basta, no hay un índice que editar.

### Flujo de un cheer

```
Twitch ──EventSub──▶ twitch/ ──▶ StreamEvent ──▶ IngestStreamEvent ──▶ StreamEventReceived
                                                                        ├─▶ goals/   suma a las metas de bits  ─▶ GoalChanged ─▶ goal.updated
                                                                        └─▶ alerts/  dispara las alertas      ─▶ AlertTriggered ─▶ alert.play
                                                                                               (realtime/ los reenvía por WebSocket al overlay y al admin)
```

### Protocolo WebSocket

Mensajes JSON `{type, payload, id?}`. El overlay (`/ws/overlay`) solo escucha; el admin (`/ws/admin`) además envía comandos y recibe un `ack` (o `error`) con el mismo `id`.
Al conectar, ambos reciben `state.snapshot` con el estado completo.

| Servidor → cliente | Comandos del admin |
|---|---|
| `state.snapshot` | `widget.create` `widget.update` `widget.move` `widget.delete` |
| `widget.created/updated/deleted` | `goal.create` `goal.update` `goal.add` `goal.reset` `goal.delete` |
| `goal.created/updated/deleted` | `event.simulate` |
| `design.created/updated/deleted` | `design.create` `design.update` `design.delete` `design.duplicate` |
| `alert.play` | `alert.test` |
| `twitch.status`, `stream.event`, `debug.event` (solo admin) | `twitch.reconnect` `twitch.disconnect` |

Mientras arrastras un widget se envía `widget.move` con `commit:false` (se ve al instante en el overlay pero **no escribe en la base**); al soltarlo, `commit:true` lo guarda.

---

## Cómo agregar cosas

### Un tipo de widget nuevo (p. ej. «Último suscriptor»)
1. **Backend:** `streamkit/widgets/types/ultimo_sub.py` con `widget_types.register(WidgetType(...))`, describiendo sus campos con `FieldSpec`. Eso valida y además genera el formulario del panel.
2. **Frontend:** `static/js/widgets/ultimo_sub.js` exportando por defecto
   `{ type, create({ widget, store, bus, mode }) → { el, update(widget), destroy() }, actions? }`.
   `mode` es `"overlay"` o `"admin"`; `bus` emite `alert.play`; `store.goals` tiene las metas. Para el estilo de tarjeta usa `buildCard()` / `applyCardStyle()` de `stage/card.js`.
3. Reinicia. Aparece en **Agregar widget** (con sus `Preset` si definiste).

### Un tipo de capa nuevo para los diseños (p. ej. «línea»)
1. **Backend:** `streamkit/designs/layers/linea.py` con `layer_types.register(LayerType(...))`; combina los bloques de
   `designs/domain/layer_fields.py` (`geometry`, `fill`, `stroke`, `shadow`) con sus campos propios. Eso valida y genera el panel de propiedades.
2. **Frontend:** `static/js/design/layers/linea.js` exportando `{ type, create(layer) → { el, update(layer, vars) } }`.

### Una plantilla de diseño nueva
`streamkit/designs/templates/mi_plantilla.py` con `design_templates.register(DesignTemplate(...))` (capas de abajo hacia arriba). Aparece sola en «Nuevo».

### Una métrica de meta nueva (p. ej. «raids»)
`streamkit/goals/domain/metrics/raids.py`:
```python
from streamkit.goals.domain.metrics import Metric, register_metric
register_metric(Metric("raids", "Raids", "raids", lambda e: 1 if e.kind == "raid" else 0))
```

### Un tipo de evento nuevo
- Que el sistema lo conozca: una línea `register_kind(EventKind(...))` en `stream_events/domain/kinds.py`.
- Que venga de Twitch: un archivo en `streamkit/twitch/domain/catalog/` con `register(EventSubSpec(...))` (tipo, versión, permisos, condición y cómo traducirlo). Los permisos de OAuth se recalculan solos.

### Un tipo de campo nuevo del formulario
Un coercer en `widgets/domain/fields.py` (validación) y un editor en `static/js/admin/fields/` con `{ kind, render({spec, value, onChange, ctx}) → { el, set(value) } }`.

### Un panel nuevo del admin
`static/js/admin/panels/mi_panel.js` con `{ id, title, slot: "left"|"right"|"bottom"|"top", order, mount(el, ctx) }`.
`ctx` trae `store`, `client`, `send(comando, datos)`, `toast`, `stage`, `registry`.

### Un comando WebSocket nuevo
En el `presentation/realtime.py` de su contexto: `c.commands.register("mi.comando", handler)`. Los eventos de dominio se convierten en mensajes con `project(bus, hub, MiEvento, "mi.mensaje", serializer)`.

---

## Depurar

- **Registro de eventos** (panel inferior del admin): cada evento de dominio que pasa por el bus, con filtro y pausa.
- `LOG_LEVEL=DEBUG` en `.env` para ver cada comando y evento en la consola del servidor.
- En la consola del navegador del admin existe `window.studio` (`store`, `client`, `send`…); por ejemplo
  `studio.send("event.simulate", {kind: "cheer", amount: 500})`.
- Un fallo dentro de un manejador de eventos se registra con su traceback pero **no** detiene a los demás.

| Síntoma | Causa probable |
|---|---|
| El panel dice «Sin conexión» | Servidor apagado, o el token/origen fue rechazado (aparece un aviso) |
| El panel pide el token | Hay `ADMIN_TOKEN` en `.env`; escríbelo una vez, queda guardado en el navegador |
| «Twitch sin configurar» | Faltan `TWITCH_CLIENT_ID` / `TWITCH_CLIENT_SECRET` |
| Twitch conectado pero no llegan eventos de un tipo | Mira el detalle del indicador: puede faltar un permiso; pulsa **Cambiar cuenta** para volver a autorizar |
| El overlay se ve vacío | Todos los widgets están ocultos (👁) o la `?key=` no coincide con `OVERLAY_KEY` |
| La alerta no suena | Navegador sin interacción previa (OBS no tiene este límite) |

---

## Pruebas

```bash
pytest                      # 100+ pruebas: dominio, flujo por WebSocket, seguridad, Twitch (con un Twitch falso)
python scripts/e2e_smoke.py # prueba en navegador real (opcional, ver abajo)
```

- `tests/test_domain.py`: reglas puras (metas, métricas, validación de widgets, bus, hub).
- `tests/test_flow.py`: evento → meta → alerta → mensajes que recibe el overlay.
- `tests/test_security.py`: origen, token, clave del overlay, subida de archivos.
- `tests/test_twitch*.py`: OAuth, renovación de tokens, reconexión y notificaciones contra un EventSub simulado.

La prueba en navegador necesita Playwright (`pip install playwright && playwright install chromium`).
Levanta el servidor con una base temporal, abre admin y overlay, simula eventos y verifica que el overlay reacciona y que arrastrar en el admin mueve el widget en el overlay.

---

## Django admin

`/db/admin/` muestra y edita las tablas (widgets, metas, cuenta de Twitch sin sus tokens). Para entrar necesitas un superusuario:
`DJANGO_ADMIN_USER` y `DJANGO_ADMIN_PASSWORD` en `.env`, o `python manage.py createsuperuser`.
Si cambias un modelo: `python manage.py makemigrations`.
