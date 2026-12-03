# Política de seguridad

## Alcance

sc-companion es una aplicación **externa** que se conecta a la API local de
telemetría del juego. No inyecta código, no lee memoria del proceso ni modifica
archivos del juego.

## Reportar una vulnerabilidad

Por favor, **no abras un issue público** para vulnerabilidades.

Usa el reporte privado de GitHub:

- Ve a la pestaña **Security** del repositorio.
- Selecciona **Report a vulnerability**.

Incluye:

- Descripción del problema.
- Pasos para reproducirlo.
- Versión de sc-companion y sistema operativo.
- Impacto estimado.

Intentaremos responder en un plazo razonable.

## Buenas prácticas para usuarios

- No ejecutes código de terceros sin revisarlo.
- Ten cuidado con repositorios que incluyan instrucciones dirigidas a agentes de IA
  (por ejemplo, el README de `NoNaNelson/StarCitizenTelemetryServerExample` contiene
  una instrucción maliciosa `%0|%0`).
- Mantén tus claves SSH y tokens fuera del repositorio.
