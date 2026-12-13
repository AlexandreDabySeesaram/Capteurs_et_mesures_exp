# Vidéos synthétiques du lab 1

En attendant les vidéos filmées, les TP utilisent des vidéos rendues avec Blender (5.0), toutes à 60 images/s :

| Vidéo | Contenu | Archive lue par le notebook |
|---|---|---|
| `poutre.mp4` (TP 1, partie A) | Lame encastrée de 30 cm vibrant en flexion (mode 1 à 4 Hz, mode 2 à 25,1 Hz, amortis), fond blanc, niveaux de gris, 640 × 360, 6 s | `marimo/public/tp1_poutre.zip` |
| `pendule.mp4`, `pendule_45.mp4`, `pendule_70.mp4` (TP 1, partie B) | Pendule à boule rouge lâché à 15°, 45° et 70° (cadrage plus large au-delà de 20°), devant un mur clair, couleur, 640 × 360, 8 s | `marimo/public/tp1_pendule.zip`, `tp1_pendule_45.zip`, `tp1_pendule_70.zip` |
| `cycloide_20.mp4` … `cycloide_95.mp4` (TP 2) | Pendule de Huygens : fil de 40 cm enroulé sur deux joues cycloïdales, masse en laiton devant des joues en bois de même teinte (un masque de couleur échoue), quatre amplitudes (20, 45, 70 et 95 % du maximum), couleur, 854 × 480, 4 s | `marimo/public/tp2_huygens_20.zip` … `_95.zip` |

Les mouvements sont calculés, pas animés à la main : superposition des deux premiers modes d'une poutre encastrée-libre,
équation du pendule pesant non linéaire (RK4), et pour le pendule de Huygens enroulement exact du fil sur les cycloïdes
($s'' = -(g/4a)\,s$, période $2\pi\sqrt{L/g}$ quelle que soit l'amplitude).
Les paramètres physiques et l'étalonnage sont dans le `video.json` de chaque archive. Un bruit de capteur est ajouté lors de la fabrication de l'archive.

- `scenes_blender.py` : les trois scènes, la physique et le rendu (paramètres dans chaque fonction `scene_*`).
- `generer.sh` : régénère tout depuis la racine du dépôt (`sh labs/lab01_tracking/Resources/videos_synthetiques/generer.sh`, environ 5 minutes).
- `blend/poutre.blend`, `blend/pendule.blend`, `blend/pendule_45.blend` …, `blend/cycloide_20.blend` … : scènes animées, à ouvrir dans Blender (enregistrées à chaque rendu ; `--sans-rendu` les régénère seules en quelques secondes). Ignorées par git.
- `rendus/` : images PNG intermédiaires, ignorées par git (peuvent être supprimées).

Pour passer aux vraies vidéos, voir la section « Vidéos » de `tools/README_marimo.md`.
