#!/bin/sh
# Régénère les vidéos synthétiques du lab 1 (Blender + ffmpeg) et les archives lues par les notebooks.
# À lancer depuis la racine du dépôt : sh labs/lab01_tracking/Resources/videos_synthetiques/generer.sh
set -e
ICI=labs/lab01_tracking/Resources/videos_synthetiques
PUBLIC=labs/lab01_tracking/marimo/public

rendre () {  # rendre <nom> <options de scenes_blender.py>
  NOM=$1; shift
  blender -b -P "$ICI/scenes_blender.py" -- "$@" --sortie "$ICI/rendus/$NOM"
  ffmpeg -v error -y -framerate 60 -i "$ICI/rendus/$NOM/frame_%04d.png" -pix_fmt yuv420p -crf 20 "$ICI/$NOM.mp4"  # aperçu
}

rendre poutre  --scene poutre
rendre pendule --scene pendule
for D in 45 70; do
  rendre pendule_$D --scene pendule --angle $D
done
for A in 20 45 70 95; do
  rendre cycloide_$A --scene cycloide --amplitude 0.$A
done

# Archives pour les notebooks (bruit de capteur ajouté ici)
python tools/video_vers_zip.py "$ICI/rendus/poutre"  "$PUBLIC/tp1_poutre.zip"  --gris --bruit 3
python tools/video_vers_zip.py "$ICI/rendus/pendule" "$PUBLIC/tp1_pendule.zip" --bruit 4 --largeur 480 --duree 6
for D in 45 70; do
  python tools/video_vers_zip.py "$ICI/rendus/pendule_$D" "$PUBLIC/tp1_pendule_$D.zip" --bruit 4 --largeur 480 --duree 6
done
for A in 20 45 70 95; do
  python tools/video_vers_zip.py "$ICI/rendus/cycloide_$A" "$PUBLIC/tp2_huygens_$A.zip" --bruit 4 --qualite 6
done
