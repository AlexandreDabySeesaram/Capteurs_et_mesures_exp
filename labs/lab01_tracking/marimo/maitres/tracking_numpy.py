# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "numpy",
#     "pillow",
#     "plotly",
# ]
# ///
# FICHIER MAÎTRE : contient à la fois la solution et la version étudiant.
# Les blocs "# >>> SOLUTION ... # <<< SOLUTION" sont retirés de la version étudiant,
# les blocs "# >>> ETUDIANT ... # <<< ETUDIANT" (commentés) y sont décommentés.
# Ne pas distribuer ce fichier : lancer `python tools/build_marimo.py` (depuis la racine du dépôt).

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="columns")


@app.cell(column=0)
def _():
    import marimo as mo
    import asyncio
    import io
    import json
    import time
    import zipfile
    import numpy as np
    import plotly.graph_objects as go
    import PIL.Image

    return PIL, asyncio, go, io, json, mo, np, time, zipfile


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Mesurer une vibration et une oscillation avec NumPy

    Une caméra est un capteur qui **échantillonne** : dans le temps (les images) et dans l'espace (les pixels).
    Dans ce notebook, on post-traite des vidéos avec de simples opérations **NumPy** sur les tableaux de pixels,
    pour remonter à des grandeurs physiques et estimer la qualité de la mesure.

    * **Partie A** (cette colonne) : une **lame encastrée qui vibre**. On repère la lame dans une seule colonne de pixels,
      on mesure sa fréquence propre par les passages à zéro et on en déduit sa **raideur en flexion**, avec son incertitude.
      Thèmes : **échantillonnage temporel** et **propagation des incertitudes**.
    * **Partie B** (deuxième colonne) : un **pendule à boule rouge**, suivi par un **masque de couleur**. On mesure sa période
      et son amplitude pour trois lâchers et on vérifie que la période dépend de l'amplitude. Thème : **résolution spatiale**.
    * **Étude de sensibilité** (troisième colonne) : incertitude de position en fonction de la taille des pixels.

    Deux curseurs dégradent les vidéos en temps (moins d'images par seconde) et en espace (pixels plus gros) :
    ils permettent de voir directement l'influence de la caméra sur chaque mesure.

    /// admonition | Comment travailler dans ce notebook
    * Ce notebook tourne **entièrement dans votre navigateur** : rien à installer.
    * Il est organisé en **trois colonnes** (faites défiler horizontalement).
    * Les cellules marquées **TODO** sont à compléter. Cliquez sur « ::fa6-solid:lightbulb:: Indice » pour obtenir de l'aide.
    * Le notebook est *réactif* : quand vous modifiez une cellule et l'exécutez (`Ctrl/Cmd + Entrée`),
      toutes les cellules qui en dépendent sont ré-exécutées automatiquement.
    * Votre code est conservé dans le navigateur, mais pensez à **télécharger votre notebook**
      (enregistrez avec `Ctrl/Cmd + S`, puis menu ::fa6-solid:bars:: en haut à droite → *Export…* → *Python* → *Export notebook source*) pour le rendre.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Chargement des vidéos

    Chaque vidéo a été découpée à l'avance en images JPEG, regroupées dans une archive avec un petit fichier `video.json`
    qui donne la fréquence d'images `fps` et l'**étalonnage** `metres_par_pixel` (taille d'un pixel dans le plan du mouvement).

    * La vidéo de la lame est en **niveaux de gris** : tableau de forme `(n_images, hauteur, largeur)`, 0 = noir, 255 = blanc.
    * Les vidéos du pendule (partie B) sont en **couleur** : tableau de forme `(n_images, hauteur, largeur, 3)`,
      canaux rouge, vert, bleu (RVB). Elles sont chargées dans la partie B.

    *(Cette cellule est fournie, il n'y a rien à modifier.)*
    """)
    return


@app.cell
async def _(PIL, io, json, mo, np, zipfile):
    # Archives du dossier public/ (pour changer de vidéo : tools/video_vers_zip.py)
    FICHIER_POUTRE = "tp1_poutre.zip"

    async def lire_octets(chemin):
        """Lit un fichier, localement ou par le réseau (navigateur)."""
        try:
            from pyodide.http import pyfetch  # disponible uniquement dans le navigateur
        except ImportError:
            with open(chemin, "rb") as _f:
                return _f.read()
        _reponse = await pyfetch(str(chemin))
        return await _reponse.bytes()

    async def charger_video(fichier, mode):
        """Renvoie (video, infos) ; mode "L" pour les niveaux de gris, "RGB" pour la couleur."""
        _archive = zipfile.ZipFile(io.BytesIO(await lire_octets(mo.notebook_location() / "public" / fichier)))
        _infos = json.loads(_archive.read("video.json"))
        _noms = sorted(_nom for _nom in _archive.namelist() if _nom.endswith(".jpg"))
        _premiere = np.asarray(PIL.Image.open(io.BytesIO(_archive.read(_noms[0]))).convert(mode))
        _video = np.empty((len(_noms), *_premiere.shape), dtype=np.uint8)  # entiers 8 bits : 8 fois moins de mémoire que des flottants
        for _k, _nom in enumerate(_noms):
            _video[_k] = np.asarray(PIL.Image.open(io.BytesIO(_archive.read(_nom))).convert(mode))
        return _video, _infos

    def resume_video(nom, video, infos):
        """Une ligne de description d'une vidéo chargée."""
        _n, _h, _w = video.shape[:3]
        _c = infos.get("metres_par_pixel")
        _etal = f"1 pixel = {1000 * _c:.3f} mm" if _c else "pas d'étalonnage (positions en pixels)"
        return f"**{nom}** : {_n} images de {_w} × {_h} pixels à {infos['fps']:g} images/s ({_n / infos['fps']:.1f} s), {_etal}. *{infos.get('source', '')}*"

    video_poutre, infos_poutre = await charger_video(FICHIER_POUTRE, "L")
    mo.vstack([mo.md(resume_video("Lame", video_poutre, infos_poutre)), mo.image(video_poutre[0], width=330)])
    return charger_video, infos_poutre, resume_video, video_poutre


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Sous-échantillonnage en temps et en espace

    Pour comprendre l'influence de la caméra sur la mesure, on dégrade volontairement les vidéos :

    * **en temps**, on ne garde qu'**une image sur `pas_t`** : la fréquence d'images devient $f_e = \text{fps} / \texttt{pas\_t}$ ;
    * **en espace**, on regroupe les pixels par blocs de `facteur` × `facteur` et on remplace chaque bloc par sa **moyenne**
      (c'est ce que fait un capteur aux pixels plus gros : le *binning*). Un pixel de l'image réduite mesure alors
      `facteur` fois plus.

    ### TODO 1 : sous-échantillonner une vidéo

    Complétez la fonction `sous_echantillonner(video, pas_t, facteur)` qui renvoie la vidéo réduite, de forme
    `(n', h // facteur, w // facteur)` en niveaux de gris, ou `(n', h // facteur, w // facteur, 3)` en couleur.
    Si `h` ou `w` n'est pas un multiple de `facteur`, on ignore les dernières lignes ou colonnes.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("`video[::pas_t]` garde une image sur `pas_t` ; `video[:, :h2 * facteur, :w2 * facteur]` rogne les bords."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md(
                "Un tableau `(n, h2 * f, w2 * f)` remis en forme avec `.reshape(n, h2, f, w2, f)` range chaque bloc "
                "`f × f` dans les axes 2 et 4 : il suffit alors d'en faire la moyenne avec `.mean(axis=(2, 4))`."
            ),
            "::fa6-solid:lightbulb:: Indice 3": mo.md(
                "Pour traiter aussi la couleur, ajoutez à la nouvelle forme les dimensions restantes : "
                "`.reshape(n, h2, f, w2, f, *video.shape[3:])`."
            ),
        }
    )
    return


@app.cell
def _(np):
    def sous_echantillonner(video, pas_t, facteur):
        """Une image sur pas_t, et moyenne des pixels par blocs facteur x facteur."""
        video = np.asarray(video)
        # >>> ETUDIANT
        # # TODO 1
        # video_reduite = None
        # <<< ETUDIANT
        # >>> SOLUTION
        _v = video[::pas_t]
        _n, _h, _w = _v.shape[:3]
        _h2, _w2 = _h // facteur, _w // facteur
        _v = _v[:, : _h2 * facteur, : _w2 * facteur]
        video_reduite = _v.reshape(_n, _h2, facteur, _w2, facteur, *_v.shape[3:]).mean(axis=(2, 4))
        # <<< SOLUTION
        return video_reduite

    return (sous_echantillonner,)


@app.cell(hide_code=True)
def _(mo, np, sous_echantillonner):
    # Vérification automatique du TODO 1
    def _verifier():
        _v = np.arange(5 * 5 * 7, dtype=float).reshape(5, 5, 7)
        _attendu = np.array(
            [[[_v[t, 2 * i : 2 * i + 2, 2 * j : 2 * j + 2].mean() for j in range(3)] for i in range(2)] for t in (0, 3)]
        )
        try:
            _r = sous_echantillonner(_v, 3, 2)
            _rc = sous_echantillonner(np.stack([_v, 2 * _v, 3 * _v], axis=-1), 3, 2)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `sous_echantillonner` a levé une erreur : `{_e!r}`"), kind="danger")
        if _r is None:
            return mo.callout(mo.md("**TODO 1** pas encore complété."), kind="warn")
        if np.shape(_r) != _attendu.shape:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: Forme obtenue `{np.shape(_r)}`, attendue `{_attendu.shape}`."), kind="danger")
        if not np.allclose(_r, _attendu):
            return mo.callout(mo.md("::fa6-solid:xmark:: La forme est bonne, mais pas les valeurs : chaque pixel doit être la moyenne d'un bloc."), kind="danger")
        if np.shape(_rc) != (*_attendu.shape, 3) or not np.allclose(_rc[..., 2], 3 * _attendu):
            return mo.callout(mo.md("::fa6-solid:triangle-exclamation:: Correct en niveaux de gris, mais pas en couleur (voir l'indice 3)."), kind="warn")
        return mo.callout(mo.md("::fa6-solid:check:: `sous_echantillonner` est correct."), kind="success")

    _verifier()
    return


@app.cell(hide_code=True)
def _(np, sous_echantillonner):
    def reduire_video(video, pas_t, facteur):
        """Applique sous_echantillonner image par image et garde des entiers 8 bits (fourni).

        Traiter toute la vidéo d'un coup créerait un tableau de flottants trop gros pour la mémoire du navigateur.
        """
        return np.stack(
            [np.round(sous_echantillonner(video[_k : _k + 1], 1, facteur)[0]).astype(np.uint8) for _k in range(0, len(video), pas_t)]
        )

    return (reduire_video,)


@app.cell
def _(mo):
    # Curseurs de sous-échantillonnage (communs aux deux vidéos)
    pas_t = mo.ui.slider(1, 40, value=1, label="Pas temporel (une image sur…)", show_value=True)
    facteur = mo.ui.slider(steps=[1, 2, 3, 4, 6, 8, 12, 16], value=1, label="Facteur spatial (pixels regroupés)", show_value=True)
    return facteur, pas_t


@app.cell(hide_code=True)
def _(facteur, infos_poutre, mo, np, pas_t, reduire_video, sous_echantillonner, video_poutre):
    mo.stop(
        sous_echantillonner(video_poutre[:1], 1, 1) is None,
        mo.callout(mo.md("Complétez le **TODO 1** pour régler le sous-échantillonnage."), kind="warn"),
    )
    frames_poutre = reduire_video(video_poutre, pas_t.value, facteur.value)
    fe_poutre = infos_poutre["fps"] / pas_t.value  # fréquence d'images effective

    def taille_pixel(infos):
        """Taille d'un pixel de la vidéo réduite (m), ou None sans étalonnage."""
        _c = infos.get("metres_par_pixel")
        return None if _c is None else _c * facteur.value

    def agrandir(image):
        """Image réduite agrandie (pixels répétés) pour la comparer à l'originale."""
        return np.repeat(np.repeat(image, facteur.value, axis=0), facteur.value, axis=1).astype(np.uint8)

    mo.vstack(
        [
            mo.hstack([pas_t, facteur], justify="start", gap=2),
            mo.md(
                f"Lame : {frames_poutre.shape[0]} images de {frames_poutre.shape[2]} × {frames_poutre.shape[1]} pixels "
                f"à **{fe_poutre:.2f} images/s**. Les mêmes curseurs s'appliquent au pendule (partie B)."
            ),
            mo.image(agrandir(frames_poutre[0]), width=330),
        ]
    )
    return agrandir, fe_poutre, frames_poutre, taille_pixel


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Partie A : vibration d'une lame encastrée

    /// admonition | Contexte : le suivi de santé des structures
    Un pont, une pale d'éolienne ou une aile d'avion vibrent en permanence. Leurs **fréquences propres** dépendent
    de leur raideur et de leur masse : une fissure ou de la corrosion, qui réduisent la raideur, font **baisser** ces fréquences.
    Le *suivi de santé des structures* (SHM, *Structural Health Monitoring*) surveille ces fréquences au cours du temps
    pour détecter un endommagement. Encore faut-il mesurer la fréquence plus finement que la variation recherchée :
    c'est l'objet de cette partie.
    ///

    La lame vibre verticalement. Plutôt que de suivre toute la lame, on ne regarde qu'**une colonne de pixels**,
    c'est-à-dire un tableau 1D `frame[:, j]` : la lame y apparaît comme quelques pixels sombres, dont la position
    (le numéro de ligne) varie au cours du temps. En empilant cette colonne pour toutes les images, on obtient
    une image « position × temps » (un **kymogramme**) sur laquelle on voit directement la vibration.

    Choisissez la colonne avec le curseur (la ligne rouge sur l'image).
    """)
    return


@app.cell
def _(mo, video_poutre):
    colonne = mo.ui.slider(0, video_poutre.shape[2] - 1, value=int(0.85 * video_poutre.shape[2]), label="Colonne observée (pixels d'origine)", show_value=True)
    return (colonne,)


@app.cell(hide_code=True)
def _(agrandir, colonne, facteur, fe_poutre, frames_poutre, mo, np):
    j = min(colonne.value // facteur.value, frames_poutre.shape[2] - 1)  # colonne dans la vidéo réduite
    _img = np.stack([agrandir(frames_poutre[0])] * 3, axis=-1)
    _img[:, j * facteur.value : (j + 1) * facteur.value] = [245, 70, 58]
    _kymo = frames_poutre[:, :, j].T.astype(np.uint8)  # (lignes, temps)
    mo.vstack(
        [
            colonne,
            mo.hstack(
                [
                    mo.image(_img, width=330),
                    mo.vstack([mo.image(_kymo, width=420, height=200), mo.md(f"Kymogramme : colonne {j}, temps de 0 à {frames_poutre.shape[0] / fe_poutre:.1f} s →")]),
                ],
                justify="start",
            ),
        ]
    )
    return (j,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 2 : position de la lame dans une colonne

    Complétez la fonction `position_colonne(col)` : `col` est un tableau 1D (une colonne de pixels).
    Elle renvoie la **position moyenne** (en flottant) des indices des pixels sombres (valeur `< 128`),
    ou `None` s'il n'y en a aucun.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md("`np.where(col < 128)[0]` renvoie les indices des pixels sombres ; `np.mean` en donne la moyenne. Pensez au cas où il n'y en a aucun."),
        }
    )
    return


@app.cell
def _(np):
    def position_colonne(col):
        """Indice moyen des pixels sombres (< 128) d'une colonne, ou None."""
        # >>> ETUDIANT
        # # TODO 2
        # position = None
        # <<< ETUDIANT
        # >>> SOLUTION
        _lignes = np.where(np.asarray(col) < 128)[0]
        if len(_lignes) == 0:
            return None
        position = float(np.mean(_lignes))
        # <<< SOLUTION
        return position

    return (position_colonne,)


@app.cell(hide_code=True)
def _(mo, np, position_colonne):
    # Vérification automatique du TODO 2
    def _verifier():
        _col = np.full(10, 230, dtype=np.uint8)
        _col[[3, 4, 6]] = 20
        try:
            _p, _vide = position_colonne(_col), position_colonne(np.full(10, 230))
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `position_colonne` a levé une erreur : `{_e!r}`"), kind="danger")
        if _p is None:
            return mo.callout(mo.md("**TODO 2** pas encore complété."), kind="warn")
        if np.isclose(_p, 13 / 3) and _vide is None:
            return mo.callout(mo.md("::fa6-solid:check:: `position_colonne` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Attendu `4.333` (et `None` pour une colonne sans pixel sombre), obtenu `{_p}`."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    bouton_poutre = mo.ui.run_button(label="::fa6-solid:play:: Lancer le suivi en direct")
    return (bouton_poutre,)


@app.cell(hide_code=True)
async def _(agrandir, asyncio, bouton_poutre, facteur, fe_poutre, frames_poutre, j, mo, np, position_colonne, time):
    # Lecture du film à vitesse réelle : à chaque image, VOTRE fonction position_colonne est appelée
    # sur la colonne j, et la croix est placée à la position trouvée.
    mo.stop(position_colonne(np.zeros(3)) is None, mo.callout(mo.md("Complétez le **TODO 2** pour lancer le suivi."), kind="warn"))
    mo.stop(
        not bouton_poutre.value,
        mo.vstack([bouton_poutre, mo.md("Cliquez pour voir le film et la position de la lame trouvée par votre code dans la colonne choisie.")]),
    )
    _f = facteur.value
    _x = j * _f + _f // 2
    _n = len(frames_poutre)
    for _t, _frame in enumerate(frames_poutre):
        _debut = time.perf_counter()
        _p = position_colonne(_frame[:, j])
        _rgb = np.stack([agrandir(_frame)] * 3, axis=-1)
        _rgb[:, j * _f : (j + 1) * _f] = (0.5 * _rgb[:, j * _f : (j + 1) * _f] + [122, 35, 29]).astype(np.uint8)  # colonne observée
        if _p is not None:
            _y = int(_f * _p + _f // 2)
            _rgb[max(0, _y - 1) : _y + 2, max(0, _x - 15) : _x + 16] = [245, 70, 58]
            _rgb[max(0, _y - 15) : _y + 16, max(0, _x - 1) : _x + 2] = [245, 70, 58]
        _texte = "lame non détectée" if _p is None else f"ligne {_p:.2f}"
        mo.output.replace(mo.vstack([mo.md(f"**Image {_t + 1}/{_n}**, t = {_t / fe_poutre:.3f} s ; position dans la colonne {j} : {_texte}"), mo.image(_rgb, width=480)]))
        await asyncio.sleep(max(0.0, 1 / fe_poutre - (time.perf_counter() - _debut)))
    mo.output.append(mo.md("Fin du film : cliquez à nouveau sur le bouton pour le revoir."))
    mo.output.append(bouton_poutre)
    return


@app.cell
def _(fe_poutre, frames_poutre, go, j, mo, np, position_colonne):
    mo.stop(
        position_colonne(np.zeros(3)) is None,
        mo.callout(mo.md("Complétez le **TODO 2** pour mesurer la position de la lame."), kind="warn"),
    )
    _y = [position_colonne(_f[:, j]) for _f in frames_poutre]
    t_poutre = np.array([_k / fe_poutre for _k, _p in enumerate(_y) if _p is not None])
    # Axe vertical vers le haut, centré sur la position moyenne
    y_poutre = -np.array([_p for _p in _y if _p is not None], dtype=float)
    y_poutre = y_poutre - y_poutre.mean()

    fig_poutre = go.Figure()
    fig_poutre.add_trace(go.Scatter(x=t_poutre, y=y_poutre, mode="lines+markers", marker=dict(size=3), line=dict(color="rgb(58,70,245)")))
    fig_poutre.update_layout(
        title=f"Position de la lame dans la colonne {j} (centrée, vers le haut)",
        xaxis_title="Temps (s)",
        yaxis_title="Déplacement (pixels)",
        plot_bgcolor="rgba(0,0,0,0)",
        width=850,
        height=330,
    )
    _perdues = len(_y) - len(y_poutre)
    mo.vstack([fig_poutre] + ([mo.callout(mo.md(f"La lame n'est pas détectée sur {_perdues} image(s)."), kind="warn")] if _perdues else []))
    return t_poutre, y_poutre


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 3 : passages à zéro

    Le signal $y(t)$ est centré : la lame passe par sa position moyenne chaque fois que $y$ change de signe.
    Complétez la fonction `passages_a_zero(t, y)` qui renvoie le tableau des instants des **passages à zéro montants**
    (de $y < 0$ à $y \geq 0$). Entre deux mesures $(t_i, y_i)$ et $(t_{i+1}, y_{i+1})$ de signes opposés,
    l'instant du passage est obtenu par **interpolation linéaire** :
    $$t^* = t_i - y_i \, \frac{t_{i+1} - t_i}{y_{i+1} - y_i}$$
    La période est l'écart entre deux passages montants successifs.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("`i = np.where((y[:-1] < 0) & (y[1:] >= 0))[0]` donne les indices $i$ tels que $y_i < 0 \\leq y_{i+1}$."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md("Avec ces indices, la formule s'applique directement aux tableaux : `t[i] - y[i] * (t[i + 1] - t[i]) / (y[i + 1] - y[i])`."),
        }
    )
    return


@app.cell
def _(np):
    def passages_a_zero(t, y):
        """Instants des passages à zéro montants de y(t), par interpolation linéaire."""
        t = np.asarray(t, dtype=float)
        y = np.asarray(y, dtype=float)
        # >>> ETUDIANT
        # # TODO 3
        # instants = None
        # <<< ETUDIANT
        # >>> SOLUTION
        i = np.where((y[:-1] < 0) & (y[1:] >= 0))[0]
        instants = t[i] - y[i] * (t[i + 1] - t[i]) / (y[i + 1] - y[i])
        # <<< SOLUTION
        return instants

    return (passages_a_zero,)


@app.cell(hide_code=True)
def _(mo, np, passages_a_zero):
    # Vérification automatique du TODO 3
    def _verifier():
        _t = np.arange(0, 3, 0.07)
        try:
            _z = passages_a_zero(_t, np.sin(2 * np.pi * (_t - 0.25)))
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `passages_a_zero` a levé une erreur : `{_e!r}`"), kind="danger")
        if _z is None:
            return mo.callout(mo.md("**TODO 3** pas encore complété."), kind="warn")
        _z = np.asarray(_z)
        if _z.shape == (3,) and np.allclose(_z, [0.25, 1.25, 2.25], atol=0.01):
            return mo.callout(mo.md("::fa6-solid:check:: `passages_a_zero` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour $\\sin(2\\pi(t - 0{{,}}25))$, attendu ≈ `[0.25, 1.25, 2.25]`, obtenu `{np.round(_z, 3)}`."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(fe_poutre, go, mo, np, passages_a_zero, t_poutre, y_poutre):
    _z = passages_a_zero(t_poutre, y_poutre)
    mo.stop(_z is None, mo.callout(mo.md("Complétez le **TODO 3** pour mesurer la période."), kind="warn"))
    mo.stop(len(_z) < 3, mo.callout(mo.md("Moins de trois passages à zéro : impossible d'estimer une période."), kind="warn"))
    _periodes = np.diff(_z)
    _T, _sT = _periodes.mean(), _periodes.std(ddof=1)
    _uT = _sT / np.sqrt(len(_periodes))  # incertitude-type sur la moyenne (type A)
    f_lame = 1 / _T
    u_f_lame = _uT / _T**2

    # Spectre (fourni) : fenêtre de Hann (atténue les lobes secondaires dus à la durée finie de l'enregistrement)
    # et zéros ajoutés pour une courbe plus lisse
    _N = 8 * len(y_poutre)
    _spectre = np.abs(np.fft.rfft(y_poutre * np.hanning(len(y_poutre)), n=_N))
    _f = np.fft.rfftfreq(_N, d=1 / fe_poutre)

    fig_z = go.Figure()
    fig_z.add_trace(go.Scatter(x=t_poutre, y=y_poutre, mode="lines+markers", marker=dict(size=3), name="y(t)", line=dict(color="rgb(58,70,245)")))
    fig_z.add_trace(go.Scatter(x=_z, y=np.zeros_like(_z), mode="markers", name="passages à zéro", marker=dict(color="rgb(245,70,58)", size=8, symbol="x")))
    fig_z.update_layout(xaxis_title="Temps (s)", yaxis_title="Déplacement (pixels)", plot_bgcolor="rgba(0,0,0,0)", width=850, height=300, legend=dict(orientation="h", x=0, y=1.15))
    fig_sp = go.Figure()
    # y est centré : la composante continue (f = 0) est quasi nulle et écraserait l'échelle log, on l'omet
    _max = _spectre[1:].max()
    fig_sp.add_trace(go.Scatter(x=_f[1:], y=_spectre[1:], mode="lines", line=dict(color="rgb(23,15,48)")))
    fig_sp.update_layout(
        title="Spectre de y(t) (fourni)", xaxis_title="Fréquence (Hz)", yaxis_title="Amplitude", yaxis_type="log",
        yaxis_range=[np.log10(_max) - 2.3, np.log10(_max) + 0.2],  # 2,3 décades : les pics, pas le bruit de fond
        plot_bgcolor="rgba(0,0,0,0)", width=850, height=300,
    )
    mo.md(f"""
    **{len(_z)} passages à zéro montants**, soit $n$ = {len(_periodes)} périodes :

    * période moyenne $T$ = `{_T * 1000:.2f}` ms, écart-type entre périodes $s_T$ = `{_sT * 1000:.3f}` ms ;
    * incertitude-type sur la moyenne $u(T) = s_T / \\sqrt{{n}}$ = `{_uT * 1000:.3f}` ms ;
    * fréquence $f_1 = 1/T$ = `{f_lame:.4f}` Hz, avec $u(f_1) = u(T)/T^2$ = `{u_f_lame:.4f}` Hz ;
    * pour comparaison : résolution du spectre $\\Delta f = 1/T_{{\\text{{enr}}}}$ = `{fe_poutre / len(y_poutre):.3f}` Hz,
      fréquence de Nyquist $f_e / 2$ = `{fe_poutre / 2:.2f}` Hz (critère de Nyquist-Shannon : $f_e > 2f$).

    {mo.as_html(fig_z)}

    {mo.as_html(fig_sp)}
    """)
    return f_lame, u_f_lame


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## De la fréquence à la raideur de la lame

    Pour une lame encastrée-libre de longueur libre $L$ et de masse $m$ (répartie uniformément), le modèle d'Euler-Bernoulli
    donne la fréquence du premier mode :

    $$f_1 = \frac{(\beta_1 L)^2}{2\pi}\sqrt{\frac{EI}{m L^3}}, \qquad \beta_1 L \approx 1{,}8751 .$$

    On en déduit la **raideur en flexion** $EI$ (en N·m²), produit du module d'Young par le moment quadratique de la section :

    $$EI = \frac{(2\pi f_1)^2\, m\, L^3}{(\beta_1 L)^4} .$$

    C'est cette grandeur qu'un endommagement fait baisser. La raideur « vue du bout » de la lame (force pour un déplacement
    unité de l'extrémité) vaut $k = 3EI/L^3$.

    **Incertitude.** $EI$ est un produit de puissances, $EI \propto f_1^2\, L^3\, m$. Pour des mesures indépendantes,
    les incertitudes **relatives** se combinent ainsi :

    $$\frac{u(EI)}{EI} = \sqrt{\left(2\,\frac{u(f_1)}{f_1}\right)^2 + \left(3\,\frac{u(L)}{L}\right)^2 + \left(\frac{u(m)}{m}\right)^2} .$$

    Chaque terme est la **contribution** d'une grandeur, amplifiée par son exposant. La longueur libre $L$ et la masse $m$
    ne se lisent pas sur la vidéo : elles sont mesurées à part (réglet, balance). Leurs valeurs sont dans la cellule ci-dessous ;
    le jour du TP, remplacez-les par vos propres mesures.

    ### TODO 4 : raideur et incertitude

    Complétez la fonction `raideur_flexion(f, u_f, L, u_L, m, u_m)` qui renvoie le couple `(EI, u_EI)`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md("`EI = (2 * np.pi * f) ** 2 * m * L**3 / BETA1_L**4`, puis `u_EI = EI * np.sqrt(...)` avec les trois contributions relatives."),
        }
    )
    return


@app.cell
def _():
    # Mesures annexes de la lame (vidéo synthétique : valeurs de la simulation ; le jour du TP : vos mesures)
    L_lame, u_L_lame = 0.300, 0.001  # longueur libre (m) et son incertitude-type (réglet)
    m_lame, u_m_lame = 22.8e-3, 0.1e-3  # masse de la partie libre (kg) et son incertitude-type (balance)
    return L_lame, m_lame, u_L_lame, u_m_lame


@app.cell
def _(np):
    BETA1_L = 1.8751  # premier mode d'une poutre encastrée-libre

    def raideur_flexion(f, u_f, L, u_L, m, u_m):
        """Raideur en flexion EI (N.m^2) et son incertitude-type, à partir de f1, L et m."""
        # >>> ETUDIANT
        # # TODO 4
        # EI, u_EI = None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        EI = (2 * np.pi * f) ** 2 * m * L**3 / BETA1_L**4
        u_EI = EI * np.sqrt((2 * u_f / f) ** 2 + (3 * u_L / L) ** 2 + (u_m / m) ** 2)
        # <<< SOLUTION
        return EI, u_EI

    return BETA1_L, raideur_flexion


@app.cell(hide_code=True)
def _(mo, np, raideur_flexion):
    # Vérification automatique du TODO 4
    def _verifier():
        try:
            _r = raideur_flexion(4.0, 0.01, 0.3, 0.001, 0.0228, 0.0001)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `raideur_flexion` a levé une erreur : `{_e!r}`"), kind="danger")
        if _r is None or _r[0] is None:
            return mo.callout(mo.md("**TODO 4** pas encore complété."), kind="warn")
        if np.allclose(_r, (0.0314543, 0.0003778), rtol=1e-3):
            return mo.callout(mo.md("::fa6-solid:check:: `raideur_flexion` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour f = 4 Hz ± 0,01, L = 0,3 m ± 1 mm, m = 22,8 g ± 0,1 g, attendu `(0.03145, 0.00038)`, obtenu `{_r}`."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(L_lame, f_lame, go, m_lame, mo, np, raideur_flexion, u_L_lame, u_f_lame, u_m_lame):
    _EI, _u = raideur_flexion(f_lame, u_f_lame, L_lame, u_L_lame, m_lame, u_m_lame)
    mo.stop(_EI is None, mo.callout(mo.md("Complétez le **TODO 4** pour calculer la raideur."), kind="warn"))
    _contrib = {
        "fréquence f₁ (× 2)": 2 * u_f_lame / f_lame,
        "longueur L (× 3)": 3 * u_L_lame / L_lame,
        "masse m (× 1)": u_m_lame / m_lame,
    }
    _k = 3 * _EI / L_lame**3
    _uk = _k * np.sqrt((2 * u_f_lame / f_lame) ** 2 + (u_m_lame / m_lame) ** 2)  # k ∝ f² m : L disparaît
    _detectable = 4 * np.sqrt(2) * u_f_lame / f_lame  # perte de raideur relative détectable (écart de fréquence > 2√2 u(f))
    fig_budget = go.Figure(go.Bar(x=[100 * _v for _v in _contrib.values()], y=list(_contrib), orientation="h", marker=dict(color="rgb(58,70,245)")))
    fig_budget.update_layout(
        title="Budget d'incertitude sur EI", xaxis_title="Contribution à u(EI)/EI (%)",
        plot_bgcolor="rgba(0,0,0,0)", width=600, height=240, margin=dict(l=150),
    )
    mo.md(f"""
    * Raideur en flexion : $EI$ = `{_EI:.5f}` N·m², incertitude-type $u(EI)$ = `{_u:.5f}` N·m²
      (`{100 * _u / _EI:.2f}` %). Résultat : $EI$ = `{_EI:.4f}` ± `{2 * _u:.4f}` N·m² (incertitude élargie $U = 2u$, environ 95 %).
    * Raideur vue du bout : $k = 3EI/L^3$ = `{_k:.3f}` ± `{2 * _uk:.3f}` N/m.
    * Suivi de santé : entre deux mesures de fréquence sur la même lame, $L$ et $m$ ne changent pas.
      Une perte de raideur n'est détectable que si l'écart de fréquence dépasse $2\\sqrt{{2}}\\,u(f_1)$, soit une perte
      relative de raideur d'au moins `{100 * _detectable:.2f}` %.

    {mo.as_html(fig_budget)}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Questions (partie A)

    1. **Modes.** Le spectre montre un deuxième pic, plus faible. Le rapport des deux fréquences est-il celui attendu
       pour une poutre encastrée-libre ($f_2 / f_1 \approx 6{,}27$) ? Déplacez la **colonne observée** : vers 78 %
       de la longueur de la lame, le deuxième pic disparaît presque. Pourquoi ? (Indice : cherchez où le mode 2 a un **nœud**.)
    2. **Échantillonnage.** Passez le **pas temporel** à 2, puis à 8 et à 10. Que deviennent le deuxième pic, puis la
       fréquence mesurée ? Pour chaque mode, calculez le pas temporel à partir duquel le critère de Nyquist-Shannon $f_e > 2f$
       n'est plus respecté, et la fréquence apparente $|f - k f_e|$ attendue ensuite ; comparez à vos observations.
    3. **Précision de la fréquence.** Comment varie $u(f_1)$ quand on augmente le pas temporel, avant le repliement ?
       Pourquoi les passages à zéro donnent-ils une fréquence bien plus précise que la résolution $\Delta f$ du spectre ?
    4. **Budget d'incertitude.** Quelle grandeur domine l'incertitude sur $EI$ ? Avec quelle incertitude faudrait-il mesurer
       $L$ pour que la fréquence devienne la contribution dominante ? Pourquoi la raideur vue du bout $k$ est-elle connue
       bien plus précisément que $EI$ ?
    5. **Suivi de santé.** Quelle est la plus petite perte de raideur détectable avec votre mesure ? Et avec un pas temporel
       de 4 ? Que faudrait-il changer à l'acquisition pour détecter une perte de 0,1 % ?
    """)
    return


# >>> SOLUTION
@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.md(r"""
    ### Réponses attendues (partie A)

    *Valeurs obtenues avec le corrigé, vidéo d'origine (60 images/s, 6 s), sauf mention contraire.*

    1. **Modes.** Le spectre montre $f_1 \approx 4{,}00$ Hz et $f_2 \approx 25{,}1$ Hz, soit un rapport $\approx 6{,}27$,
       celui d'une poutre encastrée-libre ($(\beta_2 L/\beta_1 L)^2 = (4{,}694/1{,}875)^2$). Vers $0{,}78\,L$, la colonne
       observée est sur le **nœud** du mode 2 : la déformée de ce mode y est nulle, la lame n'y bouge qu'au rythme du mode 1,
       et le pic à 25 Hz disparaît. Inversement, observer au nœud est un moyen de « filtrer » un mode.
    2. **Échantillonnage.** Le mode 2 ($f_2 \approx 25{,}1$ Hz) exige $f_e > 50{,}1$ Hz : il est replié **dès le pas 2**
       ($f_e = 30$ Hz, pic apparent à $|25{,}1 - 30| \approx 4{,}9$ Hz, tout près de $f_1$ !). Le mode 1 exige $f_e > 8$ Hz,
       soit un pas $\le 7$ : au pas 8 ($f_e = 7{,}5$ Hz) on mesure $\approx 3{,}48$ Hz (attendu $|4 - 7{,}5| = 3{,}5$ Hz),
       au pas 10 ($f_e = 6$ Hz) $\approx 2{,}00$ Hz (attendu $|4 - 6| = 2$ Hz).
       Au pas 10, deux images sont séparées de $1/6$ s, soit $2/3$ de période de la lame : la phase avance de 240° par image,
       ce qui revient à **reculer** de 120°. Le motif se répète donc toutes les 3 images (une crête, deux points bas),
       soit toutes les 0,5 s : on voit une oscillation à 2 Hz. Le résultat replié est **précis mais faux** :
       les passages à zéro sont parfaitement réguliers et $u(f)$ est petit, rien dans le signal n'indique le problème ;
       il faut connaître l'ordre de grandeur de $f$ à l'avance.
    3. **Précision de la fréquence.** $u(f_1) \approx 0{,}005$ Hz au pas 1, $0{,}007$ Hz au pas 2, $0{,}017$ Hz au pas 4 :
       l'incertitude augmente avec l'intervalle entre images, car chaque passage à zéro est obtenu par interpolation linéaire
       entre deux images de plus en plus éloignées (erreur de courbure et bruit amplifiés). La résolution du spectre
       $\Delta f = 1/T_\text{enr} \approx 0{,}17$ Hz ne dépend que de la durée enregistrée ; les passages à zéro, eux, sont
       datés **entre** les images, et on moyenne une vingtaine de périodes ($u = s_T/\sqrt{n}$) : on gagne un facteur ≈ 30.
    4. **Budget.** Contributions relatives à $u(EI)/EI \approx 1{,}1\,\%$ : longueur $3\,u(L)/L = 1{,}0\,\%$ (dominante, à cause
       du $L^3$), masse $u(m)/m = 0{,}44\,\%$, fréquence $2\,u(f)/f = 0{,}25\,\%$. Pour que la fréquence domine, il faudrait
       $u(L) < 0{,}25$ mm (et $u(m) < 0{,}06$ g). Pour $k = 3EI/L^3 = (2\pi f_1)^2 \cdot 3m/(\beta_1 L)^4$, la longueur
       **disparaît** : $u(k)/k = \sqrt{(2u_f/f)^2 + (u_m/m)^2} \approx 0{,}5\,\%$. Une raideur vue du bout se mesure bien
       mieux qu'une propriété du matériau.
    5. **Suivi de santé.** On compare deux mesures de $f_1$ (avant / après) : l'écart de fréquence a une incertitude
       $\sqrt 2\,u(f)$ et on le juge significatif au-delà de $2\sqrt2\,u(f)$, d'où une perte de raideur détectable
       $\Delta k/k = 2\,\Delta f/f \approx 4\sqrt2\,u(f)/f \approx 0{,}7\,\%$ au pas 1, et $\approx 2{,}4\,\%$ au pas 4.
       Ici $L$ et $m$ n'interviennent pas : seule compte la **répétabilité** de $f$. Pour 0,1 %, il faut diviser $u(f)$ par 7 :
       enregistrer beaucoup plus longtemps ($u \propto 1/\sqrt{n}$, soit ≈ 50 fois plus de périodes, ou mieux un
       ajustement global qui varie en $N^{-3/2}$), une caméra plus rapide ou mieux résolue, ou un accéléromètre.
    """), kind="success")
    return


# <<< SOLUTION

@app.cell(column=1, hide_code=True)
def _(mo):
    mo.md(r"""
    ## Partie B : suivi d'une tache de couleur (pendule)

    On suit maintenant la **boule rouge** d'un pendule pesant, devant un mur clair. Thème : la **résolution spatiale**.
    Le barycentre d'un masque de couleur donne une position bien plus fine que le pixel, à condition que le masque
    soit bon et que l'objet couvre assez de pixels.

    Côté physique, la période d'un pendule pesant **augmente avec l'amplitude** $\theta_0$ (en radians) :

    $$T(\theta_0) \approx T_0\left(1 + \frac{\theta_0^2}{16} + \frac{11\,\theta_0^4}{3072}\right),$$

    où $T_0$ est la période des petites oscillations. Trois vidéos du même pendule, lâché à trois amplitudes différentes,
    permettent de le vérifier. Commencez par la vidéo 1, puis analysez les deux autres : les résultats s'accumulent dans
    le tableau de synthèse en bas de cette colonne.
    """)
    return


@app.cell
def _(mo):
    # Vidéos du pendule, dans le dossier public/ (pour en changer : tools/video_vers_zip.py)
    VIDEOS_PENDULE = {
        "Vidéo 1 (petite amplitude)": "tp1_pendule.zip",
        "Vidéo 2 (amplitude moyenne)": "tp1_pendule_45.zip",
        "Vidéo 3 (grande amplitude)": "tp1_pendule_70.zip",
    }
    choix_pendule = mo.ui.dropdown(options=VIDEOS_PENDULE, value="Vidéo 1 (petite amplitude)", label="Vidéo du pendule")
    # Résultats des vidéos déjà analysées : {nom de la vidéo: (amplitude en degrés, période, incertitude)}
    get_mesures, set_mesures = mo.state({})
    return choix_pendule, get_mesures, set_mesures


@app.cell
async def _(charger_video, choix_pendule, mo, resume_video):
    video_pendule, infos_pendule = await charger_video(choix_pendule.value, "RGB")
    nom_pendule = choix_pendule.selected_key
    mo.vstack([choix_pendule, mo.md(resume_video("Pendule", video_pendule, infos_pendule))])
    return infos_pendule, nom_pendule, video_pendule


@app.cell(hide_code=True)
def _(agrandir, facteur, infos_pendule, mo, pas_t, reduire_video, sous_echantillonner, taille_pixel, video_pendule):
    mo.stop(
        sous_echantillonner(video_pendule[:1], 1, 1) is None,
        mo.callout(mo.md("Complétez le **TODO 1** pour régler le sous-échantillonnage."), kind="warn"),
    )
    frames_pendule = reduire_video(video_pendule, pas_t.value, facteur.value)
    fe_pendule = infos_pendule["fps"] / pas_t.value  # fréquence d'images effective
    _c = taille_pixel(infos_pendule)
    mo.vstack(
        [
            mo.hstack([pas_t, facteur], justify="start", gap=2),
            mo.md(
                f"Pendule : {frames_pendule.shape[0]} images de {frames_pendule.shape[2]} × {frames_pendule.shape[1]} pixels "
                f"à **{fe_pendule:.2f} images/s**" + ("." if _c is None else f", 1 pixel = **{1000 * _c:.2f} mm**.")
            ),
            mo.image(agrandir(frames_pendule[0]), width=420),
        ]
    )
    return fe_pendule, frames_pendule


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 5 : masque des pixels rouges

    Il faut sélectionner les pixels **rouges et seulement eux** : ni le mur, ni la tige, ni l'ombre de la boule.
    Une image couleur est un tableau `(hauteur, largeur, 3)` : `image[..., 0]` est le canal rouge,
    `image[..., 1]` le vert, `image[..., 2]` le bleu (valeurs de 0 à 255).

    Complétez la fonction `masque_rouge(image)` qui renvoie un tableau **booléen** `(hauteur, largeur)`, vrai pour les
    pixels rouges : beaucoup de rouge, peu de vert et peu de bleu. Choisissez vos seuils en regardant les valeurs
    des pixels de la boule, du mur et de l'ombre (la pipette ci-dessous affiche la couleur d'un pixel).
    """)
    return


@app.cell(hide_code=True)
def _(mo, video_pendule):
    _h, _w = video_pendule.shape[1:3]
    _x = mo.ui.slider(0, _w - 1, value=_w // 3, label="x", show_value=True)
    _y = mo.ui.slider(0, _h - 1, value=_h // 2, label="y", show_value=True)
    pipette = mo.ui.dictionary({"x": _x, "y": _y})
    return (pipette,)


@app.cell(hide_code=True)
def _(mo, pipette, video_pendule):
    _x, _y = pipette.value["x"], pipette.value["y"]
    _img = video_pendule[0].copy()
    _img[max(0, _y - 6) : _y + 7, _x] = [0, 0, 0]
    _img[_y, max(0, _x - 6) : _x + 7] = [0, 0, 0]
    _r, _v, _b = (int(_c) for _c in video_pendule[0][_y, _x])
    mo.vstack(
        [
            mo.md("**Pipette** : déplacez la croix pour lire la couleur d'un pixel de la première image."),
            pipette,
            mo.hstack([mo.image(_img, width=420), mo.md(f"Pixel ({_x}, {_y}) : **R = {_r}, V = {_v}, B = {_b}**")], justify="start"),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("Séparez les canaux : `r, v, b = image[..., 0], image[..., 1], image[..., 2]` (convertissez en `float` ou `int` pour éviter les dépassements des entiers 8 bits)."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md("Combinez des conditions avec `&` : `(r > 120) & (v < 80) & (b < 80)`, en adaptant les seuils. Le mur clair contient aussi beaucoup de rouge : c'est le vert et le bleu qui font la différence."),
        }
    )
    return


@app.cell
def _(np):
    def masque_rouge(image):
        """Tableau booléen (h, w) : True pour les pixels rouges."""
        image = np.asarray(image, dtype=float)
        # >>> ETUDIANT
        # # TODO 5
        # masque = None
        # <<< ETUDIANT
        # >>> SOLUTION
        r, v, b = image[..., 0], image[..., 1], image[..., 2]
        masque = (r > 100) & (v < 0.45 * r) & (b < 0.45 * r) & (np.abs(v - b) < 40)
        # <<< SOLUTION
        return masque

    return (masque_rouge,)


@app.cell(hide_code=True)
def _(mo, np, video_pendule, masque_rouge):
    # Vérification automatique du TODO 5 : des pixels typiques de la boule, du mur, de la tige et de l'ombre
    def _verifier():
        _couleurs = {
            "rouge vif": ((200, 30, 30), True),
            "rouge sombre": ((130, 15, 15), True),
            "mur": ((220, 218, 210), False),
            "ombre sur le mur": ((150, 148, 140), False),
            "tige": ((175, 175, 180), False),
            "reflet sur la boule": ((250, 235, 235), False),
        }
        _img = np.array([[_c for _c, _ in _couleurs.values()]], dtype=np.uint8)
        try:
            _m = masque_rouge(_img)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `masque_rouge` a levé une erreur : `{_e!r}`"), kind="danger")
        if _m is None:
            return mo.callout(mo.md("**TODO 5** pas encore complété."), kind="warn")
        _m = np.asarray(_m, dtype=bool).reshape(-1)
        _erreurs = [_nom for (_nom, (_, _att)), _ok in zip(_couleurs.items(), _m) if _ok != _att]
        _n = int(np.asarray(masque_rouge(video_pendule[0])).sum())
        if not _erreurs:
            return mo.callout(mo.md(f"::fa6-solid:check:: `masque_rouge` est correct ({_n} pixels rouges dans la première image)."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Mauvaise classification pour : {', '.join(_erreurs)}."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 6 : barycentre du masque

    Complétez la fonction `barycentre(masque)` qui renvoie le couple `(cx, cy)` (en **flottants**) des coordonnées
    moyennes des pixels vrais du masque, ou `(None, None)` s'il n'y en a aucun.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md("`y_coords, x_coords = np.where(masque)` renvoie les indices de ligne et de colonne des pixels vrais ; `np.mean` en donne la moyenne."),
        }
    )
    return


@app.cell
def _(np):
    def barycentre(masque):
        """Renvoie (cx, cy), barycentre des pixels vrais du masque, ou (None, None)."""
        # >>> ETUDIANT
        # # TODO 6
        # cx, cy = None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        y_coords, x_coords = np.where(masque)
        if len(x_coords) == 0:
            return None, None
        cx = float(np.mean(x_coords))
        cy = float(np.mean(y_coords))
        # <<< SOLUTION
        return cx, cy

    return (barycentre,)


@app.cell(hide_code=True)
def _(barycentre, mo, np):
    # Vérification automatique du TODO 6
    def _verifier():
        _m = np.zeros((5, 6), dtype=bool)
        _m[1, 2] = _m[3, 4] = True
        try:
            _c = barycentre(_m)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `barycentre` a levé une erreur : `{_e!r}`"), kind="danger")
        if _c == (None, None):
            return mo.callout(mo.md("**TODO 6** pas encore complété."), kind="warn")
        if np.allclose(_c, (3.0, 2.0)):
            return mo.callout(mo.md("::fa6-solid:check:: `barycentre` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Attendu `(3.0, 2.0)`, obtenu `{_c}`. Vérifiez l'ordre (x, y)."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    bouton_pendule = mo.ui.run_button(label="::fa6-solid:play:: Lancer le suivi en direct")
    return (bouton_pendule,)


@app.cell(hide_code=True)
async def _(agrandir, asyncio, barycentre, bouton_pendule, facteur, fe_pendule, frames_pendule, masque_rouge, mo, np, time):
    # Lecture du film à vitesse réelle : à chaque image, VOS fonctions masque_rouge et barycentre
    # sont appelées, et la croix est placée au barycentre calculé.
    mo.stop(
        masque_rouge(np.zeros((1, 1, 3))) is None or barycentre(np.ones((2, 2), dtype=bool)) == (None, None),
        mo.callout(mo.md("Complétez les **TODO 5 et 6** pour lancer le suivi."), kind="warn"),
    )
    mo.stop(
        not bouton_pendule.value,
        mo.vstack([bouton_pendule, mo.md("Cliquez pour voir le film et la croix placée au barycentre calculé par votre code, image par image."), mo.image(agrandir(frames_pendule[0]), width=480)]),
    )
    _f = facteur.value
    _n = len(frames_pendule)
    _trace = []
    for _t, _frame in enumerate(frames_pendule):
        _debut = time.perf_counter()
        _masque = masque_rouge(_frame)
        _cx, _cy = barycentre(_masque)
        _rgb = agrandir(_frame)
        _rgb[np.repeat(np.repeat(np.asarray(_masque, dtype=bool), _f, axis=0), _f, axis=1)] = [255, 255, 255]  # masque en blanc
        if _cx is not None:
            _trace.append((int(_f * _cx + _f // 2), int(_f * _cy + _f // 2)))
        for _x, _y in _trace[-40:]:  # trajectoire récente
            _rgb[max(0, _y - 1) : _y + 2, max(0, _x - 1) : _x + 2] = [58, 70, 245]
        if _cx is not None:
            _x, _y = _trace[-1]
            _rgb[max(0, _y - 1) : _y + 2, max(0, _x - 15) : _x + 16] = [0, 0, 0]
            _rgb[max(0, _y - 15) : _y + 16, max(0, _x - 1) : _x + 2] = [0, 0, 0]
        _position = "boule non détectée" if _cx is None else f"({_cx:.2f}, {_cy:.2f}) pixels"
        mo.output.replace(
            mo.vstack(
                [
                    mo.md(f"**Image {_t + 1}/{_n}**, t = {_t / fe_pendule:.3f} s ; barycentre : {_position}"),
                    mo.image(_rgb, width=480),
                ]
            )
        )
        await asyncio.sleep(max(0.0, 1 / fe_pendule - (time.perf_counter() - _debut)))  # cadence du film
    mo.output.append(mo.md("Fin du film : cliquez à nouveau sur le bouton pour le revoir."))
    mo.output.append(bouton_pendule)
    return


@app.cell
def _(barycentre, fe_pendule, frames_pendule, masque_rouge, mo, np):
    # Suivi de toutes les images (sans affichage), pour l'analyse qui suit
    mo.stop(masque_rouge(np.zeros((1, 1, 3))) is None or barycentre(np.ones((2, 2), dtype=bool)) == (None, None))
    tracked_positions = []  # [temps (s), cx, cy], en pixels de la vidéo réduite
    for _t, _frame in enumerate(frames_pendule):
        _cx, _cy = barycentre(masque_rouge(_frame))
        if _cx is not None:
            tracked_positions.append([_t / fe_pendule, _cx, _cy])
    _perdues = len(frames_pendule) - len(tracked_positions)
    mo.callout(mo.md(f"La boule n'a pas été détectée sur {_perdues} image(s)."), kind="warn") if _perdues else None
    return (tracked_positions,)


@app.cell
def _(go, mo, np, tracked_positions):
    mo.stop(len(tracked_positions) < 4, mo.callout(mo.md("Pas assez de positions suivies."), kind="warn"))
    positions_arr = np.array(tracked_positions, dtype=float)
    t_vec = positions_arr[:, 0]  # temps (s)
    x_vec = positions_arr[:, 1]  # coordonnée X (pixels de la vidéo réduite)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t_vec, y=x_vec, mode="lines+markers", name="Position X suivie", line=dict(color="rgb(58,70,245)", width=2), marker=dict(size=4)))
    fig.update_layout(
        title="Position de la boule selon X au cours du temps",
        xaxis_title="Temps (s)",
        yaxis_title="Coordonnée X (pixels)",
        plot_bgcolor="rgba(0,0,0,0)",
        width=850,
        height=380,
        legend=dict(x=0, y=1),
    )
    fig
    return t_vec, x_vec


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 7 : période et amplitude

    Complétez la fonction `periode_amplitude(t, x)` qui renvoie le triplet `(T, u_T, A)` à partir de la trajectoire
    horizontale $x(t)$ de la boule (en mètres) :

    * la **période** $T$, moyenne des écarts entre passages à zéro montants du signal **centré** (on retire sa moyenne) :
      réutilisez votre fonction `passages_a_zero` du TODO 3 ;
    * son incertitude-type $u(T) = s_T / \sqrt{n}$, où $s_T$ est l'écart-type des $n$ périodes ;
    * l'**amplitude** $A$ : sur chaque période (entre deux passages à zéro montants successifs), la demi-différence
      entre le maximum et le minimum de $x$ ; $A$ est la moyenne de ces valeurs. Le mouvement est légèrement amorti :
      l'amplitude moyenne correspond aux mêmes périodes que $T$.

    L'amplitude angulaire s'en déduit par $\sin\theta_0 = A / L$, où $L$ est la distance de l'axe au centre de la boule.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("`z = passages_a_zero(t, x - x.mean())`, puis `periodes = np.diff(z)` ; `periodes.std(ddof=1)` donne l'écart-type $s_T$."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md("Pour la période $i$, `sel = (t >= z[i]) & (t <= z[i + 1])` sélectionne ses points ; `x[sel].max()` et `x[sel].min()` en donnent les extrêmes. Faites une boucle sur `i`."),
        }
    )
    return


@app.cell
def _(np, passages_a_zero):
    def periode_amplitude(t, x):
        """Période, incertitude-type sur la période et amplitude de x(t)."""
        t = np.asarray(t, dtype=float)
        x = np.asarray(x, dtype=float)
        # >>> ETUDIANT
        # # TODO 7
        # T, u_T, A = None, None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        z = passages_a_zero(t, x - x.mean())
        periodes = np.diff(z)
        T = periodes.mean()
        u_T = periodes.std(ddof=1) / np.sqrt(len(periodes))
        A = np.mean([(x[(t >= z[i]) & (t <= z[i + 1])].max() - x[(t >= z[i]) & (t <= z[i + 1])].min()) / 2 for i in range(len(z) - 1)])
        # <<< SOLUTION
        return T, u_T, A

    return (periode_amplitude,)


@app.cell(hide_code=True)
def _(mo, np, periode_amplitude):
    # Vérification automatique du TODO 7
    def _verifier():
        _t = np.arange(0, 5, 0.01)
        try:
            _r = periode_amplitude(_t, 0.1 + 0.03 * np.sin(2 * np.pi * 1.25 * _t))
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `periode_amplitude` a levé une erreur : `{_e!r}` (le TODO 3 est-il complété ?)"), kind="danger")
        if _r is None or _r[0] is None:
            return mo.callout(mo.md("**TODO 7** pas encore complété."), kind="warn")
        _T, _uT, _A = _r
        if np.isclose(_T, 0.8, atol=1e-3) and np.isclose(_A, 0.03, atol=3e-4) and 0 <= _uT < 1e-3:
            return mo.callout(mo.md("::fa6-solid:check:: `periode_amplitude` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour $x = 0{{,}}1 + 0{{,}}03 \\sin(2\\pi \\times 1{{,}}25\\, t)$, attendu `T = 0.8`, `u_T ≈ 0`, `A = 0.03`, obtenu `{_r}`."), kind="danger")

    _verifier()
    return


@app.cell
def _(infos_pendule):
    # Distance de l'axe au centre de la boule (vidéo synthétique : valeur de la simulation ; le jour du TP : votre mesure)
    L_pendule = infos_pendule.get("physique", {}).get("longueur_m", 0.25)
    return (L_pendule,)


@app.cell(hide_code=True)
def _(L_pendule, infos_pendule, mo, nom_pendule, np, periode_amplitude, set_mesures, t_vec, taille_pixel, x_vec):
    _c = taille_pixel(infos_pendule)
    mo.stop(_c is None, mo.callout(mo.md("Pas d'étalonnage dans `video.json` : impossible de convertir l'amplitude en mètres."), kind="warn"))
    _T, _uT, _A = periode_amplitude(t_vec, x_vec * _c)
    mo.stop(_T is None, mo.callout(mo.md("Complétez le **TODO 7** pour mesurer la période et l'amplitude."), kind="warn"))
    _theta = float(np.degrees(np.arcsin(min(_A / L_pendule, 1.0))))
    set_mesures(lambda _d: {**_d, nom_pendule: (_theta, float(_T), float(_uT))})
    mo.md(f"""
    ## Période et amplitude ({nom_pendule})

    * Période : $T$ = `{_T:.4f}` s, incertitude-type $u(T)$ = `{_uT * 1000:.2f}` ms.
    * Amplitude : $A$ = `{_A * 1000:.1f}` mm, soit `{_A / _c:.1f}` pixels de la vidéo réduite ;
      amplitude angulaire $\\theta_0 = \\arcsin(A/L)$ = `{_theta:.1f}`° (avec $L$ = `{L_pendule * 1000:.0f}` mm).
    """)
    return


@app.cell(hide_code=True)
def _(get_mesures, go, mo, np):
    # Synthèse (fournie) : période en fonction de l'amplitude, comparée au pendule pesant
    _m = get_mesures()
    mo.stop(len(_m) == 0, mo.md("*Le tableau de synthèse se remplit au fur et à mesure des vidéos analysées.*"))

    def _rapport(theta_deg):
        """T(theta0) / T0 exact pour le pendule pesant : 1 / moyenne arithmético-géométrique(1, cos(theta0 / 2))."""
        _a, _b = np.ones_like(theta_deg, dtype=float), np.cos(np.radians(theta_deg) / 2)
        for _ in range(20):
            _a, _b = (_a + _b) / 2, np.sqrt(_a * _b)
        return 1 / _a

    _lignes = sorted(_m.items(), key=lambda _kv: _kv[1][0])
    _th_min, _T_min, _ = _lignes[0][1]
    _T0 = _T_min / _rapport(np.array(_th_min))  # période des petites oscillations, estimée sur la plus petite amplitude
    _tableau = "\n    ".join(
        f"| {_nom} | {_th:.1f} | {_T:.4f} ± {_u * 1000:.1f} ms | {_T0 * _rapport(np.array(_th)):.4f} | {100 * (_T / _T0 - 1):+.2f} % |"
        for _nom, (_th, _T, _u) in _lignes
    )
    _th = np.linspace(0, 80, 200)
    fig_synthese = go.Figure()
    fig_synthese.add_trace(go.Scatter(x=_th, y=_T0 * _rapport(_th), mode="lines", name="pendule pesant (exact)", line=dict(color="rgb(245,70,58)")))
    fig_synthese.add_trace(go.Scatter(x=_th, y=_T0 * np.ones_like(_th), mode="lines", name="isochrone (T = T₀)", line=dict(color="rgb(23,15,48)", dash="dot")))
    fig_synthese.add_trace(
        go.Scatter(
            x=[_v[0] for _, _v in _lignes], y=[_v[1] for _, _v in _lignes], mode="markers", name="mesures",
            error_y=dict(type="data", array=[2 * _v[2] for _, _v in _lignes]), marker=dict(color="rgb(58,70,245)", size=9),
        )
    )
    fig_synthese.update_layout(
        title="Période en fonction de l'amplitude", xaxis_title="Amplitude θ₀ (degrés)", yaxis_title="Période (s)",
        plot_bgcolor="rgba(0,0,0,0)", width=700, height=380, legend=dict(x=0, y=1),
    )
    mo.md(f"""
    ## Synthèse : la période dépend-elle de l'amplitude ?

    | Vidéo | $\\theta_0$ (°) | $T$ mesurée | $T$ prédite (s) | $T/T_0 - 1$ |
    |:--|--:|--:|--:|--:|
    {_tableau}

    $T_0$ = `{_T0:.4f}` s est estimée à partir de la plus petite amplitude. Barres d'erreur : $\\pm 2u(T)$.

    {mo.as_html(fig_synthese)}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Questions (partie B)

    1. **Masque.** Lancez le suivi en direct : le masque (en blanc) couvre-t-il toute la boule, y compris sa partie à l'ombre
       et son reflet ? Quel effet un masque incomplet a-t-il sur le barycentre ? Pourquoi est-ce moins grave s'il manque
       la même partie sur toutes les images ?
    2. **Résolution sub-pixel.** Combien de pixels contient la boule ? Comparez la taille d'un pixel à l'incertitude de
       quantification $\Delta x / \sqrt{12}$ et à la précision du barycentre (troisième colonne). Que deviennent ces
       chiffres avec un facteur spatial de 4 ?
    3. **Amplitude.** L'amplitude angulaire se déduit d'une longueur mesurée dans l'image. Quelle erreur sur $\theta_0$
       produit une erreur d'un pixel sur $A$ ? Et une erreur de 1 % sur l'étalonnage ?
    4. **Isochronisme.** La période augmente-t-elle avec l'amplitude comme prévu ? L'écart entre la petite et la grande
       amplitude est-il grand devant les incertitudes $u(T)$ ? Galilée, qui comptait les oscillations avec son pouls,
       pouvait-il s'en apercevoir ?
    5. **Robustesse.** Augmentez le facteur spatial : à partir de quand la mesure de l'amplitude se dégrade-t-elle ?
       Et celle de la période ? Pourquoi la période résiste-t-elle mieux ?
    """)
    return


# >>> SOLUTION
@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.md(r"""
    ### Réponses attendues (partie B)

    *Valeurs obtenues avec le corrigé ; $L = 0{,}25$ m, 1 pixel = 0,67 mm (vidéo 1) ou 1,29 mm (vidéos 2 et 3).*

    1. **Masque.** Le masque laisse de côté le **reflet** (presque blanc, peu saturé) et une partie de l'**ombre** (trop sombre) :
       le barycentre est décalé vers la partie bien éclairée de la boule. Si la même partie manque sur toutes les images,
       ce décalage est **constant** : il s'ajoute à toutes les positions et disparaît dans la période (passages par la
       position moyenne) comme dans l'amplitude (demi crête-à-crête). Seule la partie variable du décalage (l'éclairage
       change un peu quand la boule se déplace) crée une erreur.
    2. **Résolution sub-pixel.** La boule couvre ≈ 2 100 pixels dans la vidéo 1 (≈ 600 dans la vidéo 3, filmée de plus loin).
       Pixel : 0,67 mm ; $\sigma_q = \Delta x/\sqrt{12} \approx 0{,}19$ mm. L'étude de sensibilité montre que le barycentre
       fait **environ 3 fois mieux** que $\sigma_q$ (≈ 0,1 pixel) : les erreurs d'arrondi des nombreux pixels du bord se
       compensent en moyenne. Au facteur 4 : pixel 2,7 mm, $\sigma_q \approx 0{,}77$ mm, écart mesuré ≈ 0,16 mm, et la boule
       ne couvre plus que ≈ 130 pixels.
    3. **Amplitude.** $\theta_0 = \arcsin(A/L)$, donc $\delta\theta_0 = \delta A/(L\cos\theta_0)$. Une erreur d'un pixel donne
       ≈ 0,16° pour la vidéo 1, mais ≈ 0,76° pour la vidéo 3 (pixel plus gros **et** $\cos\theta_0$ petit). Une erreur
       d'étalonnage de 1 % donne $\delta\theta_0 = 0{,}01\tan\theta_0$ : 0,15° à 15°, 1,4° à 67°. Aux grandes amplitudes,
       c'est l'**étalonnage** qui limite la connaissance de $\theta_0$.
    4. **Isochronisme.** $T$ passe de 1,0040 s (θ₀ ≈ 15°) à 1,037 s (45°) puis 1,093 s (67°), en accord avec la formule
       exacte. L'écart (≈ 90 ms, soit 9 %) est des centaines de fois plus grand que $u(T)$ (0,1 à 2 ms). Galilée ne pouvait
       pas le voir aux petites amplitudes (0,4 % entre 0 et 15°, quelques ms par période, bien moins que la précision
       d'un pouls), mais à 60–70° deux pendules lâchés ensemble se déphasent visiblement en une dizaine d'oscillations.
    5. **Robustesse.** Vidéo 3 : $\theta_0$ = 67,2° (facteur 1), 67,3° (4), 67,7° (8), 67,0° (12), 65,4° (16) ; la période
       reste à 1,0934 ± 0,003 s jusqu'au facteur 16. L'amplitude se dégrade au-delà du facteur 8 : elle repose sur les
       **extrêmes**, sensibles à l'erreur de position (et au masque qui s'appauvrit quand les pixels du bord sont mélangés au
       fond). La période repose sur les **instants** de passage à la position moyenne, où la boule va le plus vite : une erreur
       de position $\delta x$ y devient une erreur de temps $\delta x/v_\text{max}$, minuscule, et elle se moyenne sur
       toutes les périodes.
    """), kind="success")
    return


# <<< SOLUTION

@app.cell(column=2, hide_code=True)
def _(mo):
    mo.md(r"""
    ## Étude de sensibilité : incertitude et résolution spatiale

    On suit la boule dans la vidéo du pendule réduite pour plusieurs **facteurs spatiaux**, et on compare chaque
    trajectoire à celle obtenue sur la vidéo d'origine (la meilleure mesure dont on dispose).
    Pour comparer, on ramène les positions en pixels d'origine : le pixel $i$ de l'image réduite couvre les pixels
    $f\,i$ à $f\,i + f - 1$ de l'image d'origine, son centre est donc en $f\,i + (f-1)/2$.
    L'écart quadratique moyen entre les deux trajectoires est converti en mètres grâce à l'étalonnage.

    *(Cette cellule utilise vos fonctions des TODO 1, 5 et 6, et le pas temporel choisi plus haut.)*

    **Questions :** comment l'incertitude évolue-t-elle avec la taille des pixels ? Proposez une loi d'échelle,
    et comparez-la à l'erreur de quantification $\sigma_q = \Delta x / \sqrt{12}$ (droite en pointillés).
    À partir de quel facteur la mesure devient-elle inutilisable ?
    """)
    return


@app.cell
def _(barycentre, go, infos_pendule, masque_rouge, mo, np, pas_t, reduire_video, sous_echantillonner, video_pendule):
    mo.stop(
        sous_echantillonner(video_pendule[:1], 1, 1) is None
        or masque_rouge(np.zeros((1, 1, 3))) is None
        or barycentre(np.ones((2, 2), dtype=bool)) == (None, None),
        mo.callout(mo.md("Complétez les **TODO 1, 5 et 6** pour lancer l'étude de sensibilité."), kind="warn"),
    )
    _c = infos_pendule.get("metres_par_pixel")
    _echelle = _c if _c else 1.0
    _unite = "m" if _c else "pixel d'origine"
    _facteurs = [1, 2, 3, 4, 6, 8, 12, 16]

    def _trajectoire(f):
        """Positions X ramenées en pixels d'origine (NaN si la boule n'est pas détectée)."""
        _x = [barycentre(masque_rouge(_img))[0] for _img in reduire_video(video_pendule, pas_t.value, f)]
        return np.array([np.nan if _cx is None else f * _cx + (f - 1) / 2 for _cx in _x], dtype=float)

    _reference = _trajectoire(1)
    _tailles, _ecarts, _perdues = [], [], []
    for _f in _facteurs:
        _ecart = _trajectoire(_f) - _reference
        _ok = ~np.isnan(_ecart)
        _perdues.append(int((~_ok).sum()))
        if _f > 1 and _ok.sum() > 0:
            _tailles.append(_f * _echelle)
            _ecarts.append(np.sqrt(np.mean(_ecart[_ok] ** 2)) * _echelle)

    _tailles = np.array(_tailles)
    fig_res = go.Figure()
    fig_res.add_trace(go.Scatter(x=_tailles, y=_ecarts, mode="lines+markers", name="Écart à la référence", line=dict(color="rgb(58,70,245)", width=2)))
    fig_res.add_trace(go.Scatter(x=_tailles, y=_tailles / np.sqrt(12), mode="lines", name="σ_q = Δx/√12", line=dict(color="rgb(23,15,48)", dash="dot")))
    fig_res.update_layout(
        title="Incertitude de position en fonction de la taille des pixels",
        xaxis_title=f"Taille d'un pixel ({_unite})",
        yaxis_title=f"Écart quadratique moyen ({_unite})",
        xaxis_type="log", yaxis_type="log",
        plot_bgcolor="rgba(0,0,0,0)", width=500, height=380, legend=dict(x=0, y=1),
    )
    _pertes = ", ".join(f"{_f} : {_p}" for _f, _p in zip(_facteurs, _perdues) if _p)
    mo.vstack([fig_res, mo.md(f"Images où la boule est perdue (facteur : nombre) : {_pertes or 'aucune'}.")])
    return


# >>> SOLUTION
@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.md(r"""
    ### Réponses attendues (étude de sensibilité)

    L'écart à la référence vaut ≈ 0,06 mm (facteur 2), 0,16 mm (4), 0,36 mm (6), 0,50 mm (8), 0,74 mm (12), 0,95 mm (16).
    Au-delà du facteur 4, il est **proportionnel à la taille du pixel** : écart ≈ $0{,}3\,\sigma_q$ ≈ $0{,}1\,\Delta x$
    (droite parallèle à celle de $\sigma_q$, trois fois plus bas). Le barycentre fait mieux que $\sigma_q$ car il moyenne les
    arrondis de nombreux pixels. La boule n'est jamais perdue jusqu'au facteur 16 (≈ 8 pixels seulement) ; l'écart reste
    ≈ 1 mm, soit 1,5 % de l'amplitude : la mesure de **période** reste utilisable, celle de l'**amplitude** devient grossière.
    """), kind="success")
    return


# <<< SOLUTION

if __name__ == "__main__":
    app.run()
