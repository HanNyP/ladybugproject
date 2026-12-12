# Ladybug Arcade

Jeu d'arcade en Python 3.11+ inspiré de Lady Bug, avec moteur déterministe pour le jeu clavier et les agents IA.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Commandes

```bash
pytest
ruff check .
mypy src
python -c "import ladybug"
```

## Structure

- `src/ladybug/core/` : moteur, grille, règles et état sans pygame.
- `src/ladybug/agents/` : interface et agents de jeu.
- `src/ladybug/env/` : adaptateur d'environnement pour les agents.
- `src/ladybug/ui/` : rendu et boucle pygame.
- `scripts/` : lancement du jeu, des agents et du benchmark.
- `data/levels/` : niveaux au format ASCII.
- `tests/` : tests sans fenêtre.

Consulter `docs/RULES.md` pour les règles et les hypothèses provisoires.
