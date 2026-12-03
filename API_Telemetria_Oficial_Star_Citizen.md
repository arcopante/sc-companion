# API Oficial de Telemetría de Star Citizen — Documento de Referencia

> **Estado:** Documento de referencia técnica para el desarrollo de **sc-companion**.
> **Fecha:** 3 de diciembre de 2026
> **Idioma:** Español
> **API objetivo:** Telemetría oficial de CIG (gRPC local, `127.0.0.1:2942`)

---

## 1. Resumen ejecutivo

Star Citizen incorpora desde la build **PTU 5.0 (5.0.0-ptu.13238477)** una **API oficial de telemetría** creada por Cloud Imperium Games (CIG). No es una API web ni un servicio en la nube: es un **servidor gRPC local** que el propio juego expone en tu PC, en `127.0.0.1:2942`, mediante el cual cualquier programa puede:

- **Leer** en tiempo real el estado del juego (salud, vitals del personaje, estado de la nave, armas, combustible, escudos, fuerza G, etc.).
- **Enviar acciones/comandos** al juego (luces, emotes, energía, motor cuántico, tren de aterrizaje, etc.) — disponible a partir de 5.0.

El transporte es **gRPC sobre HTTP/2** y los mensajes usan **Protocol Buffers (proto3)**. El esquema `.proto` no se distribuye como archivo, pero va **embebido dentro de `StarCitizen.exe`** y puede extraerse automáticamente (ver sección 6).

Es la API ideal para un "companion": overlays/HUD externos, paneles físicos tipo Stream Deck, dashboards en vivo, integraciones de streaming o simuladores de movimiento.

> **Aviso:** es una funcionalidad **WIP (en desarrollo)**. CIG no ha publicado documentación oficial. Los nombres, campos y la disponibilidad pueden cambiar entre parches, e incluso han aparecido y desaparecido servidores de telemetría entre builds. Diseña tu software para tolerar cambios de esquema.

---

## 2. Diferencias con la "otra" API

| Aspecto | API oficial de telemetría (esta) | API no oficial REST |
|---------|----------------------------------|---------------------|
| Origen | **CIG (oficial)** | Comunidad |
| Transporte | gRPC + Protobuf (proto3) | REST + JSON |
| Ubicación | **Local** (`127.0.0.1:2942`) | Nube (`api.starcitizen-api.com`) |
| Datos | Estado del juego **en tiempo real** | Datos del sitio web (perfiles, naves, orgs) |
| Dirección | **Lectura y escritura** | Solo lectura |
| Requiere | Juego en ejecución en la misma máquina | API key |
| Estado | WIP, sin documentación oficial | Producción comunitaria |

Este documento cubre **solo** la API oficial de telemetría.

---

## 3. Arquitectura de funcionamiento

La clave conceptual: **el juego es el servidor y tu aplicación es el cliente**.

```
┌──────────────────────────────┐         gRPC / HTTP/2          ┌───────────────────────────┐
│  StarCitizen.exe             │  <────────────────────────────  │  Tu aplicación            │
│  (servidor gRPC embebido)    │                                 │  (cliente gRPC)           │
│  127.0.0.1:2942              │  ────────────────────────────>  │  sc-companion             │
│                              │        TriggerGameAction        │                           │
│  - TelemetryStream (stream)  │                                 │  - Overlay / HUD          │
│  - ListTriggerableActions    │                                 │  - Stream Deck            │
│  - TriggerGameAction         │                                 │  - Dashboard              │
└──────────────────────────────┘                                 └───────────────────────────┘
              ▲                                                               │
              │  Estado del juego (frames a ~Hz)                              │
              └───────────────────────────────────────────────────────────────┘
```

- El juego **emite** un flujo continuo de frames de telemetría (server-streaming).
- Tu app **se conecta** como cliente al puerto 2942.
- Opcionalmente, tu app **invoca** `TriggerGameAction` para ejecutar comandos.
- Todo es **local**: no sale de tu máquina, no requiere internet.

> Importante: no se lee memoria del proceso ni se inyecta código. Es una interfaz de red que el juego expone voluntariamente, por lo que **no dispara EasyAntiCheat** por sí misma. Aun así, evita automatizar gameplay de forma que otorgue ventaja injusta (ver sección 11).

---

## 4. Activación y configuración

La API viene desactivada por defecto. Hay que habilitarla según la versión del juego.

### 4.1 Star Citizen 5.0 (PTU / LIVE) — `user.cfg`

Añadir estas líneas al archivo `user.cfg` del juego (crearlo si no existe):

```cfg
grpc.client.server.enabled = 1
grpc.client.server.port = 2942
server.game.telemetry.enabled = 1
```

### 4.2 Star Citizen 4.10.x (LIVE) — variable de entorno

En la rama 4.10.x se habilita con una variable de entorno del usuario:

```
GRPC_CLIENT_SERVER_ENABLED=true
```

### 4.3 Verificar que está activo

- Arranca el juego y llega al menos al **menú principal**.
- Comprueba que el puerto está escuchando (Windows):

```powershell
netstat -ano | findstr :2942
```

Si aparece `127.0.0.1:2942` en estado `LISTENING`, el servidor está activo.

---

## 5. El servicio gRPC

| Elemento | Valor |
|----------|-------|
| Paquete | `sc.game.telemetry.v1` |
| Servicio | `GameTelemetryService` |
| Endpoint | `127.0.0.1:2942` |
| Transporte | gRPC (HTTP/2), sin TLS (`insecure_channel`) |

### 5.1 Métodos

| Método | Tipo | Descripción | Disponibilidad |
|--------|------|-------------|----------------|
| `TelemetryStream` | *server-streaming* | Flujo continuo de frames con el estado del juego | 4.10.x y 5.0+ |
| `ListTriggerableActions` | *unary* | Lista las acciones/comandos que se pueden invocar | 5.0+ |
| `TriggerGameAction` | *unary* | Ejecuta una acción en el juego | 5.0+ |

Ruta completa del método de lectura:

```
/sc.game.telemetry.v1.GameTelemetryService/TelemetryStream
```

### 5.2 Mensajes principales

- Petición de `TelemetryStream`: vacía (stream iniciado por el cliente).
- Respuesta: `TelemetryStreamResponse` (se detalla en la sección 6).
- `TriggerGameAction`: `action_name` (string) y, si la acción es "mantenible", `hold_ms` (int).

---

## 6. Esquema Protobuf (`.proto`)

### 6.1 Por qué no hay un `.proto` publicado

CIG no distribuye el archivo de esquema. Sin embargo, **el descriptor Protobuf completo va embebido en `StarCitizen.exe`** (los archivos `sc/game/telemetry/v1/types.proto` y `api.proto`). Existen herramientas comunitarias que lo extraen y reconstruyen.

### 6.2 Extraer el esquema de tu propia instalación

El proyecto **`Purzifal/sc_make_proto`** (Python, GPL-3.0) lee tu `StarCitizen.exe` y genera un `.proto` que **siempre coincide con tu versión exacta** del juego:

```bash
pip install -r requirements.txt
python make_proto.py
```

- Espera a que arranques el juego (hasta el menú principal).
- Genera `sc_telemetry_{versión}.proto` junto al script.
- No modifica el juego ni se conecta a internet; solo **lee** el ejecutable.
- Requiere **Windows** y Python 3.10+.
- Hay que repetirlo **tras cada parche**.

### 6.3 Estructura jerárquica conocida

El mensaje raíz `TelemetryStreamResponse` contiene secciones por número de campo. Valores confirmados por ingeniería inversa de la comunidad:

```
TelemetryStreamResponse
├── header............... = 1
├── vehicle.............. = 3   (VehicleFrame)
│   └── state............ = 2   (VehicleState)
│       ├── name......... = 1   (string)
│       ├── className.... = 2   (string)
│       └── flight....... = 8   (VehicleFlight)
│           └── instruments = 3 (VehicleFlightInstruments)
│               ├── speed.......... = 1  (float)
│               ├── hydrogen_fuel.. = 2  (float)
│               ├── quantum_fuel... = 3  (float)
│               └── g_meter........ = 4  (Gauge)
│                   ├── current.... = 1  (float)
│                   └── max........ = 2  (float)
└── forceFeedback........ = 7
```

> El esquema completo (decenas de mensajes) se obtiene con `sc_make_proto`. La tabla anterior cubre los campos más usados y verificados.

**Campos inferidos (experimentales).** El orden de declaración del esquema comunitario (`read_data.txt`) continúa de forma coherente con los números confirmados. La app usa estas extensiones, marcadas como *experimental* en `config.py`, y las verifica con `python -m sc_companion --probe`:

```
VehicleState:  9 power, 10 shields, 11 health
VehicleFlight: 1 state (isLanded/gear/vtol)
Instruments:   5 boost, 6 altitude, 7 radarAltitude, 8 verticalSpeed,
               9 atmosphericDensity, 10 heading
Shields:       1 level, 2 faces[]
Actor.vitals:  2 oxygen, 3 hunger, 4 thirst, 5 bodyTemperature, 6 heartRate
Actor.state:   1 locomotion, 2 crewRole, 3 seatName, 4 uecBalance
```

Si un número no coincide con tu parche, ajústalo en `config.py` tras comprobarlo con `--probe` o con el `.proto` generado.

### 6.4 Generar código tipado (stubs) a partir del `.proto`

Con `grpcio-tools` puedes generar clases Python (o de otro lenguaje) desde el `.proto` extraído:

```bash
pip install grpcio-tools

# Python no importa nombres con puntos: renombrar primero
cp sc_telemetry_5.0.202.10025.proto sc_telemetry.proto

python -m grpc_tools.protoc -I. \
  --python_out=. --grpc_python_out=. \
  sc_telemetry.proto
```

Esto crea `sc_telemetry_pb2.py` y `sc_telemetry_pb2_grpc.py`.

> **Alternativa robusta:** decodificar el *wire format* a mano (como en los ejemplos) para que el software **no dependa del `.proto`** y resista cambios de esquema entre parches.

---

## 7. Datos que puedes LEER (`TelemetryStream`)

Extraído del esquema y de la referencia comunitaria (`read_data.txt`). Los nombres son rutas lógicas dentro de los mensajes.

### 7.1 Vehicle — estado de la nave (≈80 campos)

| Grupo | Campos |
|-------|--------|
| Identidad | `vehicle.state.name`, `className`, `manufacturer`, `type` |
| Luces y puertas | `lightsEnabled`, `doors.openState`, `doors.lockState` |
| Anunciadores | `pwr`, `wpn`, `thr`, `shld`, `cool`, `qdrv`, `radr`, `prox`, `hit`, `misl` |
| Vuelo | `flight.state.isLanded`, `gear`, `vtol`, `transformation` |
| IFCS (settings) | `ifcsCoupled`, `ifcsEsp`, `ifcsGravityCompensation`, `ifcsGSafe`, `ifcsCruiseMode`, `ifcsSpacebreakEnablesBoost`, `ifcsSpeedLimiter`, `ifcsProximityAssist`, `ifcsProximityAssistLanding`, `ifcsStability`, `ifcsCore`, `ifcsWindCompensation`, `ifcsCommandBehaviour` (cada uno con `.enabled` / `.active`) |
| HUD | `advancedHudEnabledScm`, `advancedHudEnabledNav`, `advancedHudLabels`, `coursePrediction`, `flightLightAmplification` |
| Instrumentos | `speed`, `hydrogenFuel`, `quantumFuel` |
| G-meter | `gMeter.current`, `gMeter.max` |
| Boost | `boost.engaged`, `output`, `reserves`, `critical` |
| Navegación | `altitude`, `radarAltitude`, `verticalSpeedIndicator`, `atmosphericDensity`, `heading` |
| Energía | `power.powerplants`, `engines`, `weapons`, `coolers`, `lifeSupport`, `gravityGenerators`, `sensors`, `shieldGenerators`, `shieldEmitters` |
| Escudos | `shields.level`, `shields.faces[]` |
| Salud | `health` |
| Modo maestro | `masterMode.mode`, `masterMode.spooled` |

### 7.2 Weapons — armas (≈16 campos)

`settings.fallbackConvergenceDistance`, `settings.magnifiedUi`, `settings.precisionLines`, `settings.staggeredFire`, `settings.useLagPips`, `settings.useSinglePips`, `settings.useFadingPips`, `settings.gimbalsLocked`, `presetIndex`, `presetName`, `weapons[].name`, `weapons[].isPowered`, `weapons[].readyToFire`, `weapons[].containedInPreset`, `countermeasures[].type`, `countermeasures[].amount`.

### 7.3 Events

`events.events[].type` — eventos discretos del juego.

### 7.4 Actor — personaje / vitals (≈21 campos)

| Grupo | Campos |
|-------|--------|
| Vitals | `vitals.health.current/max`, `oxygen.current/max`, `hunger.current/max`, `thirst.current/max`, `bodyTemperature.current/max` |
| Signos | `vitals.heartRate`, `vitals.gravity`, `vitals.pressure`, `vitals.intoxicationLevel` |
| Estado | `state.locomotion`, `state.crewRole`, `state.seatName`, `state.uecBalance` |
| Entorno | `environment.externalTemperature`, `environment.ambientRadiationRate`, `environment.breathableAtmosphere` |

### 7.5 Force feedback (≈14 campos)

`angular.{x,y,z}.{resistance,damping}`, `linear.{x,y,z}.{resistance,damping}`, `gunfire`, `stickShaker`.

### 7.6 Turret

`turret.lightAmplification`.

---

## 8. Acciones que puedes ENVIAR (`TriggerGameAction`)

Disponible en **5.0+**. Se invoca con `action_name` y, para acciones "mantenibles", `hold_ms`. La lista completa se obtiene en tiempo de ejecución con `ListTriggerableActions`; la referencia comunitaria (`write_data.txt`) documenta **112 acciones** en estos grupos:

| Grupo | Acciones (resumen) |
|-------|--------------------|
| `lights_controller` | `v_lights`, `v_lights_off`, `v_lights_on` |
| `player` | `mobiglas`, `toggle_flashlight`, `v_starmap`, `visor_wipe` |
| `player_emotes` | 34 emotes (`emote_wave`, `emote_salute`, `emote_dance`, `emote_laugh`, …) |
| `seat_general` | `v_eject`, `v_emergency_exit`, torretas remotas 1-3, `v_set_flight_mode`, `v_set_guns_mode`, `v_set_mining_mode`, `v_set_quantum_mode`, `v_set_refuel_mode`, `v_set_salvage_mode`, `v_set_scan_mode`, amplificación de luz |
| `spaceship_docking` | `v_toggle_docking_request` |
| `spaceship_general` | `v_open_all_doors`, `v_close_all_doors`, `v_lock_all_doors`, `v_lock_all_ports`, `v_flightready`, `v_self_destruct`, `v_toggle_all_doors`, `v_toggle_all_portlocks`, … |
| `spaceship_movement` | `v_atc_request`, `v_deploy_landing_system`, `v_retract_landing_system`, `v_toggle_landing_system`, `v_ifcs_*`, `v_master_mode_cycle`, `v_master_mode_set_nav`, `v_master_mode_set_scm`, `v_transform_*`, `v_vtol_*`, `v_flight_advanced_hud_*` |
| `spaceship_power` | `v_power_set_on/off`, `v_power_set_shields_on/off`, `v_power_set_thrusters_on/off`, `v_power_set_weapons_on/off`, `v_power_toggle*` |
| `spaceship_quantum` | `v_toggle_qdrive_engagement` |
| `spaceship_radar` | `v_invoke_ping` |
| `spaceship_target_hailing` | `v_target_hail` |

> Usa `ListTriggerableActions` para descubrir en vivo las acciones disponibles en tu versión, en lugar de confiar en una lista fija.

---

## 9. Ejemplos de código

### 9.1 Lectura cruda del wire format (Python)

Ejemplo mínimo y **resistente a cambios de esquema**: conecta, recibe frames y decodifica solo lo que necesita (la fuerza G de la nave).

```python
import struct
import grpc

METHOD = "/sc.game.telemetry.v1.GameTelemetryService/TelemetryStream"

# Números de campo confirmados
F_VEHICLE = 3
F_VSTATE = 2
F_VSTATE_FLIGHT = 8
F_FLIGHT_INSTRUMENTS = 3
F_INSTR_GMETER = 4
F_GAUGE_CURRENT = 1
F_GAUGE_MAX = 2


def _varint(buf, i):
    result = shift = 0
    while True:
        b = buf[i]; i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7


def fields(buf):
    i, n = 0, len(buf)
    while i < n:
        key, i = _varint(buf, i)
        num, wt = key >> 3, key & 7
        if wt == 0:
            v, i = _varint(buf, i)
        elif wt == 1:
            v, i = buf[i:i+8], i+8
        elif wt == 2:
            ln, i = _varint(buf, i)
            v, i = buf[i:i+ln], i+ln
        elif wt == 5:
            v, i = buf[i:i+4], i+4
        else:
            raise ValueError(f"wire type {wt}")
        yield num, wt, v


def sub(buf, num):
    out = None
    for n, wt, v in fields(buf):
        if n == num and wt == 2:
            out = v
    return out


def get_float(buf, num, default=0.0):
    for n, wt, v in fields(buf):
        if n == num and wt == 5:
            default = struct.unpack("<f", v)[0]
    return default


def main():
    with grpc.insecure_channel("127.0.0.1:2942") as ch:
        stream = ch.unary_stream(METHOD)      # sin serializadores -> bytes crudos
        for raw in stream(b""):
            vframe = sub(raw, F_VEHICLE)
            if vframe is None:
                continue
            vstate = sub(vframe, F_VSTATE)
            flight = sub(vstate, F_VSTATE_FLIGHT) if vstate else None
            instr = sub(flight, F_FLIGHT_INSTRUMENTS) if flight else None
            gauge = sub(instr, F_INSTR_GMETER) if instr else None
            if gauge is not None:
                current = get_float(gauge, F_GAUGE_CURRENT)
                maximum = get_float(gauge, F_GAUGE_MAX)
                print(f"G: {current:.2f}/{maximum:.2f}", flush=True)


if __name__ == "__main__":
    main()
```

### 9.2 Lectura con stubs generados desde el `.proto`

```python
import grpc
import sc_telemetry_pb2 as pb
import sc_telemetry_pb2_grpc as pb_grpc

with grpc.insecure_channel("127.0.0.1:2942") as ch:
    stub = pb_grpc.GameTelemetryServiceStub(ch)
    for frame in stub.TelemetryStream(pb.TelemetryStreamRequest()):
        # Acceso tipado a los campos, p. ej.:
        # frame.vehicle.state.flight.instruments.g_meter.current
        print(frame)
```

### 9.3 Enviar una acción (`TriggerGameAction`)

```python
import grpc
import sc_telemetry_pb2 as pb
import sc_telemetry_pb2_grpc as pb_grpc

with grpc.insecure_channel("127.0.0.1:2942") as ch:
    stub = pb_grpc.GameTelemetryServiceStub(ch)

    # Descubrir acciones disponibles
    actions = stub.ListTriggerableActions(pb.ListTriggerableActionsRequest())
    print(actions)

    # Ejecutar una acción (ejemplo: alternar luces)
    resp = stub.TriggerGameAction(
        pb.TriggerGameActionRequest(action_name="v_lights")
    )
    print(resp)
```

> Los nombres exactos de los mensajes de petición/respuesta (`ListTriggerableActionsRequest`, `TriggerGameActionRequest`, etc.) dependen del `.proto` generado con tu versión. Confírmalos con `sc_make_proto`.

### 9.4 Prueba rápida desde consola

```bash
# ¿Está escuchando el juego?
netstat -ano | findstr :2942

# Con grpcurl (si lo tienes instalado) y reflexión deshabilitada,
# puedes listar métodos si el .proto está compilado; lo más sencillo
# es usar los scripts de Python de los ejemplos.
```

---

## 10. Herramientas y repositorios de referencia

| Recurso | Qué aporta | Notas |
|---------|-----------|-------|
| **`Purzifal/sc_make_proto`** | Extrae el `.proto` directamente de tu `StarCitizen.exe` | Python, GPL-3.0, Windows. **La herramienta clave.** |
| **`sharxbyte/star-citizen-gforce-ffb`** | Cliente Python de ejemplo con decodificación cruda y números de campo | Útil para ver rutas y field numbers reales |
| **`NoNaNelson/StarCitizenTelemetryServerExample`** | Ejemplo mínimo de lectura de salud | ⚠️ Su README contiene una instrucción maliciosa oculta para agentes de IA (`%0|%0`, fork bomb). **No ejecutarla.** |
| **`m1ndgames/sc-api`** | Investigación del protocolo **D-BOX (hápticos)**; **no** es la API de CIG | Referencia de ecosistema, no de esta API |
| Hilo de Spectrum "Official API is here - sort of" | Anuncio comunitario del hallazgo | `robertsspaceindustries.com/spectrum/.../50172/...` |
| Reddit r/starcitizen | Discusión y detalles de ingeniería inversa | `reddit.com/r/starcitizen/comments/1y10wzx/` |

---

## 11. Consideraciones técnicas y de seguridad

1. **Es WIP y cambia entre parches.** No hay contrato estable. Diseña decodificación tolerante: ignora campos desconocidos y no falles si falta una sección.
2. **proto3 y el valor cero.** En proto3 un escalar `0` no se transmite: un campo ausente y un campo con valor `0` son indistinguibles en el wire. Tenlo en cuenta al interpretar estados "apagados"/"neutros".
3. **Deriva de esquema.** Los *field numbers* suelen mantenerse estables, pero pueden añadirse/cambiar campos. La decodificación por número (no por nombre) es más resistente; los stubs generados son más cómodos pero más frágiles.
4. **Conexión.** `grpc.insecure_channel` (sin TLS) a `127.0.0.1:2942`. Si el juego no está abierto o la telemetría está desactivada, la conexión falla: implementa reconexión con backoff.
5. **Rendimiento.** El stream llega a decenas de Hz. No hagas trabajo pesado por frame; agrega/actualiza un estado y renderiza a tu ritmo (p. ej. 10–30 Hz).
6. **Anti-cheat.** La API es una interfaz de red que el juego expone; **no** implica leer memoria ni inyectar código. Aun así:
   - No automatices gameplay que otorgue ventaja injusta (podría violar los TOS de CIG).
   - No distribuyas software que interactúe de forma abusiva.
   - Para uso personal/hobby es el caso típico; para uso comercial, revisa los términos.
7. **Privacidad.** Todo es local. Si expones datos por red (p. ej. un panel en otra máquina), protégelo.
8. **Seguridad de dependencias.** Revisa siempre el código de los ejemplos de la comunidad antes de ejecutarlo (hubo un intento de *prompt injection* / fork bomb en un README).

---

## 12. Arquitectura sugerida para sc-companion

```
┌─────────────────────────────────────────────────────────────┐
│                        sc-companion                         │
│                                                             │
│  ┌───────────────┐   frames   ┌───────────────────────────┐ │
│  │ TelemetryClient│ ─────────> │ State Store (normalizado) │ │
│  │ (gRPC 2942)    │            │ - vehicle, actor, weapons │ │
│  └───────────────┘            └──────────────┬────────────┘ │
│                                              │               │
│  ┌───────────────┐   acciones   ┌────────────▼────────────┐ │
│  │ ActionService │ <─────────── │ UI / Overlay / API local │ │
│  │ (TriggerAction)│             │ (WebSocket / IPC)        │ │
│  └───────────────┘             └──────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Componentes:**

1. **TelemetryClient** — conecta a `127.0.0.1:2942`, recibe el stream, decodifica y reconecta con backoff.
2. **State Store** — modelo interno normalizado (nave, actor, armas, eventos) actualizado por frame.
3. **ActionService** — envía `TriggerGameAction` / consulta `ListTriggerableActions`.
4. **Capa de presentación** — overlay, dashboard, panel físico o WebSocket para clientes externos.
5. **Caché/agregación** — desacopla la frecuencia del juego de la de la UI.

**Buenas prácticas:**
- Aísla la decodificación Protobuf en un módulo propio.
- Versiona el `.proto` por parche del juego.
- Define valores por defecto y estados "sin datos".
- Registra logs de frames anómalos para detectar cambios de esquema.

---

## 13. Checklist para iniciar el desarrollo

- [ ] Instalar Star Citizen (PTU 5.0 o LIVE 4.10.x).
- [ ] Activar la telemetría (`user.cfg` en 5.0 o `GRPC_CLIENT_SERVER_ENABLED=true` en 4.10.x).
- [ ] Verificar `127.0.0.1:2942` en `LISTENING`.
- [ ] Clonar/instalar `Purzifal/sc_make_proto` y generar tu `.proto` exacto.
- [ ] Elegir enfoque de decodificación: stubs generados o wire-format crudo.
- [ ] Implementar `TelemetryClient` con reconexión y backoff.
- [ ] Modelar el State Store con los campos que necesite tu funcionalidad.
- [ ] Implementar lectura de los campos prioritarios (p. ej. vitals, velocidad, combustible, escudos).
- [ ] (Opcional) Implementar `ListTriggerableActions` + `TriggerGameAction`.
- [ ] Definir la UI/overlay/panel y su frecuencia de refresco.
- [ ] Probar en distintos parches para validar tolerancia a cambios.

---

## 14. Próximos pasos

1. **Definir la funcionalidad concreta** de sc-companion: ¿overlay de vitals? ¿panel de nave? ¿Stream Deck? ¿dashboard de stream? ¿simulador de movimiento?
2. **Elegir el stack**: Python es el más directo (grpcio ya usado por la comunidad); también valen C#, Go, Rust, TS/Node con sus librerías gRPC.
3. **Generar el `.proto`** desde tu instalación y explorar los mensajes.
4. **Prototipar** un cliente que imprima los campos que te interesen.
5. **Construir** el State Store y la UI por iteraciones.

> Cuando me indiques **qué quieres que haga el companion** y **en qué lenguaje/stack**, puedo preparar el esqueleto del proyecto, el módulo de telemetría y un primer prototipo funcional.

---

## 15. Fuentes

- Hilo Spectrum "Official API is here - sort of" (foro Modding): `https://robertsspaceindustries.com/spectrum/community/SC/forum/50172/thread/official-api-is-here-sort-of`
- `Purzifal/sc_make_proto` (extracción del esquema): `https://github.com/Purzifal/sc_make_proto`
- `sharxbyte/star-citizen-gforce-ffb` (cliente Python de ejemplo): `https://github.com/sharxbyte/star-citizen-gforce-ffb`
- `NoNaNelson/StarCitizenTelemetryServerExample` (ejemplo mínimo): `https://github.com/NoNaNelson/StarCitizenTelemetryServerExample`
- Reddit r/starcitizen — "new telemetry feature is insane": `https://www.reddit.com/r/starcitizen/comments/1y10wzx/`
- Documentación gRPC / Protocol Buffers: `https://grpc.io/docs/` y `https://protobuf.dev/`
