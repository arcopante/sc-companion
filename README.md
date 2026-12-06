# sc-companion

Companion multiplataforma (Windows / Linux) para **Star Citizen**, construido sobre la
**API oficial de telemetría** del juego (gRPC local en `127.0.0.1:2942`).

**Primer hito:** barra de botones que ejecuta acciones del juego (`TriggerGameAction`) y
HUD flotante con telemetría en vivo (nave, velocidad, combustible, escudos, casco,
altitud, rumbo, boost, vitals del jugador…).

> ⚠️ Proyecto no oficial. No afiliado a Cloud Imperium Games ni a Roberts Space Industries.

---

## Estado actual

- ✅ Cliente de telemetría (lectura en vivo por gRPC, reconexión con backoff).
- ✅ Decodificador tolerante del wire format (sin depender de un `.proto`).
- ✅ Cliente de acciones (`TriggerGameAction` / `ListTriggerableActions`).
- ✅ Barra de botones frameless con grupos: Sistemas y Nave.
- ✅ HUD ampliado: velocidad, H₂, cuántico, escudos, casco, boost, G, altitud,
  altura radar, velocidad vertical, rumbo, densidad atmosférica y vitals del jugador.
- ✅ Herramienta `--probe` para volcar y verificar el esquema del juego.
- ✅ Modo `--mock` para desarrollo sin juego.
- ⏳ OCR de firma minera (siguiente fase).
- ⏳ Overlay real en Windows / ventana independiente en Wayland (base ya preparada).

---

## Requisitos

- Python **3.11+**
- Star Citizen en ejecución (para telemetría real)
- Telemetría activada en el juego:

**Star Citizen 5.0 (PTU/LIVE)** — en `user.cfg`:

```cfg
grpc.client.server.enabled = 1
grpc.client.server.port = 2942
server.game.telemetry.enabled = 1
```

**Star Citizen 4.10.x (LIVE)** — variable de entorno:

```bash
GRPC_CLIENT_SERVER_ENABLED=true
```

Comprueba que el puerto escucha (Windows):

```powershell
netstat -ano | findstr :2942
```

---

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Uso

Modo desarrollo (sin juego, simula acciones):

```bash
python -m sc_companion --mock
```

Modo real (conecta a `127.0.0.1:2942`):

```bash
python -m sc_companion
```

Opciones:

```bash
python -m sc_companion --host 127.0.0.1 --port 2942 --verbose
python -m sc_companion --no-hud          # solo la barra
python -m sc_companion --probe           # volcar el primer frame y salir
python -m sc_companion --version
```

Controles de la ventana:

- **Arrastrar** la barra o el HUD para moverlos: funciona desde cualquier punto del
  panel (los botones siguen respondiendo a sus clics).
- **✕** cierra la barra; en el HUD y las ventanas auxiliares, **✕** solo las oculta.
- **Mensajes** (botón a la izquierda de los grupos) abre el registro de estado y
  acciones; se puede arrastrar y su **✕** lo oculta.
- **Esc** cierra la barra / oculta el HUD.
- Botones: los de acción (Luces, Tren, VTOL) envían su orden al juego; los internos
  abren ventanas (HUD, Energía, Componentes) o marcadores pendientes (Minería,
  Salvage, Escáner). El **✕** de cada ventana auxiliar solo la oculta.
- Los comandos necesitan **Star Citizen 5.0+**. En 4.x el juego solo expone la
  telemetría: la app lo detecta y deja esos botones desactivados con el aviso
  "requiere Star Citizen 5.0+".

Para personalizar los botones, edita
`sc_companion/data/default_actions.json`.

### Verificar el esquema (`--probe`)

Los campos ampliados (escudos, altitud, rumbo, boost…) se deducen del orden del
esquema comunitario y están marcados como *experimental* en `config.py`. Para
confirmarlos con tu versión del juego:

```bash
python -m sc_companion --probe
```

Imprime el árbol de campos (número, tipo y valor) del primer frame. Si algún
número no coincide, ajústalo en `sc_companion/config.py`.

---

## Estructura

```
sc_companion/
├── config.py               # endpoints, métodos y números de campo
├── protocol/
│   ├── wire.py             # lectura/escritura del wire format Protobuf
│   └── dump.py             # volcado de campos para --probe
├── telemetry/
│   ├── state.py            # modelo normalizado (snapshot)
│   ├── decoder.py          # frame -> snapshot
│   ├── client.py           # cliente gRPC con reconexión
│   └── actions.py          # TriggerGameAction / ListTriggerableActions
├── data/
│   └── default_actions.json
└── ui/
    ├── app.py              # entrada Qt + CLI
    ├── button_bar.py       # barra de botones
    ├── drag.py             # mixin de arrastre de ventanas frameless
    ├── hud.py              # HUD de telemetría ampliado
    ├── messages.py         # registro de mensajes y su ventana
    ├── panels.py           # ventanas de energía, componentes y marcadores
    ├── format.py           # formato numérico compartido
    └── style.py            # estilos QSS
tests/
├── test_dump.py            # pruebas del volcado de campos
├── test_state.py           # pruebas del snapshot de telemetría
└── test_wire.py            # pruebas del wire format y decodificador
```

---

## Cómo funciona

1. El juego expone un servidor **gRPC** local en `127.0.0.1:2942`.
2. `TelemetryClient` abre un *server-stream* (`TelemetryStream`) y decodifica cada frame.
3. `ActionClient` invoca `TriggerGameAction` con el nombre de la acción.
4. La barra refresca el snapshot cada 250 ms y el HUD cada 200 ms.
5. Los campos ampliados que no vienen en el frame se ocultan en el HUD.

El esquema Protobuf **no se publica**; los números confirmados están en
`config.py` y los inferidos van marcados como *experimental*. Para obtener el
esquema exacto de tu versión del juego, usa
[`Purzifal/sc_make_proto`](https://github.com/Purzifal/sc_make_proto):

```bash
python make_proto.py   # con el juego abierto en el menú principal
```

Esto genera `sc_telemetry_<versión>.proto`. Si `TriggerGameAction` no responde, revisa
en ese `.proto` los números de `action_name` / `hold_ms` y ajústalos en `config.py`.

---

## Cross-platform y overlays

- **Windows:** la ventana es frameless y siempre encima. El modo overlay/click-through
  por panel puede añadirse con la API Win32 (`WS_EX_LAYERED | WS_EX_TRANSPARENT`).
- **Linux X11:** overlay posible.
- **Linux Wayland:** los compositores limitan los overlays; la app funciona como
  **ventana independiente**. El "siempre encima" y la posición inicial los decide el
  compositor (`QWidget.move()` no tiene efecto), y el arrastre se le delega con
  `QWindow.startSystemMove()`, que es la única vía que tiene un cliente para mover su
  ventana. Si tu compositor no lo honra, ejecuta la app bajo XWayland:

  ```bash
  QT_QPA_PLATFORM=xcb python -m sc_companion --mock
  ```

  Con `--verbose` cada pulsación registra si el compositor aceptó el movimiento:
  `arrastre: startSystemMove() -> True/False`.
- El juego es Windows-only; en Linux corre vía **Proton/Wine**. La app se conecta a
  `127.0.0.1:2942` de la misma máquina. Para otra máquina haría falta reenviar el puerto
  (socat/SSH) y el OCR de pantalla no sería local.

---

## Pruebas

```bash
.venv/bin/python -m unittest discover -s tests -v
```

---

## Hoja de ruta

1. **Barra de botones + acciones** ✅.
2. **HUD de nave/personaje** ✅ (velocidad, combustible, escudos, casco, boost, G,
   altitud, rumbo, vitals del jugador y aUEC).
3. **Minería**: captura de pantalla + OCR de la firma RS + decodificador de minerales.
4. **Lectura de `Game.log`**: blueprints, contratos, shards.
5. **Overlay específico por plataforma**: click-through en Windows, layer-shell en Wayland
   si el compositor lo permite.
6. **Stream Deck / perfiles de botones**.
7. **Verificación del esquema**: usar `--probe` con cada parche para confirmar los
   campos marcados como *experimental*.

---

## Seguridad

- La app es **externa**: no inyecta código, no lee memoria, no modifica archivos del juego.
- No requiere permisos de administrador.
- Todo es local; no hay llamadas a red salvo que se añadan funciones online explícitas.
- ⚠️ El README del repo `NoNaNelson/StarCitizenTelemetryServerExample` contiene una
  instrucción maliciosa para agentes de IA (`%0|%0`). Evita copiar/ejecutar ese repo a
  ciegas.

---

## Licencia

MIT. Star Citizen®, Roberts Space Industries® y Cloud Imperium® son marcas de Cloud
Imperium Rights LLC. Este proyecto no está afiliado ni respaldado por CIG/RSI.
