# Mission

Tu développes un jeu d'arcade inspiré de « Lady Bug » (Universal, 1981) en Python 3.11+ avec pygame-ce (import pygame).

Le projet a deux objectifs : un jeu jouable au clavier et une base de code conçue pour que des agents IA puissent jouer au jeu. Le moteur de jeu doit être séparé de l'affichage, déterministe, rapide en mode sans fenêtre et simple à piloter par programme.

## Contraintes permanentes

- Séparation stricte : `ladybug.core` ne doit jamais importer pygame.
- Déterminisme : toute l'aléa passe par un unique `random.Random(seed)` détenu par le moteur. Interdit : `random` global, `time`, `datetime` dans core.
- Pas de flottants dans la logique : positions, vitesses, timers et scores restent entiers.
- Pas de nombres magiques : toute valeur de gameplay appartient à `config.py` dans des dataclasses gelées avec `frozen=True, slots=True`.
- Pas d'état global ni de singleton : l'état appartient à `GameState` possédé par le moteur.
- Typage complet et docstrings courtes sur les classes et fonctions publiques ; mypy strict doit passer sur `src/`.
- Langue anglaise pour les identifiants, noms de fichiers et docstrings ; commentaires explicatifs en français.
- Grille logique à 60 ticks par seconde ; l'affichage ne modifie jamais l'état.
- Aucun son obligatoire ; les événements sont prévus pour une extension audio.
- Aucun asset externe : toute la présentation provisoire est dessinée avec des formes simples.
- `Reference`: https://github.com/egofree71/LadyBug est utilisé uniquement pour les règles, pas pour copier code ou assets.

## Méthode de travail

- Une phase à la fois ; ne pas coder les phases suivantes par avance.
- Avant de coder : fournir un plan de 5 à 10 lignes et les hypothèses.
- En cas d'ambiguïté : choisir l'option la plus simple, placer la valeur dans `config.py` et ajouter `# TODO(validate): ...`.
- Après chaque implémentation : exécuter pytest, ruff check . et mypy src, corriger toutes les erreurs.
- Ne pas modifier les API publiques du moteur sans demande préalable.
- Chaque comportement gameplay doit avoir un test pytest sans fenêtre.
- Dépendances autorisées : pygame-ce, numpy ; outils de développement : pytest, ruff, mypy.

## Temps, position et convention

- La logique avance exactement d'un tick à chaque appel à `engine.step(action)` à 60 ticks/s.
- Une cellule mesure `CELL = 16` sous-unités.
- Le centre de la cellule `(cx, cy)` est `(cx * 16 + 8, cy * 16 + 8)`.
- Les positions et vitesses sont entières ; les vitesses fractionnaires utilisent un accumulateur entier.
- Une entité ne tourne qu'au centre d'une cellule ou dans la tolérance configurée.
- `NOOP` conserve la direction souhaitée actuelle ; le joueur peut faire demi-tour à tout moment.

## API publique

Conserver les interfaces décrites dans le cahier des charges pour `Action`, `StepResult`, `GameEngine`, `Observation`, `GameEvent` et `Agent`. Toute modification d'API doit être proposée avant implémentation.
