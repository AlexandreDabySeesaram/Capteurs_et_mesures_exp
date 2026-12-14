# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "numpy",
#     "opencv-python",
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
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import io
    import json
    import zipfile
    import cv2
    import numpy as np
    import plotly.graph_objects as go
    import PIL.Image  # utilisé par mo.image pour afficher des tableaux NumPy

    return cv2, go, io, json, mo, np, zipfile


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Suivi du pendule de Huygens avec OpenCV

    Dans le **pendule cycloïdal** de Huygens (1673), le fil s'enroule de part et d'autre sur deux **joues** en forme
    d'arc de cycloïde. La masse décrit alors elle-même une cycloïde, et la période des oscillations
    **ne dépend plus de leur amplitude** (isochronisme), contrairement au pendule simple :

    $$T = 2\pi\sqrt{\frac{L}{g}} \quad \text{quelle que soit l'amplitude,}$$

    où $L$ est la longueur du fil. Ce notebook montre comment suivre un objet quand un simple
    masque de couleur ne suffit plus, et l'applique à la **vérification expérimentale** de la prédiction de Huygens,
    en mesurant la période pour plusieurs amplitudes.

    Deux questions de méthode se posent :

    * **comment suivre la masse ?** Elle est en laiton, devant des joues en bois de la même teinte : le masque de couleur
      du TP 1 ne fonctionne plus. On utilise la **corrélation de motif** d'OpenCV, qui reconnaît le motif de l'objet
      (son contour, ses zones claires et sombres), pas sa couleur ;
    * **quelle est l'incertitude sur la période ?** On l'estime à partir des résidus de l'ajustement, et on étudie comment
      elle dépend de la durée enregistrée. C'est elle qui dit si les différences de période entre amplitudes sont réelles.

    /// admonition | Comment travailler dans ce notebook
    * Ce notebook tourne **entièrement dans votre navigateur** : rien à installer.
    * Les cellules marquées **TODO** sont à compléter. Cliquez sur « ::fa6-solid:lightbulb:: Indice » pour obtenir de l'aide.
    * Le notebook est *réactif* : quand vous modifiez une cellule et l'exécutez (`Ctrl/Cmd + Entrée`),
      toutes les cellules qui en dépendent sont ré-exécutées automatiquement.
    * Votre code est conservé dans le navigateur, mais pensez à **télécharger votre notebook**
      (enregistrez avec `Ctrl/Cmd + S`, puis menu ::fa6-solid:bars:: en haut à droite → *Export…* → *Python* → *Export notebook source*) pour le rendre.
    ///

    ## Bibliothèques utilisées

    * OpenCV (`cv2`) pour le traitement d'images ;
    * NumPy pour le calcul numérique ;
    * Plotly pour les graphiques interactifs.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Chargement des vidéos

    Le même pendule a été filmé **quatre fois**, lâché avec des amplitudes différentes. Choisissez une vidéo dans
    la liste, suivez la masse et analysez son mouvement jusqu'en bas du notebook : la période et l'amplitude mesurées
    s'ajoutent alors au **tableau de synthèse** final. Recommencez avec les autres vidéos pour tracer la période
    en fonction de l'amplitude.

    Chaque vidéo a été découpée à l'avance en une suite d'images JPEG regroupées dans une archive,
    avec un petit fichier `video.json` qui donne la fréquence d'images. En effet, la version d'OpenCV qui tourne
    dans le navigateur ne sait pas décoder les fichiers MP4. Chaque image est un tableau NumPy de forme
    `(hauteur, largeur, 3)` dont les canaux sont dans l'ordre **BGR** (bleu, vert, rouge), qui est la convention d'OpenCV.

    Les deux curseurs permettent de dégrader la vidéo : ne garder qu'**une image sur `pas`** (la fréquence d'images
    est divisée d'autant) et **réduire la définition** de l'image (pixels plus gros).
    Commencez sans dégradation, puis revenez-y une fois le suivi terminé.

    *(Ces cellules sont fournies, il n'y a rien à modifier.)*
    """)
    return


@app.cell
def _(mo):
    # Vidéos disponibles, dans le dossier public/ (pour en changer : tools/video_vers_zip.py)
    VIDEOS = {
        "Vidéo 1 (amplitude 20 %)": "tp2_huygens_20.zip",
        "Vidéo 2 (amplitude 45 %)": "tp2_huygens_45.zip",
        "Vidéo 3 (amplitude 70 %)": "tp2_huygens_70.zip",
        "Vidéo 4 (amplitude 95 %)": "tp2_huygens_95.zip",
    }
    choix_video = mo.ui.dropdown(options=VIDEOS, value=list(VIDEOS)[0], label="Vidéo")
    # Résultats des vidéos déjà analysées : {nom de la vidéo: (amplitude, période)}
    get_resultats, set_resultats = mo.state({})
    return choix_video, get_resultats, set_resultats


@app.cell
async def _(choix_video, cv2, io, json, mo, np, zipfile):
    FICHIER_VIDEO = choix_video.value
    nom_video = choix_video.selected_key

    async def lire_octets(chemin):
        """Lit un fichier, localement ou par le réseau (navigateur)."""
        try:
            from pyodide.http import pyfetch  # disponible uniquement dans le navigateur
        except ImportError:
            with open(chemin, "rb") as _f:
                return _f.read()
        _reponse = await pyfetch(str(chemin))
        return await _reponse.bytes()

    _archive = zipfile.ZipFile(io.BytesIO(await lire_octets(mo.notebook_location() / "public" / FICHIER_VIDEO)))
    infos_video = json.loads(_archive.read("video.json"))
    video = [
        cv2.imdecode(np.frombuffer(_archive.read(_nom), np.uint8), cv2.IMREAD_COLOR)
        for _nom in sorted(_archive.namelist())
        if _nom.endswith(".jpg")
    ]
    fps = float(infos_video["fps"])  # fréquence d'acquisition de la caméra (images par seconde)

    # Curseurs de dégradation de la vidéo
    pas = mo.ui.slider(1, 10, value=1, label="Une image sur", show_value=True)
    reduction = mo.ui.slider(steps=[1, 2, 4, 8], value=1, label="Réduction de la définition", show_value=True)
    return fps, infos_video, nom_video, pas, reduction, video


@app.cell(hide_code=True)
def _(choix_video, cv2, fps, infos_video, mo, pas, reduction, video):
    frames = [
        _f if reduction.value == 1
        else cv2.resize(_f, None, fx=1 / reduction.value, fy=1 / reduction.value, interpolation=cv2.INTER_AREA)
        for _f in video[:: pas.value]
    ]
    fps_e = fps / pas.value  # fréquence d'images effective
    first_frame = frames[0]
    frame_h, frame_w = first_frame.shape[:2]

    mo.vstack(
        [
            mo.hstack([choix_video, pas, reduction], justify="start", gap=2),
            mo.md(
                f"**{len(frames)} images** de {frame_w} × {frame_h} pixels, à {fps_e:g} images/s "
                f"(durée : {len(frames) / fps_e:.2f} s).  \n*Source : {infos_video.get('source', '')}.*"
            ),
        ]
    )
    return first_frame, fps_e, frame_h, frame_w, frames


@app.cell(hide_code=True)
def _(cv2, first_frame, mo, np):
    # Masque de couleur réglé sur la teinte de la masse (fourni) : teinte H entre 12 et 28 (orangé), couleur assez saturée (S > 70)
    _hsv = cv2.cvtColor(first_frame, cv2.COLOR_BGR2HSV)
    _masque = cv2.inRange(_hsv, (12, 70, 60), (28, 255, 255)) > 0
    _vis = cv2.cvtColor(first_frame, cv2.COLOR_BGR2RGB)
    _vis[_masque] = (0.4 * _vis[_masque] + [153, 153, 153]).astype(np.uint8)  # pixels retenus éclaircis
    _ys, _xs = np.nonzero(_masque)
    if len(_xs):
        _cx, _cy = int(_xs.mean()), int(_ys.mean())
        cv2.drawMarker(_vis, (_cx, _cy), (245, 70, 58), cv2.MARKER_CROSS, 40, 4)
    mo.vstack(
        [
            mo.md(r"""
    ## Pourquoi pas un masque de couleur ?

    Dans le TP 1, la boule rouge se distinguait du décor par sa seule couleur. Ici, la masse est en **laiton**, devant des joues
    en **bois** de teinte très voisine. Le masque ci-dessous est réglé sur la couleur de la masse (pixels retenus éclaircis) :
    il retient aussi les joues, qui comptent bien plus de pixels, et son barycentre (croix rouge) tombe loin de la masse.
    Aucun réglage de seuils ne sépare proprement les deux, et ce cas est courant en pratique : objet métallique,
    reflets, décor chargé, caméra en niveaux de gris.

    Il faut donc reconnaître l'objet à son **motif** (contour, zones claires et sombres) : c'est ce que fait la corrélation de motif.
    *(Cellule fournie.)*
    """),
            mo.image(_vis, width=450),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Principe du suivi : la corrélation de motif (*template matching*)

    On reconnaît la masse à son **motif** (son contour sur le fond, la répartition des zones claires et sombres à
    l'intérieur : ombre, reflet) plutôt qu'à sa couleur, par **corrélation de motif** :

    1. on découpe dans la première image le **motif** $T$ : la petite image contenue dans le rectangle que vous placez
       autour de la masse ;
    2. pour chaque nouvelle image $I$, on fait glisser le motif sur toute l'image et on calcule en chaque
       position $(x, y)$ un **coefficient de corrélation normalisé** $R(x, y)$ (formule ci-dessous) ;
    3. la position du motif dans la nouvelle image est celle où $R$ est **maximal** ($R = 1$ pour une correspondance parfaite).

    $$R(x,y) = \frac{\sum_{x',y'} T'(x',y')\, I'(x+x', y+y')}{\sqrt{\sum_{x',y'} T'(x',y')^2 \sum_{x',y'} I'(x+x',y+y')^2}}$$

    où $T'$ et $I'$ sont le motif et la portion d'image auxquels on a retranché leur moyenne.

    OpenCV fournit ce calcul avec `cv2.matchTemplate(image, motif, cv2.TM_CCOEFF_NORMED)`,
    qui renvoie la carte $R$, et `cv2.minMaxLoc(R)`, qui renvoie `(min_val, max_val, min_loc, max_loc)`.
    Les positions `min_loc` et `max_loc` sont des couples `(x, y)`.

    Pourquoi OpenCV plutôt que NumPy ? Pour chaque image, il faut calculer $R$ en **toutes** les positions du motif : pour une image
    de 854 × 480 pixels et un motif de 60 × 60, cela fait de l'ordre de $10^9$ multiplications par image. OpenCV le fait
    en code compilé, avec des transformées de Fourier rapides, en quelques millisecondes ; une boucle Python serait des
    milliers de fois plus lente.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Les briques du suivi

    Avant de lancer le suivi, complétez les trois fonctions dont il a besoin.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 1 : du centre au coin supérieur gauche

    Les curseurs de sélection (plus bas) donnent le **centre** $(c_x, c_y)$, la largeur $w$ et la hauteur $h$ du rectangle.
    Calculez les coordonnées `(x1, y1)` du **coin supérieur gauche** (en pixels entiers, et jamais négatives),
    puis le rectangle au format OpenCV `bbox = (x1, y1, w, h)`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md(
                r"""
                Le coin supérieur gauche est à une demi-largeur à gauche et une demi-hauteur au-dessus du centre :
                $x_1 = c_x - w/2$. Utilisez la division entière `//` pour obtenir un entier,
                et `max(0, ...)` pour ne pas sortir de l'image.
                """
            )
        }
    )
    return


@app.cell
def _(bbox_h, bbox_w, bbox_x, bbox_y):
    _cx = bbox_x.value
    _cy = bbox_y.value
    _bw = bbox_w.value
    _bh = bbox_h.value

    # >>> ETUDIANT
    # # TODO 1 : remplacer None par les bonnes expressions
    # x1 = None
    # y1 = None
    # <<< ETUDIANT
    # >>> SOLUTION
    x1 = max(0, _cx - _bw // 2)
    y1 = max(0, _cy - _bh // 2)
    # <<< SOLUTION

    bbox = None if (x1 is None or y1 is None) else (int(x1), int(y1), _bw, _bh)
    return (bbox,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 2 : localiser le motif dans une image

    Complétez la fonction `localiser(frame, motif)` qui renvoie le triplet `(x, y, score)` :
    `(x, y)` est le **coin supérieur gauche** de la meilleure correspondance du motif dans l'image,
    et `score` la valeur maximale de corrélation correspondante.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md(
                "Calculez d'abord la carte de corrélation `R = cv2.matchTemplate(frame, motif, cv2.TM_CCOEFF_NORMED)`."
            ),
            "::fa6-solid:lightbulb:: Indice 2": mo.md(
                "`_, score, _, (x, y) = cv2.minMaxLoc(R)` récupère directement la valeur et la position du maximum."
            ),
        }
    )
    return


@app.cell
def _(cv2):
    def localiser(frame, motif):
        """Renvoie (x, y, score) : coin supérieur gauche de la meilleure correspondance et son score."""
        # >>> ETUDIANT
        # # TODO 2 : calculer la carte de corrélation puis la position de son maximum
        # x, y, score = None, None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        R = cv2.matchTemplate(frame, motif, cv2.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv2.minMaxLoc(R)
        # <<< SOLUTION
        return x, y, score

    return (localiser,)


@app.cell(hide_code=True)
def _(localiser, mo, np):
    # Vérification automatique du TODO 2 : un motif découpé dans une image aléatoire
    # doit être retrouvé exactement à sa place.
    def _verifier():
        _image = np.random.default_rng(0).integers(0, 256, size=(120, 160, 3), dtype=np.uint8)
        _x1, _y1, _bw, _bh = 97, 41, 30, 25
        _motif = _image[_y1 : _y1 + _bh, _x1 : _x1 + _bw].copy()
        try:
            _x, _y, _s = localiser(_image, _motif)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `localiser` a levé une erreur : `{_e!r}`"), kind="danger")
        if _x is None:
            return mo.callout(mo.md("**TODO 2** pas encore complété."), kind="warn")
        if (_x, _y) == (_x1, _y1) and _s > 0.99:
            return mo.callout(mo.md(f"::fa6-solid:check:: `localiser` retrouve le motif en ({_x}, {_y}) avec un score de {_s:.3f}."), kind="success")
        return mo.callout(
            mo.md(f"::fa6-solid:xmark:: Attendu ({_x1}, {_y1}) avec un score ≈ 1, obtenu ({_x}, {_y}) avec un score {_s}."),
            kind="danger",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 3 : position du centre

    Complétez la fonction `centre(x, y, w, h)` qui renvoie les coordonnées `(center_x, center_y)` du **centre**
    d'un rectangle de coin supérieur gauche `(x, y)`, de largeur `w` et de hauteur `h` (en pixels entiers).
    Elle sert, pendant le suivi, à enregistrer la position du pendule à chaque image.
    """)
    return


@app.cell
def _():
    def centre(x, y, w, h):
        """Renvoie (center_x, center_y), centre du rectangle (x, y, w, h), en pixels entiers."""
        # >>> ETUDIANT
        # # TODO 3 : coordonnées du centre du rectangle
        # center_x, center_y = None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        center_x = x + w // 2
        center_y = y + h // 2
        # <<< SOLUTION
        return center_x, center_y

    return (centre,)


@app.cell(hide_code=True)
def _(centre, mo):
    # Vérification automatique du TODO 3
    def _verifier():
        try:
            _c = centre(10, 20, 30, 40)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `centre` a levé une erreur : `{_e!r}`"), kind="danger")
        if _c == (None, None):
            return mo.callout(mo.md("**TODO 3** pas encore complété."), kind="warn")
        if tuple(_c) == (25, 40):
            return mo.callout(mo.md("::fa6-solid:check:: `centre` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour (10, 20, 30, 40), attendu `(25, 40)`, obtenu `{_c}`."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Sélection de la zone et suivi

    Déplacez les curseurs pour centrer le **rectangle rouge** sur la masse du pendule :
    le rectangle doit contenir toute la masse, sans trop de fond autour.
    Dans OpenCV, un rectangle (*bounding box*) est décrit par `(x, y, w, h)` où `(x, y)` est le **coin supérieur gauche**
    (l'axe $y$ est orienté **vers le bas**) et `(w, h)` la largeur et la hauteur.

    Cliquez ensuite sur **« Lancer le suivi »** : la vidéo du suivi s'affiche juste en dessous.
    On obtient une liste `positions` dont chaque élément est `[numéro d'image, x_centre, y_centre]`.
    """)
    return


@app.cell(hide_code=True)
def _(frame_h, frame_w, mo):
    # Curseurs interactifs pour choisir le rectangle (valeurs par défaut au centre de l'image)
    bbox_x = mo.ui.slider(0, frame_w, value=frame_w // 2, label="Centre X du rectangle", show_value=True)
    bbox_y = mo.ui.slider(0, frame_h, value=frame_h // 2, label="Centre Y du rectangle", show_value=True)
    bbox_w = mo.ui.slider(10, frame_w // 2, value=min(60, frame_w // 2), label="Largeur", show_value=True)
    bbox_h = mo.ui.slider(10, frame_h // 2, value=min(60, frame_h // 2), label="Hauteur", show_value=True)
    run_button = mo.ui.run_button(label="Lancer le suivi")

    roi_controls = mo.hstack([bbox_x, bbox_y, bbox_w, bbox_h], justify="space-between", wrap=True)
    return bbox_h, bbox_w, bbox_x, bbox_y, roi_controls, run_button


@app.cell(hide_code=True)
def _(bbox, cv2, first_frame, mo, roi_controls, run_button):
    if bbox is None:
        _img_output = mo.callout(mo.md("Complétez le **TODO 1** pour afficher le rectangle."), kind="warn")
    else:
        # On dessine sur une copie de la première image
        _draw_frame = first_frame.copy()
        _x1, _y1, _bw, _bh = bbox
        cv2.rectangle(_draw_frame, (_x1, _y1), (_x1 + _bw, _y1 + _bh), (0, 0, 255), 2)
        # Conversion BGR -> RGB pour l'affichage
        _img_output = mo.image(cv2.cvtColor(_draw_frame, cv2.COLOR_BGR2RGB), width=320)  # aperçu réduit : la vidéo du suivi reste visible juste en dessous

    mo.vstack(
        [
            mo.md("Ajustez la zone à suivre :"),
            roi_controls,
            mo.md(f"Rectangle courant `(x, y, w, h)` = `{bbox}`"),
            _img_output,
            run_button,
        ]
    )
    return


@app.cell(hide_code=True)
def _(bbox, centre, cv2, frames, localiser, mo, run_button):
    positions = []
    if bbox is None:
        mo.output.replace(mo.callout(mo.md("Complétez d'abord le **TODO 1**."), kind="warn"))
    elif not run_button.value:
        mo.output.replace(
            mo.callout(
                mo.md("Placez le rectangle rouge sur la masse du pendule, puis cliquez sur **« Lancer le suivi »** : la vidéo s'affichera ici."),
                kind="info",
            )
        )
    else:
        x, y, w, h = bbox
        motif = frames[0][y : y + h, x : x + w].copy()

        for frame_num, frame in enumerate(frames, start=1):
            x, y, score = localiser(frame, motif)
            if x is None:
                mo.output.replace(mo.callout(mo.md("Complétez d'abord le **TODO 2**."), kind="warn"))
                positions = []
                break

            center_x, center_y = centre(x, y, w, h)
            if center_x is None or center_y is None:
                mo.output.replace(mo.callout(mo.md("Complétez le **TODO 3**."), kind="warn"))
                positions = []
                break

            positions.append([frame_num, center_x, center_y])

            # Affichage (une image sur deux pour aller plus vite dans le navigateur)
            if frame_num % 2 == 1 or frame_num == len(frames):
                _vis = frame.copy()
                cv2.rectangle(_vis, (x, y), (x + w, y + h), (58, 70, 245), 2)
                cv2.circle(_vis, (int(center_x), int(center_y)), max(2, int(0.1 * min(h, w))), (58, 70, 245), -1)
                cv2.putText(_vis, f"image {frame_num}  ({center_x},{center_y})  score {score:.2f}",
                            (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (58, 70, 245), 2)
                _small = cv2.resize(_vis, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
                mo.output.replace(mo.image(cv2.cvtColor(_small, cv2.COLOR_BGR2RGB), width=450))
    return (positions,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Post-traitement

    On trace les coordonnées $x$ et $y$ du centre en fonction du numéro d'image. Le curseur permet de n'analyser
    qu'une **partie de l'enregistrement** (les premières images) : toute l'analyse qui suit en dépend.
    Commencez avec l'enregistrement complet ; vous y reviendrez pour étudier l'incertitude.
    """)
    return


@app.cell
def _(mo):
    part_analysee = mo.ui.slider(start=0.3, stop=1.0, step=0.05, value=1.0, label="Part de l'enregistrement analysée", show_value=True)
    return (part_analysee,)


@app.cell
def _(go, mo, np, part_analysee, positions):
    mo.stop(
        len(positions) == 0,
        mo.callout(mo.md("Lancez le suivi pour afficher la trajectoire."), kind="info"),
    )
    positions_1 = np.array(positions, dtype=float)
    positions_1 = positions_1[: max(10, int(round(part_analysee.value * len(positions_1))))]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=positions_1[:, 0], y=positions_1[:, 1], mode="lines", name="X", line=dict(color="rgb(58,70,245)")))
    fig.add_trace(go.Scatter(x=positions_1[:, 0], y=positions_1[:, 2], mode="lines", name="Y", line=dict(color="rgb(23,15,48)")))
    fig.update_layout(
        title="Position en fonction du temps",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Numéro d'image",
        yaxis_title="Position (pixels)",
        legend=dict(x=0, y=1),
        width=900,
        height=500,
    )
    mo.vstack([part_analysee, mo.md(f"{len(positions_1)} images analysées sur {len(positions)}."), fig])
    return (positions_1,)


@app.cell(hide_code=True)
def _(go, mo, positions_1):
    # Trajectoire dans le plan de l'image (fournie)
    fig_traj = go.Figure()
    fig_traj.add_trace(go.Scatter(x=positions_1[:, 1], y=positions_1[:, 2], mode="markers", marker=dict(size=4, color=positions_1[:, 0], colorscale="Blues")))
    fig_traj.update_layout(
        title="Trajectoire de la masse dans l'image",
        xaxis_title="x (pixels)",
        yaxis_title="y (pixels, vers le bas)",
        yaxis=dict(autorange="reversed", scaleanchor="x"),
        plot_bgcolor="rgba(0,0,0,0)",
        width=900,
        height=380,
    )
    mo.vstack([fig_traj, mo.md("**Question :** cette trajectoire est-elle un arc de cercle, comme pour un pendule simple ? Comparez sa forme à celle des joues.")])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Analyse spectrale (transformée de Fourier)

    ### TODO 4 : fréquence dominante

    On cherche la fréquence d'oscillation du pendule à partir de la coordonnée $x$ :

    1. retirez la moyenne du signal (`x_detrended`), sinon le pic à fréquence nulle domine le spectre ;
    2. calculez l'amplitude de sa transformée de Fourier discrète pour les fréquences positives (`fft_vals`) ;
    3. calculez les fréquences associées (`freqs`), en **cycles par image** ;
    4. trouvez la fréquence `peak_freq` pour laquelle l'amplitude est maximale.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("Pour un signal réel, `np.fft.rfft(signal)` calcule la TFD pour les fréquences positives ; prenez-en la valeur absolue avec `np.abs`."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md("`np.fft.rfftfreq(n, d=1.0)` donne les fréquences (en cycles par unité de `d`) pour un signal de `n` points espacés de `d`."),
            "::fa6-solid:lightbulb:: Indice 3": mo.md("`np.argmax(tableau)` renvoie l'indice du maximum."),
        }
    )
    return


@app.cell
def _(np, positions_1):
    # Numéros d'image et coordonnée X
    frames_vec = positions_1[:, 0]
    x_vec = positions_1[:, 1]

    # >>> ETUDIANT
    # # TODO 4
    # x_detrended = None
    # fft_vals = None
    # freqs = None
    # peak_freq = None
    # <<< ETUDIANT
    # >>> SOLUTION
    # Signal centré (on retire la moyenne)
    x_detrended = x_vec - np.mean(x_vec)

    # Amplitude de la TFD et fréquences associées (cycles/image)
    fft_vals = np.abs(np.fft.rfft(x_detrended))
    freqs = np.fft.rfftfreq(len(x_vec), d=1.0)

    peak_freq = freqs[np.argmax(fft_vals)]
    # <<< SOLUTION
    return fft_vals, frames_vec, freqs, peak_freq, x_vec


@app.cell(hide_code=True)
def _(fft_vals, fps_e, freqs, go, mo, peak_freq):
    mo.stop(
        peak_freq is None or fft_vals is None or freqs is None,
        mo.callout(mo.md("Complétez le **TODO 4** pour afficher le spectre."), kind="warn"),
    )
    fig_fft = go.Figure()
    fig_fft.add_trace(go.Bar(x=freqs, y=fft_vals, name="Amplitude spectrale", marker=dict(color="rgb(23,15,48)")))
    fig_fft.update_layout(
        title="Spectre du mouvement du pendule (FFT)",
        xaxis_title="Fréquence (cycles/image)",
        yaxis_title="Amplitude spectrale",
        plot_bgcolor="rgba(0,0,0,0)",
        width=900,
        height=350,
    )
    mo.md(
        f"""
        En calculant la transformée de Fourier discrète de la coordonnée $x$ du pendule, on isole la fréquence dominante de son oscillation :

        * **Fréquence du pic détecté** : `{peak_freq:.4f}` cycles/image
        * **Période d'oscillation** : `{1 / peak_freq:.2f}` images

        La vidéo comptant ${fps_e:g}$ images/s, cela correspond à une fréquence d'oscillation de `{peak_freq * fps_e:.3f} Hz`
        (période de `{1 / (peak_freq * fps_e):.3f} s`).

        **Question :** quelle est la résolution en fréquence $\\Delta f$ de ce spectre (écart entre deux fréquences successives) ?
        Qu'en déduisez-vous sur l'incertitude de la période mesurée ?

        {mo.as_html(fig_fft)}
        """
    )
    return


@app.cell(hide_code=True)
def _(mo, np, peak_freq, x_vec):
    # Fréquence affinée (fournie) : FFT complétée par des zéros (16 fois plus de points),
    # ce qui interpole le spectre entre ses raies et précise la position du pic.
    mo.stop(peak_freq is None)
    _n = 16 * len(x_vec)
    _spectre = np.abs(np.fft.rfft(x_vec - np.mean(x_vec), n=_n))
    peak_fine = np.fft.rfftfreq(_n, d=1.0)[np.argmax(_spectre)]
    mo.md(f"Fréquence du pic affinée (spectre complété par des zéros) : `{peak_fine:.5f}` cycle/image.")
    return (peak_fine,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Ajustement par moindres carrés

    ### TODO 5 : ajustement d'une sinusoïde

    On modélise la position par $x(t) = A \sin(\omega t) + B \cos(\omega t) + C$, avec $\omega = 2\pi f_{\text{pic}}$
    (fréquence affinée `peak_fine`)
    et $t$ le numéro d'image compté à partir de 0. Ce modèle est **linéaire** en $(A, B, C)$ : on peut l'écrire
    $\mathbf{x} \approx M \mathbf{p}$ avec $\mathbf{p} = (A, B, C)$ et la matrice $M$ dont les colonnes sont
    $\sin(\omega t)$, $\cos(\omega t)$ et $1$.

    1. construisez la matrice `M` ;
    2. résolvez le problème aux moindres carrés pour obtenir `params` ;
    3. calculez la courbe ajustée `fit_x`, l'amplitude `amplitude_fit` $=\sqrt{A^2+B^2}$, le centre `offset_fit` $= C$
       et l'écart quadratique moyen des résidus `rmse`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice 1": mo.md("`np.column_stack([a, b, c])` assemble des vecteurs colonne en une matrice ; `np.ones_like(t)` crée un vecteur de 1."),
            "::fa6-solid:lightbulb:: Indice 2": mo.md("`params, _, _, _ = np.linalg.lstsq(M, x_vec, rcond=None)` résout le problème aux moindres carrés ; `M @ params` donne la courbe ajustée."),
            "::fa6-solid:lightbulb:: Indice 3": mo.md("RMSE $= \\sqrt{\\frac{1}{N}\\sum_i (x_i - \\hat x_i)^2}$ : `np.sqrt(np.mean(residus**2))`."),
        }
    )
    return


@app.cell
def _(frames_vec, mo, np, peak_fine, x_vec):
    omega = 2 * np.pi * peak_fine
    t_vals = frames_vec - 1  # temps en images, à partir de 0

    # >>> ETUDIANT
    # # TODO 5
    # M = None
    # params = None
    # fit_x = None
    # amplitude_fit = None
    # offset_fit = None
    # rmse = None
    # <<< ETUDIANT
    # >>> SOLUTION
    # Matrice du modèle linéaire
    M = np.column_stack([np.sin(omega * t_vals), np.cos(omega * t_vals), np.ones_like(t_vals)])

    # Résolution aux moindres carrés
    params, _, _, _ = np.linalg.lstsq(M, x_vec, rcond=None)
    fit_x = M @ params

    # Paramètres physiques et résidus
    amplitude_fit = np.sqrt(params[0] ** 2 + params[1] ** 2)
    offset_fit = params[2]
    residuals = x_vec - fit_x
    rmse = np.sqrt(np.mean(residuals**2))
    # <<< SOLUTION
    return amplitude_fit, fit_x, offset_fit, rmse


@app.cell(hide_code=True)
def _(amplitude_fit, fit_x, frames_vec, go, mo, offset_fit, rmse, x_vec):
    mo.stop(
        fit_x is None or rmse is None,
        mo.callout(mo.md("Complétez le **TODO 5** pour afficher l'ajustement."), kind="warn"),
    )
    fig_fit = go.Figure()
    fig_fit.add_trace(go.Scatter(x=frames_vec, y=x_vec, mode="markers", name="X mesuré (OpenCV)", marker=dict(color="rgb(58,70,245)", size=6)))
    fig_fit.add_trace(go.Scatter(x=frames_vec, y=fit_x, mode="lines", name="Sinusoïde ajustée", line=dict(color="rgb(245,70,58)", width=2)))
    fig_fit.update_layout(
        title="Trajectoire mesurée et ajustement",
        xaxis_title="Numéro d'image",
        yaxis_title="Coordonnée X (pixels)",
        plot_bgcolor="rgba(0,0,0,0)",
        width=900,
        height=380,
        legend=dict(x=0, y=1),
    )
    _fig_res = go.Figure()
    _fig_res.add_trace(go.Scatter(x=frames_vec, y=x_vec - fit_x, mode="markers", marker=dict(color="rgb(23,15,48)", size=4)))
    _fig_res.update_layout(title="Résidus de l'ajustement", xaxis_title="Numéro d'image", yaxis_title="Mesure − modèle (pixels)", plot_bgcolor="rgba(0,0,0,0)", width=900, height=260)
    mo.md(
        f"""
        ## Ajustement par moindres carrés et bruit de suivi

        L'ajustement de la position mesurée du pendule par un modèle sinusoïdal donne :

        * **Amplitude d'oscillation ajustée** : `{amplitude_fit:.2f}` pixels
        * **Centre d'oscillation ajusté** : `{offset_fit:.2f}` pixels
        * **Écart-type des résidus (RMSE)** : `{rmse:.4f}` pixels

        Le **RMSE** mesure l'écart moyen entre la position suivie et un modèle sinusoïdal parfait. Il englobe le bruit
        de la caméra, la dérive de l'algorithme de suivi et les perturbations physiques réelles
        (par exemple l'amortissement, ou le fait que les grandes oscillations d'un pendule ne sont pas exactement sinusoïdales).

        {mo.as_html(fig_fit)}

        {mo.as_html(_fig_res)}
        """
    )
    return


@app.cell(hide_code=True)
def _(amplitude_fit, frames_vec, mo, np, peak_fine, x_vec):
    # Affinage de la fréquence (fourni, à lire après le TODO 5) : on refait l'ajustement pour des fréquences
    # voisines du pic et on garde celle qui donne le plus petit RMSE ; on recommence en resserrant l'intervalle.
    mo.stop(amplitude_fit is None)
    _t = frames_vec - 1

    def _ajuster(f):
        _M = np.column_stack([np.sin(2 * np.pi * f * _t), np.cos(2 * np.pi * f * _t), np.ones_like(_t)])
        _p = np.linalg.lstsq(_M, x_vec, rcond=None)[0]
        return np.sqrt(np.mean((x_vec - _M @ _p) ** 2)), np.hypot(_p[0], _p[1])

    def _rmse(f):
        return _ajuster(f)[0]

    f_fit, _demi = peak_fine, 1 / len(x_vec)  # départ : pic de la FFT, à ± une résolution spectrale
    for _ in range(4):
        _essais = np.linspace(f_fit - _demi, f_fit + _demi, 201)
        f_fit = _essais[np.argmin([_rmse(_f) for _f in _essais])]
        _demi = 2 * _demi / 200
    rmse_fit, amplitude_fine = _ajuster(f_fit)
    mo.md(f"Fréquence affinée par ajustement : `{f_fit:.6f}` cycle/image (RMSE `{rmse_fit:.3f}` pixels, amplitude `{amplitude_fine:.1f}` pixels).")
    return amplitude_fine, f_fit, rmse_fit


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Incertitude sur la période

    Quelle confiance accorder à la période mesurée ? Si les résidus de l'ajustement forment un **bruit aléatoire**
    d'écart-type $\sigma$ (le RMSE), indépendant d'une image à l'autre, la théorie des moindres carrés donne
    l'incertitude-type sur la fréquence ajustée, en cycles par image :

    $$u(f) = \frac{\sqrt{3}}{\pi}\,\frac{\sigma}{A}\,\frac{1}{N^{3/2}},$$

    où $A$ est l'amplitude ajustée et $N$ le nombre d'images analysées. C'est une incertitude **de type A**, évaluée
    à partir de la dispersion des mesures elles-mêmes. Elle diminue comme $N^{-3/2}$ : un enregistrement deux fois plus
    long a deux fois plus de points, **et** une erreur de fréquence y produit un déphasage deux fois plus grand à la fin,
    donc plus facile à détecter.

    La période vaut $T = 1/(f\,f_e)$, où $f_e$ est la fréquence d'images ; son incertitude s'en déduit par
    $u(T) = u(f) / (f^2 f_e)$.

    ### TODO 6 : incertitude sur la fréquence et la période

    Complétez la fonction `incertitude_periode(f, rmse, amplitude, n, fe)` qui renvoie le couple `(u_f, u_T)` :
    l'incertitude-type sur la fréquence (en cycles par image) et sur la période (en secondes).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md("`u_f = np.sqrt(3) / np.pi * rmse / amplitude / n**1.5`, puis `u_T = u_f / (f**2 * fe)`."),
        }
    )
    return


@app.cell
def _(np):
    def incertitude_periode(f, rmse, amplitude, n, fe):
        """Incertitudes-types sur la fréquence ajustée (cycles/image) et sur la période (s)."""
        # >>> ETUDIANT
        # # TODO 6
        # u_f, u_T = None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        u_f = np.sqrt(3) / np.pi * rmse / amplitude / n**1.5
        u_T = u_f / (f**2 * fe)
        # <<< SOLUTION
        return u_f, u_T

    return (incertitude_periode,)


@app.cell(hide_code=True)
def _(incertitude_periode, mo, np):
    # Vérification automatique du TODO 6
    def _verifier():
        try:
            _r = incertitude_periode(0.0131, 1.0, 100.0, 240, 60.0)
        except Exception as _e:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `incertitude_periode` a levé une erreur : `{_e!r}`"), kind="danger")
        if _r is None or _r[0] is None:
            return mo.callout(mo.md("**TODO 6** pas encore complété."), kind="warn")
        if np.allclose(_r, (1.48284e-6, 1.44012e-4), rtol=1e-4):
            return mo.callout(mo.md("::fa6-solid:check:: `incertitude_periode` est correct."), kind="success")
        return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour f = 0,0131, RMSE = 1, A = 100, N = 240, f_e = 60, attendu `(1.483e-06, 1.440e-04)`, obtenu `{_r}`."), kind="danger")

    _verifier()
    return


@app.cell(hide_code=True)
def _(amplitude_fine, f_fit, fps_e, incertitude_periode, mo, rmse_fit, x_vec):
    # Incertitude calculée avec le RMSE et l'amplitude de l'ajustement à la fréquence affinée f_fit
    _uf, u_T = incertitude_periode(f_fit, rmse_fit, amplitude_fine, len(x_vec), fps_e)
    mo.stop(u_T is None, mo.callout(mo.md("Complétez le **TODO 6** pour estimer l'incertitude."), kind="warn"))
    T_mes = 1 / (f_fit * fps_e)
    _dT_fft = (1 / len(x_vec)) / (f_fit**2 * fps_e)  # écart de période correspondant à une raie de la FFT
    mo.md(f"""
    * Période mesurée : $T$ = `{T_mes:.5f}` s, incertitude-type $u(T)$ = `{u_T * 1000:.3f}` ms
      (`{100 * u_T / T_mes:.3f}` %). Résultat : $T$ = `{T_mes:.4f}` ± `{2 * u_T * 1000:.2f}` ms (incertitude élargie, environ 95 %).
    * Pour comparaison, deux raies voisines de la FFT correspondent à des périodes distantes de `{_dT_fft * 1000:.0f}` ms,
      et l'intervalle entre deux images vaut `{1000 / fps_e:.1f}` ms.
    """)
    return T_mes, u_T


@app.cell(hide_code=True)
def _(T_mes, amplitude_fit, infos_video, mo, nom_video, np, reduction, set_resultats, u_T):
    # Isochronisme (fourni) : période mesurée, période du pendule de Huygens et d'un pendule simple de même longueur.
    mo.stop(amplitude_fit is None or u_T is None)
    _L = infos_video.get("physique", {}).get("longueur_fil_m")
    _c = infos_video.get("metres_par_pixel")
    if _L is None or _c is None:
        set_resultats(lambda _d: {**_d, nom_video: (None, T_mes, u_T)})
        _texte = f"Période mesurée : `{T_mes:.5f}` s. *(Longueur du fil ou étalonnage absents de `video.json` : comparaison impossible.)*"
    else:
        _T0 = 2 * np.pi * np.sqrt(_L / 9.81)
        # Angle initial du fil déduit de l'amplitude en x : x = (L/4) (2 theta + sin 2 theta) pour la cycloïde
        _A = amplitude_fit * _c * reduction.value
        _th = np.linspace(0, np.pi / 2, 2001)
        _theta0 = float(np.interp(_A, _L / 4 * (2 * _th + np.sin(2 * _th)), _th))
        _Ts = _T0 * (1 + _theta0**2 / 16 + 11 * _theta0**4 / 3072)
        set_resultats(lambda _d: {**_d, nom_video: (float(np.degrees(_theta0)), T_mes, u_T)})
        _texte = f"""
    * Longueur du fil $L$ = `{_L:.3f}` m ; amplitude mesurée `{1000 * _A:.0f}` mm, soit un angle du fil $\\theta_0 \\approx$ `{np.degrees(_theta0):.0f}`°.
    * **Période mesurée** : `{T_mes:.5f}` s ± `{2 * u_T * 1000:.2f}` ms.
    * Pendule de Huygens, $2\\pi\\sqrt{{L/g}}$ : `{_T0:.5f}` s. Écart : `{1000 * (T_mes - _T0):+.2f}` ms, soit `{(T_mes - _T0) / u_T:+.1f}` $u(T)$.
    * Pendule simple de même longueur et même $\\theta_0$ : `{_Ts:.5f}` s. Écart : `{1000 * (T_mes - _Ts):+.1f}` ms, soit `{(T_mes - _Ts) / u_T:+.0f}` $u(T)$.
    """
    mo.md(f"""
    ## Comparaison aux modèles

    On compare la période mesurée à celle du pendule de Huygens, $T = 2\\pi\\sqrt{{L/g}}$, et à celle d'un
    **pendule simple** de même longueur lâché avec le même angle initial du fil $\\theta_0$, pour lequel
    $T \\approx 2\\pi\\sqrt{{L/g}}\\,\\left(1 + \\theta_0^2/16 + 11\\,\\theta_0^4/3072\\right)$, en comparant les écarts
    à l'incertitude $u(T)$. *(Cellule fournie.)*

    {_texte}
    """)
    return


@app.cell(hide_code=True)
def _(get_resultats, go, infos_video, mo, np):
    # Synthèse (fournie) : période en fonction de l'amplitude, pour toutes les vidéos analysées
    _res = get_resultats()
    mo.stop(len(_res) == 0, mo.callout(mo.md("Le tableau de synthèse se remplira quand vous aurez analysé une première vidéo."), kind="info"))
    _items = sorted(_res.items())
    _lignes = "\n    ".join(
        f"| {_nom} | {'—' if _a is None else f'{_a:.0f}'} | {_T:.5f} | {2 * _u * 1000:.2f} |" for _nom, (_a, _T, _u) in _items
    )
    _fig = go.Figure()
    _pts = [(_a, _T, _u) for _a, _T, _u in _res.values() if _a is not None]
    if _pts:
        _fig.add_trace(
            go.Scatter(
                x=[_p[0] for _p in _pts], y=[_p[1] for _p in _pts], mode="markers", name="Mesures (± 2u)",
                error_y=dict(type="data", array=[2 * _p[2] for _p in _pts]), marker=dict(size=9, color="rgb(58,70,245)"),
            )
        )
    _L = infos_video.get("physique", {}).get("longueur_fil_m")
    if _L is not None:
        _th = np.linspace(0, np.radians(80), 100)
        _T0 = 2 * np.pi * np.sqrt(_L / 9.81)
        _fig.add_trace(go.Scatter(x=np.degrees(_th), y=np.full_like(_th, _T0), mode="lines", name="Pendule de Huygens", line=dict(color="rgb(23,15,48)")))
        _fig.add_trace(go.Scatter(x=np.degrees(_th), y=_T0 * (1 + _th**2 / 16 + 11 * _th**4 / 3072), mode="lines", name="Pendule simple", line=dict(color="rgb(245,70,58)", dash="dash")))
    _fig.update_layout(
        title="Période en fonction de l'amplitude", xaxis_title="Angle initial du fil θ0 (°)", yaxis_title="Période (s)",
        plot_bgcolor="rgba(0,0,0,0)", width=750, height=380, legend=dict(x=0, y=1),
    )
    mo.md(f"""
    ## Synthèse : la période dépend-elle de l'amplitude ?

    | Vidéo | Angle initial du fil θ0 (°) | Période mesurée (s) | Incertitude élargie $2u(T)$ (ms) |
    |:--|--:|--:|--:|
    {_lignes}

    {mo.as_html(_fig)}

    Zoomez sur les points de mesure (sélection à la souris) pour voir les barres d'incertitude.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Questions

    **Suivi par corrélation**

    1. Recommencez le suivi avec un rectangle beaucoup plus grand que la masse, puis beaucoup plus petit. Que constatez-vous ?
       Pourquoi un motif qui contient du fond (et un bout de joue) peut-il être trompé ?
    2. Le score de corrélation affiché pendant le suivi varie-t-il au cours du mouvement ? Pourquoi ?
       *(Pensez à l'éclairage, au flou de bougé et à ce qui entoure la masse.)*

    **Incertitude sur la période**

    3. Comparez l'incertitude $u(T)$ à l'écart entre deux raies de la FFT et à l'intervalle entre deux images.
       Comment peut-on mesurer une période bien mieux qu'à une image près ?
    4. Faites varier la **part de l'enregistrement analysée**. Vérifiez que $u(T)$ varie à peu près comme $N^{-3/2}$.
       La période mesurée reste-t-elle dans l'intervalle $\pm 2u(T)$ ?
    5. Regardez les **résidus** de l'ajustement (mesure moins modèle) : forment-ils un bruit aléatoire, comme le suppose
       la formule de $u(f)$ ? Pour le pendule de Huygens, c'est l'abscisse curviligne $s$ le long de la cycloïde qui est
       exactement sinusoïdale, pas $x$. Quel autre phénomène, absent du modèle, donne aux résidus une forme régulière ?
    6. Dégradez la vidéo (une image sur 5, définition réduite par 4) : comment évoluent le RMSE et $u(T)$ ?

    **Conclusion**

    7. Les écarts entre les périodes mesurées aux différentes amplitudes sont-ils plus petits que leurs barres d'incertitude ?
       De combien un pendule simple de même longueur s'en écarterait-il ? Concluez sur l'isochronisme du pendule de Huygens.
    8. L'écart à $2\pi\sqrt{L/g}$ est-il grand devant $u(T)$ ? Si oui, proposez des explications : erreur sur $L$, valeur de $g$,
       modèle d'ajustement sans amortissement, fréquence d'images de la caméra… Lesquelles sont des erreurs systématiques ?
    9. On veut en déduire $g = 4\pi^2 L/T^2$. Avec $u(L) = 1$ mm, quelle est la source d'incertitude dominante ?
    """)
    return


# >>> SOLUTION
@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.md(r"""
    ### Réponses attendues

    *Valeurs obtenues avec le corrigé (fil $L$ = 0,4 m, période théorique $2\pi\sqrt{L/g}$ = 1,26875 s, 240 images à 60 images/s).*

    1. **Taille du motif.** Trop grand, le motif contient surtout du **fond immobile** (et un bout de joue) : la corrélation
       reste bonne quand la masse se décale un peu, le rectangle « traîne » ou reste accroché au décor. Trop petit, il
       ne contient qu'une zone presque uniforme de laiton : plusieurs positions donnent le même score, le suivi saute,
       par exemple vers les joues de même couleur. Le bon motif englobe la masse avec un peu de marge.
    2. **Score.** Il baisse quand la masse passe en bas (vitesse maximale : **flou de bougé**) et quand elle approche des
       joues (le fond autour du motif change). L'éclairage et les reflets changent aussi avec la position. Le score est
       maximal aux extrêmes, où la masse est presque immobile, dans un environnement proche de celui de la première image.
    3. **Résolution.** $u(T) \approx 0{,}24$ ms, contre ≈ 16,7 ms entre deux images, et une résolution FFT de
       $\Delta f = 1/4\text{ s} = 0{,}25$ Hz (soit ≈ 0,4 s sur la période !). L'ajustement exploite **toutes** les images
       à la fois : chaque point apporte un peu d'information sur la phase, et l'incertitude décroît en $N^{-3/2}$.
    4. **Durée analysée.** Vidéo 4 : $u(T)$ = 0,54 ms (100 %) et 1,55 ms (50 %), rapport 2,9 ≈ $2^{3/2}$ = 2,8. La période
       passe de 1,2680 à 1,2651 s, à ≈ 2 $u(T)$ : l'accord est limite, car le modèle sans amortissement n'est pas exact et le
       biais dépend de la fenêtre analysée.
    5. **Résidus.** Non : ils forment une oscillation régulière dont l'enveloppe grandit aux deux bouts de l'enregistrement.
       C'est l'**amortissement** (l'amplitude décroît, le modèle à amplitude constante est trop petit au début et trop
       grand à la fin), auquel s'ajoute, aux grandes amplitudes, la petite distorsion entre $x$ et $s$ (harmonique $3f$).
    6. **Dégradation** (vidéo 1). RMSE ≈ 3,0 px ; $u(T)$ = 0,24 ms. Une image sur 5 : $u(T)$ = 0,55 ms (≈ $\sqrt5$ fois plus,
       car $N$ est divisé par 5 mais l'intervalle de temps couvert reste le même). Définition / 4 : RMSE ≈ 0,8 px réduit
       (≈ 3,2 px d'origine, inchangé) et $u(T)$ = 0,33 ms. Les deux : 0,73 ms. Le RMSE est dominé par l'écart au modèle
       (amortissement), pas par la quantification : réduire la définition coûte peu.
    7. **Isochronisme.** Les quatre périodes (1,26809 ; 1,26806 ; 1,26807 ; 1,26799 s) diffèrent d'au plus 0,1 ms, moins que
       leurs barres ($u$ = 0,24 à 0,54 ms). Un pendule simple de même longueur aux mêmes amplitudes (≈ 11°, 25°, 42°, 81°)
       serait plus lent de 2,8 ms, 15 ms, 44 ms et 178 ms. Le pendule cycloïdal est isochrone à la précision de la mesure.
    8. **Écart à la théorie.** $T_\text{mes} - T_\text{th} \approx -0{,}7$ ms ≈ $-3\,u(T)$ : significatif. L'explication
       principale est le **modèle sans amortissement** : avec un taux d'amortissement de 0,4 %, l'ajustement à amplitude
       constante biaise la période d'environ −0,05 %, soit −0,67 ms. Autres causes possibles : erreur sur $L$, valeur de $g$,
       fréquence d'images réelle de la caméra. Toutes sont **systématiques** (elles ne diminuent pas en moyennant) ; seul le
       bruit de pointé est aléatoire, et c'est lui que décrit $u(T)$.
    9. **Mesure de g.** $u(g)/g = \sqrt{(u_L/L)^2 + (2u_T/T)^2}$, avec $u_L/L$ = 1/400 = 0,25 % et $2u_T/T$ ≈ 0,04 % :
       la **longueur** domine largement. On trouve $g \approx 9{,}82 \pm 0{,}02$ m/s² ; l'écart à 9,81 m/s² est le biais
       d'amortissement de la question 8 (×2 sur $g$).
    """), kind="success")
    return


# <<< SOLUTION

if __name__ == "__main__":
    app.run()
