# Changelog

Todas las novedades relevantes de este proyecto se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y el
versionado [SemVer](https://semver.org/lang/es/).

## [Unreleased]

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
