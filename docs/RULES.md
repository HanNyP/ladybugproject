# Règles du jeu

## Convention de temps et de position

- Le moteur avance à 60 ticks par seconde logique.
- Une cellule mesure 16 sous-unités.
- Le centre de `(cx, cy)` est `(cx * 16 + 8, cy * 16 + 8)`.
- Les positions, vitesses et timers sont des entiers.
- Une entité ne change d'axe qu'au centre d'une cellule, avec une tolérance de virage configurable.

## Labyrinthe

- Grille rectangulaire verticale d'environ 13 colonnes × 15 lignes.
- Chaque caractère ASCII décrit une cellule.
- `#` est un mur, `.` un couloir à point, espace un couloir vide.
- `H` est un cœur, `L` une lettre, `S` un crâne.
- `P` est le départ, `E` la boîte centrale et `V` le légume central.
- `-` représente une porte à barre horizontale et `|` une porte à barre verticale.

## Joueur

- Le joueur avance dans sa direction souhaitée et s'arrête devant un obstacle.
- Une porte bloquée est poussée et pivote de 90 degrés quand elle appartient au joueur.
- Une porte occupée par un ennemi ne peut pas pivoter.
- Les ennemis ne poussent pas les portes.
- Toucher un ennemi ou un crâne fait perdre une vie.

## Collectibles

- Point : 10 points.
- Cœur : 100 points multipliés par le multiplicateur courant, puis montée du multiplicateur.
- Multiplicateurs : ×1, ×2, ×3, ×5, plafonné à ×5.
- Lettres : progression déterministe dans les mots `SPECIAL` et `EXTRA`.
- `EXTRA` complété ajoute une vie ; `SPECIAL` complété ajoute trois vies.
- Après complétion, la progression du mot est remise à zéro.
- Le légume apparaît après trois ennemis relâchés et donne une valeur croissante par niveau.
- Ramasser le légume fige les ennemis pendant 300 ticks ; ils restent mortels au contact.

## Ennemis

- Ils démarrent dans la boîte centrale et sont relâchés toutes les 300 ticks par défaut.
- L'intervalle diminue au niveau supérieur, avec un minimum de 180 ticks.
- Les phases de poursuite et de patrouille durent 300 ticks chacune.
- Les ennemis ne traversent pas une porte fermée sur leur axe.
- Ils peuvent faire demi-tour uniquement lorsqu'ils sont bloqués ou au changement de phase.
- Au moins trois stratégies sont prévues : poursuite, interception et hasard pondéré.

## Vies et progression

- Trois vies au départ.
- La séquence de mort dure 120 ticks avant de replacer le joueur au départ.
- Les ennemis retournent dans la boîte après une mort ; les collectibles déjà pris restent pris.
- Le niveau est terminé quand tous les points et tous les cœurs ont été ramassés.
- `level_01.txt` est réutilisé avec une difficulté plafonnée et progressivement renforcée.
- `max_ticks_per_episode` peut arrêter une partie en état tronqué.

## Valeurs par défaut

Les valeurs numériques ci-dessous sont centralisées dans `src/ladybug/config.py` :

- Taille de cellule : 16 sous-unités.
- Logique : 60 ticks/s.
- Tolérance de virage : 4 sous-unités.
- Vitesse joueur : 4 sous-unités/tick.
- Vitesse ennemie initiale : 3 sous-unités/tick.
- Marge maximale de vitesse ennemie : 1 sous-unité/tick.
- Vies initiales : 3.
- Séquence de mort : 120 ticks.
- Score point/cœur : 10/100.
- Multiplicateurs cœur : 1, 2, 3, 5.
- Récompense lettre : 500.
- Bonus vies EXTRA/SPECIAL : 1/3.
- Relâchement légume : après 3 ennemis.
- Gel légume : 300 ticks.
- Valeurs légume : 100, 200, 300, 400, 500 selon le niveau.
- Intervalle relâchement ennemi : 300 ticks, minimum 180.
- Réduction d'intervalle par niveau : 12 ticks.
- Phases poursuite/patrouille : 300/300 ticks.
- Les crânes tuent le joueur ; les ennemis ne sont pas affectés par eux.

## Hypothèses provisoires

- `# TODO(validate):` signifie qu'une valeur simple a été choisie sans donnée externe.
- `# TODO(validate): score attribué aux lettres : 500 points.`
- `# TODO(validate): le légume apparaît après 3 ennemis relâchés, plutôt qu'après un délai.`
- `# TODO(validate): les emplacements L suivent un cycle déterministe SPECIAL puis EXTRA.`
- `# TODO(validate): les valeurs exactes de vitesse, durée de gel et temporisation des ennemis seront ajustées au ressenti.`

## Phase 1 : format du niveau

- `data/levels/level_01.txt` contient une grille 13 × 15.
- Chaque ligne représente une rangée et doit avoir exactement la même longueur.
- Les caractères validés sont `#`, espace, `.`, `H`, `L`, `S`, `P`, `E`, `V`, `-` et `|`.
- Les portes `-` et `|` conservent leur orientation initiale jusqu'à leur implémentation gameplay.
- Toutes les cellules de couloir doivent être atteignables depuis `P`.
- Le niveau livré est symétrique gauche/droite.

### Erreurs de chargement

`LevelFormatError` indique le fichier, la ligne et la colonne concernés pour les caractères inconnus, largeurs incohérentes, marqueurs manquants ou cellules déconnectées.

## Phase 2 : mouvement du joueur

- Le joueur se déplace en sous-unités entières, avec un accumulateur de vitesse.
- Les virages demandés sont appliqués au centre ou dans la tolérance configurable.
- Une action opposée provoque immédiatement un demi-tour.
- Une porte horizontale bloque les mouvements verticaux; une porte verticale bloque les mouvements horizontaux.
- Une approche bloquée pousse la porte pour ouvrir l’axe d’approche.
- Une approche sur l’axe déjà libre traverse la porte sans la faire pivoter.
- Une porte contenant un ennemi bloque le joueur et ne pivote pas.

## Phase 2B : portes tournantes jumelées

- Le niveau 23 × 23 utilise des portes vertes adjacentes par paires.
- Toucher une extrémité d'une paire pivote simultanément ses deux membres de 90 degrés.
- Une porte jumelée reste bloquée si l'une de ses cellules est occupée par un ennemi.
- Les rotations conservent l'ensemble lié entre les membres de la paire.

## Murs fins entre les cellules

- Après la grille, une ligne `---` puis une seconde grille de mêmes dimensions (facultatif).
- `.` : aucun mur ; `|` : mur à droite de la cellule ; `_` : mur en bas ; `L` : les deux.
- Un mur bloque uniquement le passage par ce côté, dans les deux sens.

## Portes sur plot

- Troisième grille facultative, après une seconde ligne `---`.
- `-` ou `|` : porte horizontale ou verticale centrée sur le coin bas droit de la cellule.
- Pousser un bras fait pivoter la porte de 90 degrés.

## Phase 3 : score et progression (sans ennemis)

- TODO(validate) : une lettre commune (E, A) compte pour SPECIAL et EXTRA ; les lettres suivent le cycle `SPECIALXTR`.
- TODO(validate) : le légume apparaît après 900 ticks, au « V » ou à défaut dans la boîte centrale.
- TODO(validate) : un crâne disparaît après avoir coûté une vie.
- TODO(validate) : le multiplicateur est conservé d'un niveau à l'autre et remis à zéro à la mort.
- TODO(validate) : récompense = points gagnés × `score_scale` / 100, moins pénalités, plus bonus de niveau.
- `ENEMY_RELEASED` n'est pas encore émis ; le gel est compté mais sans effet.

## Phase 4 : ennemis et mort

- La coccinelle avance en continu ; une direction reste demandée jusqu'à la suivante.
- Une vitesse vaut `valeur / speed_divisor` sous-unités par tick (joueur 4/4, ennemis 3/4).
- Chaque phase de patrouille (coins) précède une phase de poursuite.
- TODO(validate) : contact sous 8 sous-unités ; +1 de vitesse toutes les 30 s, plafonnée.
- TODO(validate) : le gel suspend aussi le minuteur de relâche et les phases.
- Une porte ne pivote pas si un ennemi est à cheval sur l'une de ses cases.
