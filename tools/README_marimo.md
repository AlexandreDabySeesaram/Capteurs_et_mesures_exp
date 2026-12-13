# Notebooks marimo à compléter (navigateur, sans installation)

## Organisation (exemple du lab 1)

| Chemin | Rôle |
|---|---|
| `labs/lab01_tracking/marimo/lab.json` | Titre du lab et liste des notebooks (ordre, titres, descriptions de la page d'accueil). |
| `labs/lab01_tracking/marimo/maitres/` | **Les seuls notebooks à éditer** : solution + consignes étudiant entre marqueurs `# >>> ETUDIANT` / `# >>> SOLUTION`. |
| `labs/lab01_tracking/marimo/public/` | Données lues par les notebooks : `tp1_poutre.zip`, `tp1_pendule.zip` (et `_45`, `_70`) et `tp2_huygens_20.zip` … `tp2_huygens_95.zip` (images JPEG + `video.json`), voir « Vidéos » plus bas. |
| `labs/lab01_tracking/marimo/notebooks/`, `solutions/` | Versions étudiant et corrigés, générées. |
| `labs/lab01_tracking/marimo/site/` | Site étudiant généré, publié par Quarto. |
| `labs/lab01_tracking/marimo/site_solutions/` | Site des corrigés, généré, **jamais publié** par Quarto. |
| `tools/build_marimo.py` | Génère tout ce qui précède, pour un lab ou pour tous. |
| `tools/accueil_modele.html` | Modèle de la page d'accueil d'un lab (consignes de travail et de rendu pour les étudiants). |

Les originaux du lab 1 (`marimo_tracking.py`, `numpy_tracking.py`, `jup_tracking.ipynb`) sont dans `labs/lab01_tracking/` et ne sont pas modifiés
(lancez-les depuis ce dossier pour que les chemins `Resources/...` fonctionnent).

## Regénérer et publier

```bash
pip install marimo   # une fois
python tools/build_marimo.py --site --site-solutions     # tous les labs
python tools/build_marimo.py labs/lab01_tracking --site  # un seul lab
quarto preview                                           # vérification locale
quarto publish gh-pages
```

Pour tester un site seul : `python -m http.server --directory labs/lab01_tracking/marimo/site 8000`.
Le site doit être servi en HTTP (pas ouvert en `file://`). Seuls `labs/*/marimo/site/` sont copiés dans le site Quarto :
maîtres, solutions et `site_solutions/` ne sont ni rendus ni publiés.

Nouveau lab : voir `labs/_modele/README.md`.

## Adaptations par rapport aux notebooks d'origine

- Traduction en français.
- **TP 2 (OpenCV)** : le tracker CSRT n'existe pas dans OpenCV pour Pyodide (4.11, sans modules contrib ; KCF non plus, MIL perd le pendule).
  Le suivi utilise donc la corrélation de motif (`cv2.matchTemplate`, `TM_CCOEFF_NORMED`), qui donne les mêmes positions que CSRT à 4 px près sur cette vidéo.
  Les quatre vidéos du pendule de Huygens (quatre amplitudes) sont lues depuis `public/tp2_huygens_*.zip`, au choix dans une liste ; un tableau de synthèse (période et incertitude en fonction de l'amplitude, test de compatibilité) se remplit au fil des vidéos analysées. La masse est en laiton devant des joues de même teinte : une cellule montre l'échec du masque de couleur, qui justifie la corrélation de motif.
- **TP 1 (NumPy)** : les vidéos ne sont plus générées dans le notebook. Partie A (échantillonnage temporel, propagation d'incertitude) : lame qui vibre (`tp1_poutre.zip`), position dans une colonne de pixels, passages à zéro, raideur en flexion $EI$ et budget d'incertitude ; la longueur libre et la masse de la lame sont dans la cellule « mesures annexes », à remplacer par les vraies mesures. Partie B (résolution spatiale) : pendule à boule rouge lâché à trois amplitudes (`tp1_pendule.zip`, `_45`, `_70`, au choix dans une liste), masque de couleur, barycentre, période et amplitude, tableau de synthèse période / amplitude. Le TODO 1 (`sous_echantillonner`) dégrade les deux vidéos en temps et en espace ; l'étude de sensibilité (3e colonne) compare la trajectoire à chaque facteur spatial à celle de la vidéo complète.
- TODO avec indices dépliables, et cellules de vérification automatique (✅ / ❌) quand c'est possible.

## Vidéos

Les notebooks ne décodent pas le MP4 dans le navigateur : ils lisent une archive ZIP d'images JPEG accompagnée d'un `video.json`
(`fps`, `metres_par_pixel`, `source`). `tools/video_vers_zip.py` fabrique cette archive à partir d'une vidéo ou d'un dossier d'images.
Pour remplacer une vidéo synthétique du lab 1 par une vraie, il suffit d'écraser l'archive, par exemple :

```bash
python tools/video_vers_zip.py lame.mp4    labs/lab01_tracking/marimo/public/tp1_poutre.zip  --gris --largeur 640 --debut 2 --duree 6 --metres-par-pixel 0.0006
python tools/video_vers_zip.py pendule.mp4 labs/lab01_tracking/marimo/public/tp1_pendule.zip --largeur 640 --duree 8
python tools/video_vers_zip.py huygens_petite_amplitude.mp4 labs/lab01_tracking/marimo/public/tp2_huygens_20.zip --largeur 854 --duree 4   # idem pour _45, _70, _95
```

(ou de changer `FICHIER_POUTRE`, `FICHIER_PENDULE` ou le dictionnaire `VIDEOS` du TP 2 dans le maître, par exemple pour avoir plus ou moins de vidéos).
La partie B du TP 1 suppose une tache **rouge** ; le TP 2 utilise la longueur du fil (`physique.longueur_fil_m` dans `video.json`) pour la comparaison d'isochronisme, à ajouter à la main dans le JSON pour une vraie vidéo. Les vidéos synthétiques actuelles sont rendues avec Blender :
voir `labs/lab01_tracking/Resources/videos_synthetiques/README.md`.

## Ce que build.py corrige dans l'export marimo (version 0.25.2)

- `auto_instantiate` forcé à `true` : sinon les cellules ne s'exécutent pas à l'ouverture.
- Export avec une configuration marimo vierge : votre `~/.config/marimo/marimo.toml` n'est pas embarqué dans le site.
- **Sauvegarde** : par défaut, un notebook html-wasm recharge toujours l'énoncé d'origine (les modifications sont perdues au rechargement).
  Un petit script ajouté à chaque page recopie le code enregistré par l'étudiant (`Ctrl/Cmd + S`) dans le `localStorage` du navigateur, propre à chaque TP,
  et le recharge à l'ouverture suivante. `?reinitialiser` à la fin de l'adresse efface cette sauvegarde.
  Elle reste locale au navigateur : les étudiants doivent télécharger leur `.py` (menu ☰ → Export… → Python) pour le rendre.

À revérifier si vous changez de version de marimo (le script de sauvegarde dépend de son comportement interne).

## Couleurs ENSTA

Palette commune : marine `#170F39`, bleu `#3A46F5` (bleu éclairci `#8C94FF` en mode sombre).
Elle est définie dans `assets/style_site.scss` / `style_site_dark.scss` (site Quarto), `tools/accueil_modele.html`
(page d'accueil de chaque lab) et `tools/marimo_ensta.css` (injecté dans chaque notebook par `build_marimo.py`).
