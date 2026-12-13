"""Convertit une vidéo (ou un dossier d'images) en archive lisible par les notebooks marimo.

OpenCV et Pillow dans le navigateur (Pyodide) ne décodent pas le MP4 : les notebooks lisent
donc une archive ZIP d'images JPEG, accompagnée d'un fichier video.json :

    video.json     {"fps": ..., "metres_par_pixel": ... ou null, "source": ..., ...}
    frame_0001.jpg
    frame_0002.jpg
    ...

Nécessite ffmpeg (et ffprobe) dans le PATH.

Exemples (depuis la racine du dépôt) :
    # Vidéo réelle filmée au téléphone, pour le TP 1 (niveaux de gris, 640 px de large, 6 s à partir de 2 s)
    python tools/video_vers_zip.py ma_video.mp4 labs/lab01_tracking/marimo/public/tp1_poutre.zip \\
        --gris --largeur 640 --debut 2 --duree 6 --metres-par-pixel 0.0006

    # Rendu Blender (dossier de PNG + parametres.json), pour le TP 2
    python tools/video_vers_zip.py labs/lab01_tracking/Resources/videos_synthetiques/rendus/cycloide \\
        labs/lab01_tracking/marimo/public/tp2_huygens.zip --bruit 4

Options utiles :
    --fps F               fréquence d'images (lue automatiquement dans une vidéo ou dans parametres.json)
    --metres-par-pixel C  étalonnage dans le plan du mouvement, à la résolution d'origine
                          (corrigé automatiquement si --largeur change la taille)
    --bruit S             ajoute un bruit de capteur (amplitude S en niveaux de gris, 0 = aucun)
    --qualite Q           qualité JPEG de ffmpeg, de 2 (meilleure) à 31 (défaut 4)
"""

import argparse
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path


def sonder(video):
    """Largeur, hauteur et fps d'une vidéo, via ffprobe."""
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    ).stdout
    flux = json.loads(sortie)["streams"][0]
    num, den = flux["r_frame_rate"].split("/")
    return int(flux["width"]), int(flux["height"]), float(num) / float(den)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entree", type=Path, help="fichier vidéo, ou dossier d'images frame_*.png")
    ap.add_argument("sortie", type=Path, help="archive .zip à écrire")
    ap.add_argument("--fps", type=float)
    ap.add_argument("--metres-par-pixel", type=float)
    ap.add_argument("--gris", action="store_true", help="convertir en niveaux de gris")
    ap.add_argument("--largeur", type=int, help="redimensionner à cette largeur (pixels)")
    ap.add_argument("--debut", type=float, default=0.0, help="début de l'extrait (s)")
    ap.add_argument("--duree", type=float, help="durée de l'extrait (s)")
    ap.add_argument("--bruit", type=float, default=0.0)
    ap.add_argument("--qualite", type=int, default=4)
    ap.add_argument("--source", help="description de la vidéo (affichée dans le notebook)")
    args = ap.parse_args()

    infos = {}
    if args.entree.is_dir():
        images = sorted(args.entree.glob("frame_*.png"))
        if not images:
            raise SystemExit(f"Aucune image frame_*.png dans {args.entree}")
        params = args.entree / "parametres.json"
        if params.exists():
            infos = json.loads(params.read_text(encoding="utf-8"))
        fps = args.fps or infos.get("fps")
        if fps is None:
            raise SystemExit("Précisez --fps pour un dossier d'images.")
        largeur_origine = int(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", str(images[0])],
            check=True, capture_output=True, text=True).stdout.strip())
        entree_ffmpeg = ["-framerate", str(fps), "-start_number", images[0].stem.split("_")[-1],
                         "-i", str(args.entree / "frame_%04d.png")]
    else:
        largeur_origine, _, fps_video = sonder(args.entree)
        fps = args.fps or fps_video
        entree_ffmpeg = ["-i", str(args.entree)]

    mpp = args.metres_par_pixel if args.metres_par_pixel is not None else infos.get("metres_par_pixel")

    filtres = []
    if args.largeur:
        filtres.append(f"scale={args.largeur}:-2:flags=area")
        if mpp is not None:
            mpp *= largeur_origine / args.largeur
    if args.bruit > 0:
        filtres.append(f"noise=alls={args.bruit:g}:allf=t")
    if args.gris:
        filtres.append("format=gray")

    commande = ["ffmpeg", "-v", "error", "-y"]
    if args.debut:
        commande += ["-ss", str(args.debut)]
    commande += entree_ffmpeg
    if args.duree:
        commande += ["-t", str(args.duree)]
    if filtres:
        commande += ["-vf", ",".join(filtres)]
    commande += ["-q:v", str(args.qualite)]

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(commande + [str(Path(tmp) / "frame_%04d.jpg")], check=True)
        jpgs = sorted(Path(tmp).glob("frame_*.jpg"))
        largeur, hauteur = (int(v) for v in subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(jpgs[0])],
            check=True, capture_output=True, text=True).stdout.strip().split(","))

        meta = {
            "fps": fps,
            "metres_par_pixel": mpp,
            "source": args.source or infos.get("source") or args.entree.name,
            "n_images": len(jpgs),
            "largeur": largeur,
            "hauteur": hauteur,
            "gris": bool(args.gris),
        }
        if "physique" in infos:
            meta["physique"] = infos["physique"]

        args.sortie.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.sortie, "w", compression=zipfile.ZIP_STORED) as z:  # JPEG déjà compressé
            z.writestr("video.json", json.dumps(meta, indent=2, ensure_ascii=False))
            for j in jpgs:
                z.write(j, j.name)

    taille = args.sortie.stat().st_size / 1e6
    print(f"{args.sortie} : {len(jpgs)} images {largeur}×{hauteur}, {fps:g} images/s, {taille:.1f} Mo")
    if mpp is None:
        print("Attention : pas d'étalonnage (--metres-par-pixel) ; les notebooks travailleront en pixels.")


if __name__ == "__main__":
    main()
