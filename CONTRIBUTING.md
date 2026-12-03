# Contribuir a sc-companion

¡Gracias por tu interés! Este es un proyecto de aficionados para Star Citizen.

## Antes de empezar

- Revisa los [issues](https://github.com/arcopante/sc-companion/issues) abiertos.
- Para cambios grandes, abre primero un issue para acordar el enfoque.
- No incluyas claves, tokens ni archivos del juego en los commits.

## Entorno de desarrollo

```bash
git clone git@github.com:arcopante/sc-companion.git
cd sc-companion
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```

La app debe funcionar en modo mock sin necesidad de tener el juego abierto:

```bash
python -m sc_companion --mock
```

## Estilo

- Python con tipado ligero y `from __future__ import annotations`.
- Mantén el decodificador tolerante: los frames pueden cambiar entre parches.
- No añadas dependencias pesadas sin justificarlo en el issue.
- Sigue el estilo del código existente (4 espacios, nombres en inglés en el código,
  textos de UI en español).

## Commits y ramas

- Ramas descriptivas: `feat/ocr-mineria`, `fix/acciones-hold`, `docs/readme`.
- Mensajes en imperativo y con prefijo: `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
- Un commit = un cambio coherente.

## Pull requests

1. Crea una rama desde `main`.
2. Asegúrate de que las pruebas pasan.
3. Rellena la plantilla de PR explicando el qué y el porqué.
4. Vincula el issue relacionado si existe.

## Seguridad

No publiques vulnerabilidades en issues públicos. Consulta [SECURITY.md](SECURITY.md).
