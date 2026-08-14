# polygons_lines_high_res_all_tooth.py

Génère une carte du monde selon une projection personnalisée obtenue par
rotation du globe, en combinant :

- les polygones des pays (frontières + remplissage) issus de Natural Earth
  (via Cartopy, résolution 10m),
- un tracé de côtes haute résolution lu depuis un fichier texte,
- des marqueurs de points d'intérêt ("Machines", "Cités", "Hubs"),
- l'équateur et les cercles polaires,
- une forme décorative ("la Dent") construite en déformant une île de
  Nouvelle-Zélande.

Le résultat est affiché à l'écran et sauvegardé dans
`rotated_map_Machines_Cities_Hubs_Dent_polygons.png`.

## Principe de la projection

Le globe terrestre `E0` (longitude/latitude standard) subit deux rotations
successives, appliquées à chaque point `(lon, lat)` converti en coordonnées
cartésiennes 3D :

1. **`anglex`** (-40° par défaut) : rotation autour de l'axe passant par
   (longitude 0, latitude 0), donnant une terre intermédiaire `E1`.
2. **`anglez`** (7.5° par défaut) : rotation de `E1` autour de son propre axe
   des pôles, donnant la terre finale `E2`.

Ces deux constantes sont définies en tête de fichier et peuvent être
modifiées pour obtenir une autre orientation.

Deux variantes de rotation sont utilisées selon le besoin :

- `rotate(lon, lat, anglex, anglez)` : rotation point par point, avec un
  résultat toujours ramené dans `]-180°, 180°]` (utilisée pour les
  marqueurs).
- `unwrapped_rotate(lons, lats, anglex, anglez)` : rotation d'une ligne
  entière en maintenant la continuité des longitudes (sans saut à ±180°),
  nécessaire pour pouvoir ensuite découper proprement les polygones qui
  traversent l'antiméridien (`process_polygon1` / `process_polygon2`).

## Fichier d'entrée

`high_res_coastline.txt` contient une suite de tracés de côtes, chacun
précédé d'un marqueur `LINE` ou `MULTILINE`, suivi de lignes `lon,lat`
(un point par ligne). Il est lu par `read_feature_file`.

## Dépendances

Définies dans `pyproject.toml` (installation via `uv sync` ou `pip`) :

- `cartopy>=0.25.0` (accès aux données Natural Earth)
- `matplotlib>=3.10.6`
- `numpy>=2.3.3`
- `shapely>=2.1.1` (géométries, découpe des polygones à l'antiméridien)

Python >= 3.13 requis.

## Utilisation

```bash
uv run polygons_lines_high_res_all_tooth.py
```

ou, dans l'environnement virtuel activé :

```bash
python polygons_lines_high_res_all_tooth.py
```

Le fichier `high_res_coastline.txt` doit être présent dans le répertoire
courant. La première exécution peut télécharger les données Natural Earth
(mise en cache par Cartopy).

## Principales fonctions

| Fonction | Rôle |
|---|---|
| `extract_country_multipolygon` | Extrait le `MultiPolygon` Shapely d'un pays depuis Natural Earth |
| `rotate_multipolygon` | Applique la rotation à un `MultiPolygon` pays et découpe les parties dépassant ±180° de longitude |
| `process_polygon1` / `process_polygon2` | Découpent un polygone à l'antiméridien (180° / -180°) et replient la partie qui dépasse |
| `visualize_multipolygon` | Dessine un `MultiPolygon` (contours + trous), en ignorant les polygones trop petits (`seuil`) |
| `read_feature_file` | Lit les lignes de côtes haute résolution depuis le fichier texte |
| `split_line` | Coupe une ligne de côte quand deux points consécutifs sont trop éloignés (évite les segments parasites) |
| `smooth` | Supprime les points trop rapprochés d'une ligne (lissage) |
| `check_size` | Filtre les segments dont l'étendue (bounding box) est inférieure à un seuil |
| `put_marker` | Place un marqueur (avec texte) sur la carte, en tenant compte de la rotation |
| `save_map` | Sauvegarde la figure Matplotlib en PNG |

## Sortie

- Fenêtre Matplotlib affichant la carte.
- Fichier image `rotated_map_Machines_Cities_Hubs_Dent_polygons.png`
  (600 dpi, fond blanc).
