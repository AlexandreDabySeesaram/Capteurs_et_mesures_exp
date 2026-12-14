"""Images de synthèse réalistes du lab 2, rendues avec Blender (Cycles).

    python generer_images.py traction   # essai de traction : référence + 6 paliers d'effort
    python generer_images.py trou       # plaque trouée : référence + 6 niveaux de contrainte
    python generer_images.py apercu     # un seul rendu rapide de chaque scène, pour régler la scène

Produit marimo/public/essai_traction.npz et marimo/public/plaque_trouee.npz, au format des images réelles
du notebook (images, forces, largeur_mm, epaisseur_mm, roi), plus les valeurs vraies utilisées pour les fabriquer.
Le mouchetis est peint sur la configuration de référence (texture), puis l'éprouvette maillée est déformée
par le champ imposé : la caméra « voit » le mouchetis transporté, avec le flou, l'éclairage et le bruit d'un vrai rendu.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ICI = Path(__file__).resolve().parent
PUBLIC = ICI.parents[1] / "marimo" / "public"
BLENDER = "/opt/homebrew/bin/blender"

E, NU = 210.0, 0.30  # GPa, -
COMMUN = dict(exposition=-1.6, largeur_px=480, hauteur_px=300, surechantillonnage=2, focale_mm=100, E=E, nu=NU, epaisseur_mm=2.0)


def texture_mouchetis(chemin, L, larg, mm_par_texel, taille_mm, graine):
    """Mouchetis de peinture : bruit blanc lissé puis contrasté (comme generer_speckle du notebook), albédo 0,04 à 0,80."""
    nx, ny = int(round(L / mm_par_texel)), int(round(larg / mm_par_texel))
    rng = np.random.default_rng(graine)
    b = ndimage.gaussian_filter(rng.standard_normal((ny, nx)).astype(np.float32), taille_mm / mm_par_texel)
    b = (b - b.mean()) / b.std()
    f = 0.5 + 0.5 * np.tanh(1.6 * b)
    f = 0.04 + 0.76 * f + 0.015 * rng.standard_normal(f.shape)  # grain de la peinture
    Image.fromarray(np.clip(f * 65535, 0, 65535).astype(np.uint16)).save(chemin)


def rendre(params, dossier):
    """Rend toutes les étapes, plus une seconde image de référence (autre tirage du bruit) pour mesurer le bruit du rendu.
    Renvoie (images, écart-type du bruit d'une image)."""
    params = dict(params, etapes=params["etapes"] + [params["etapes"][0]])
    fichier = Path(dossier) / "parametres.json"
    fichier.write_text(json.dumps(params))
    subprocess.run([BLENDER, "-b", "-P", str(ICI / "scene_essai.py"), "--", str(fichier)], check=True,
                   stdout=None if "-v" in sys.argv else subprocess.DEVNULL)
    q = params["surechantillonnage"]
    images = []
    for k in range(len(params["etapes"])):
        im = np.asarray(Image.open(Path(dossier) / f"rendu_{k:03d}.png"), dtype=np.float64) / 65535
        h, w = im.shape
        images.append(im.reshape(h // q, q, w // q, q).mean(axis=(1, 3)))  # pixel du capteur = moyenne de q x q pixels rendus
    images = np.array(images)
    return images[:-1], float(np.std(images[-1] - images[0]) / np.sqrt(2))


def traction(apercu=False):
    mm_par_px = 0.06
    p = dict(COMMUN, exposition=-2.6, cas="traction", mm_par_px=mm_par_px, longueur_mm=90.0, largeur_mm=10.0, x_mors_mm=12.5,
             echantillons=32 if apercu else 384)
    F_max, largeur, ep = 8.0, p["largeur_mm"], p["epaisseur_mm"]
    forces = F_max * np.arange(1, 7) / 6 if not apercu else np.array([F_max])  # kN
    exx = forces / (largeur * ep) / E
    etapes = [dict(exx=0.0, translation_px=[0.0, 0.0])]
    etapes += [dict(exx=float(e), translation_px=[4.0 * F / F_max, -2.0 * F / F_max]) for e, F in zip(exx, forces)]
    p["etapes"] = etapes
    with tempfile.TemporaryDirectory() as d:
        p["texture"] = str(Path(d) / "mouchetis.png")
        p["dossier"] = d
        texture_mouchetis(p["texture"], p["longueur_mm"], largeur, 0.01, 1.5 * mm_par_px, graine=0)
        images, bruit = rendre(p, d)
    demi = largeur / 2 / mm_par_px
    cx, cy = (p["largeur_px"] - 1) / 2, (p["hauteur_px"] - 1) / 2
    roi = (int(cx - 130), int(cy - demi + 15), int(cx + 130), int(cy + demi - 15))
    return images, dict(images=images, forces=1000 * forces, largeur_mm=largeur, epaisseur_mm=ep, roi=np.array(roi),
                        E_vrai=E, nu_vrai=NU, deformation_vraie=exx, mm_par_px=mm_par_px, bruit_rendu=bruit)


def trou(apercu=False):
    mm_par_px = 0.1
    a_px = 30.0
    p = dict(COMMUN, exposition=-3.2, cas="trou", mm_par_px=mm_par_px, longueur_mm=110.0, largeur_mm=28.0, x_mors_mm=26.0, rayon_px=a_px,
             echantillons=32 if apercu else 384)
    S = np.arange(1, 7) * 0.05 if not apercu else np.array([0.3])  # GPa
    etapes = [dict(S=0.0, translation_px=[0.0, 0.0])]
    etapes += [dict(S=float(s), translation_px=[1.5 * s / 0.15, -0.8 * s / 0.15]) for s in S]
    p["etapes"] = etapes
    with tempfile.TemporaryDirectory() as d:
        p["texture"] = str(Path(d) / "mouchetis.png")
        p["dossier"] = d
        texture_mouchetis(p["texture"], p["longueur_mm"], p["largeur_mm"], 0.012, 1.5 * mm_par_px, graine=3)
        images, bruit = rendre(p, d)
    centre = ((p["largeur_px"] - 1) / 2, (p["hauteur_px"] - 1) / 2)
    return images, dict(images=images, contraintes=S, rayon_px=a_px, centre_px=np.array(centre), E_vrai=E, nu_vrai=NU,
                        mm_par_px=mm_par_px, largeur_mm=p["largeur_mm"], epaisseur_mm=p["epaisseur_mm"], bruit_rendu=bruit)


def enregistrer(nom, donnees):
    """Images en entiers 16 bits (le notebook les renormalise), le reste tel quel."""
    d = dict(donnees)
    d["images"] = np.round(np.clip(d["images"], 0, 1) * 65535).astype(np.uint16)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PUBLIC / nom, **d)
    print(nom, (PUBLIC / nom).stat().st_size // 1024, "ko")


if __name__ == "__main__":
    cas = sys.argv[1] if len(sys.argv) > 1 else "tout"
    if cas == "apercu":
        for f, nom in ((traction, "traction"), (trou, "trou")):
            ims, _ = f(apercu=True)
            Image.fromarray((np.clip(ims[-1], 0, 1) * 255).astype(np.uint8)).save(ICI / f"apercu_{nom}.png")
    if cas in ("traction", "tout"):
        enregistrer("essai_traction.npz", traction()[1])
    if cas in ("trou", "tout"):
        enregistrer("plaque_trouee.npz", trou()[1])
