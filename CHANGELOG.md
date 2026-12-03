# Changelog

Todas las novedades relevantes de este proyecto se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y el
versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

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
