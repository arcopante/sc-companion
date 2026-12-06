# Changelog

Todas las novedades relevantes de este proyecto se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y el
versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

### Añadido

- Mixin `ui/drag.py` (`DraggableWindow`) para mover ventanas frameless: instala un
  filtro de eventos en todo el árbol de widgets, de modo que la barra y el HUD se
  pueden arrastrar desde cualquier punto del panel y no solo desde las zonas sin
  widgets hijos. Los botones quedan fuera del filtro y siguen respondiendo a sus clics.
- Pruebas del snapshot (`tests/test_state.py`): temperatura corporal, tolerancia a
  campos no declarados y robustez de `copy()`.
- Ventanas auxiliares (`ui/panels.py`): **Energía** (sistemas de energía de la nave) y
  **Componentes** (escudos, casco, combustible, tren, VTOL y estado de aterrizaje).
  Son frameless, arrastrables y su **✕** solo las oculta.
- El HUD muestra ahora las etiquetas explícitas **H₂ fuel** y **QT fuel**.
- Grupos nuevos de la barra: **Sistemas** (Energía, Componentes) y **Nave** (HUD,
  Minería, Salvage, Escáner, Luces, Tren, VTOL). Los marcadores Minería, Salvage y
  Escáner abren una ventana vacía a la espera de implementación.
- Decodificación del estado de cada sistema de energía (`power_systems`) a partir del
  grupo `power` del frame.
- La ventana **Energía** pasa a ser una pantalla tipo **Power Management**: salida
  total (OUTPUT), barras verticales de escudos, armas y motores, y el resto de
  sistemas (reactores, refrigeradores, soporte vital…) como filas. Solo rellena lo
  que traiga la telemetría y muestra `—` cuando el juego no expone el reparto.
  Si no llega ningún dato, lo indica con un aviso en vez de pintar los sistemas
  como apagados.
- Ventana de **Mensajes** (`ui/messages.py`) con el registro de estado y acciones.
  El hueco de estado que había a la izquierda de los grupos ahora es un botón que la
  abre; el registro solo anota los cambios, no cada refresco.

### Cambiado

- Se eliminan los grupos **Jugador**, **Emotes** y **Companion**: sus botones no
  hacían nada (o eran marcadores) y ya no aparecen en la barra.

### Corregido

- Los botones de acción no hacían nada en Star Citizen 4.x: el juego solo
  implementa telemetría y devuelve `UNIMPLEMENTED` para `TriggerGameAction` y
  `ListTriggerableActions` (los comandos llegaron en 5.0). Ahora la app lo detecta
  al arrancar y desactiva Luces, Tren y VTOL con el aviso "requiere Star Citizen 5.0+".
- La pantalla de energía marcaba todos los sistemas como apagados: se interpretaba
  como on/off un varint del submenú `power` que no es ese estado. Ahora solo se
  aceptan cargas en float y, sin datos, se muestra un aviso.
- El arrastre de la barra y del HUD no funcionaba: los widgets hijos consumían los
  eventos de ratón y los `mousePressEvent` / `mouseMoveEvent` de la ventana nunca
  llegaban a ejecutarse.
- **Wayland:** el arrastre manual con `QWidget.move()` no tiene efecto (el compositor
  decide la posición). Ahora se delega en `QWindow.startSystemMove()`, con el arrastre
  manual como respaldo para X11 y plataformas sin soporte. Al arrancar en Wayland se
  registra un aviso con la alternativa `QT_QPA_PLATFORM=xcb` (XWayland).
- El filtro de eventos se ejecutaba varias veces por pulsación (Qt propaga el evento a
  los ancestros), lo que pedía `startSystemMove()` por duplicado; ahora el filtro
  consume el evento de botón izquierdo.
- `TypeError: PlayerSnapshot.__init__() got an unexpected keyword argument
  'body_temperature_current'` en cada refresco: el decodificador escribía atributos que
  no existen en el snapshot y `copy()` reventaba. Ahora la temperatura corporal va al
  campo declarado `body_temperature`, `_set()` ignora (con aviso) los campos no
  declarados y `copy()` solo usa los campos del dataclass.
- Cerrar la barra no terminaba la aplicación: las ventanas `Qt::Tool` no llevan
  `WA_QuitOnClose`. Ahora la barra lo activa y su `closeEvent` pide el cierre explícito.
- El punto de entrada `sc-companion` de `pyproject.toml` apuntaba a un módulo
  inexistente (`sc_companion.app`); ahora es `sc_companion.ui.app`.
- `_drag_pos` estaba inicializado dos veces en `HudPanel.__init__`.

### Cambiado

- Limpiezas menores: `_size_signature` se inicializa en `__init__`, se eliminan
  conversiones redundantes en el decodificador y el `import math` de `dump.py` pasa
  a nivel de módulo.

## [0.2.0] - 2026-12-03

### Añadido

- HUD flotante ampliado: escudos, casco, boost, altitud, altura radar, velocidad
  vertical, rumbo, densidad atmosférica y vitals del jugador (O₂, hambre, sed,
  temperatura, pulso, aUEC).
- Botón **HUD** en la barra y opción `--no-hud`.
- Comando `--probe` para volcar el árbol de campos del primer frame de telemetría.
- Decodificador tolerante: los campos ampliados solo se muestran si vienen en el frame.
- Pruebas del decodificador ampliado y del volcado de campos.

### Cambiado

- El HUD y la barra se colocan automáticamente (HUD arriba a la derecha, barra abajo
  al centro).
- Versión 0.2.0.

## [0.1.0] - 2026-12-03

### Añadido

- Documento de referencia de la API oficial de telemetría de Star Citizen.
- Cliente gRPC de telemetría con reconexión y backoff.
- Decodificador tolerante del wire format de Protobuf (sin `.proto` generado).
- Cliente de acciones (`TriggerGameAction` / `ListTriggerableActions`).
- Barra de botones frameless con grupos de acciones configurables.
- Modo `--mock` para desarrollo sin juego.
- Pruebas del wire format y del decodificador.
- Estructura de repositorio: licencia MIT, CI, plantillas de issues y PR.
