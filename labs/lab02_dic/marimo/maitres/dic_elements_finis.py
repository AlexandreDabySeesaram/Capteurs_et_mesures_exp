# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "matplotlib",
#     "numpy",
#     "scipy",
#     "sympy",
# ]
# ///
# FICHIER MAÎTRE : contient à la fois la solution et la version étudiant.
# Les blocs "# >>> SOLUTION ... # <<< SOLUTION" sont retirés de la version étudiant,
# les blocs "# >>> ETUDIANT ... # <<< ETUDIANT" (commentés) y sont décommentés.
# Ne pas distribuer ce fichier : lancer `python tools/build_marimo.py` (depuis la racine du dépôt).

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import io
    import time
    import numpy as np
    import sympy as sp
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from scipy import ndimage, sparse
    from scipy.sparse.linalg import spsolve

    return PolyCollection, io, mo, ndimage, np, plt, sp, sparse, spsolve, time


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Module d'Young par corrélation d'images éléments finis

    Lors d'un essai de traction, on enregistre l'effort appliqué par la machine et on photographie la surface mouchetée
    de l'éprouvette. L'objectif de ce notebook est de **mesurer le module d'Young $E$ et le coefficient de Poisson $\nu$**
    du matériau à partir de ces deux informations, et d'**estimer l'incertitude** sur le résultat.

    La chaîne de mesure comporte trois étapes :

    1. **Corrélation d'images** (DIC, *Digital Image Correlation*) : on mesure le champ de déplacement $\boldsymbol{u}$
       entre l'image de référence et chaque image déformée. On utilise une DIC **globale par éléments finis**, qui ne linéarise
       pas l'image (elle reste valable pour de **grands déplacements**) : le déplacement minimise une énergie qui mesure l'écart entre les images,
       à laquelle on ajoute une énergie de régularisation mécanique.
    2. **Post-traitement** : on déduit de $\boldsymbol{u}$ les déformations moyennes $\varepsilon_{xx}$ et $\varepsilon_{yy}$ de la zone observée.
    3. **Identification** : on cherche $(E, \nu)$ qui expliquent au mieux les contraintes (effort / section) et les déformations mesurées,
       puis on calcule la **sensibilité** de $E$ à chaque grandeur d'entrée pour construire un budget d'incertitude.

    /// admonition | Comment travailler dans ce notebook
    * Ce notebook tourne **entièrement dans votre navigateur** : rien à installer.
    * Les cellules marquées **TODO** sont à compléter. Cliquez sur « ::fa6-solid:lightbulb:: Indice » pour obtenir de l'aide ;
      des vérifications automatiques valident vos résultats au fur et à mesure.
    * Le code fourni (assemblage, algorithme de Newton, figures) est **replié** pour alléger la lecture : survolez une cellule
      et cliquez sur l'icône ::fa6-solid:eye:: (ou ::fa6-solid:code::) pour l'afficher. Les cellules **Vos réponses** sont repliées
      de la même façon : ouvrez-les ainsi pour y écrire.
    * Le notebook est *réactif* : quand vous modifiez une cellule et l'exécutez (`Ctrl/Cmd + Entrée`),
      toutes les cellules qui en dépendent sont ré-exécutées automatiquement.
    * Votre code est conservé dans le navigateur, mais pensez à **télécharger votre notebook**
      (enregistrez avec `Ctrl/Cmd + S`, puis menu ::fa6-solid:bars:: en haut à droite → *Export…* → *Python* → *Export notebook source*) pour le rendre.
    ///

    ### Déroulé
    | Partie | Contenu | À faire |
    |---|---|---|
    | 1 | Données de l'essai (images synthétiques ou réelles) | |
    | 2 à 4 | Formulation de la DIC, gradient de l'image, éléments finis | lire |
    | 5 | Énergie image | **TODO 1** |
    | 6 | Énergie de régularisation | **TODO 2** |
    | 7 à 9 | Assemblage, Newton avec recherche linéaire, corrélation de la séquence | lancer |
    | 10 | Déformations moyennes | **TODO 3** |
    | 11 | Identification de $(E, \nu)$ par descente de gradient | **TODO 4 et 5** |
    | 12 | Sensibilités et budget d'incertitude | analyser |
    | 13 et 14 | Analyse ; exploitation du champ éléments finis (résidu, incertitude, équilibre) | analyser |
    | 15 et 16 | Une fissure ; bonus : plaque trouée | analyser |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 1. Données de l'essai

    Une éprouvette de largeur $w$ et d'épaisseur $e$ (section initiale $S_0 = w\,e$) est tirée par paliers d'effort $F_k$.
    À chaque palier (instant $t_k$), on dispose d'une image courante $I_t$ de la zone utile ; l'image de référence $I_0$
    est prise avant chargement.

    **Images de synthèse.** Pour mettre au point la méthode, on utilise un essai virtuel dont on connaît la réponse, photographié
    comme un vrai : les images ont été **rendues avec Blender** (logiciel de synthèse d'images 3D, moteur de lancer de rayons Cycles).
    Une éprouvette peinte d'un mouchetis est serrée dans les mors d'une platine de traction posée sur une paillasse ; la caméra,
    placée au-dessus, voit l'éprouvette, les mors, la platine et la paillasse (floue, hors de la profondeur de champ).
    Entre deux images, le maillage de l'éprouvette est déformé par le champ d'un essai de traction homogène sur un matériau
    élastique de module $E_{\text{vrai}}$ et de coefficient de Poisson $\nu_{\text{vrai}}$ (révélés à la fin),
    avec la loi $F/S_0 = E\,\varepsilon_{xx}$, $\varepsilon_{yy} = -\nu\,\varepsilon_{xx}$ (déformations nominales) ;
    le mouchetis, peint sur la configuration de référence, suit la matière. Le rendu apporte ce qu'une image fabriquée
    « à la main » n'a pas : flou optique, éclairage non uniforme, intégration de la lumière sur chaque pixel et bruit du rendu.
    L'éprouvette est en **acier** et l'essai reste dans le domaine élastique : les déformations ne dépassent pas 0,2 %,
    on est en **petites perturbations** (HPP), le seul cadre où un module d'Young unique a un sens
    (avec 8 kN sur 20 mm², la contrainte atteint 400 MPa : il faut un acier à haute limite d'élasticité).
    Les déplacements dus à la déformation sont alors **inférieurs au pixel** : c'est tout l'enjeu de la mesure. Les **déplacements**, eux,
    peuvent être grands devant le pixel (glissement dans les mors) : c'est pourquoi la corrélation ne linéarise jamais l'image.
    Les forces sont en kN et les longueurs en mm, donc les contraintes et $E$ sont en GPa.
    On ajoute un petit mouvement de corps rigide (glissement dans les mors) et, si on le souhaite, un bruit d'acquisition
    supplémentaire. L'essai comporte 6 paliers d'effort, jusqu'à 8 kN.

    **Images réelles.** Le jour du TP, vous chargerez un fichier `.npz` contenant :
    `images` (tableau `(n+1, hauteur, largeur)`, la première image est la référence), `forces` (les $n$ efforts en N, convertis en kN),
    `largeur_mm` et `epaisseur_mm`, et optionnellement `roi` = `(x0, y0, x1, y1)` (zone d'intérêt en pixels).
    Les images sont automatiquement réduites à 400 pixels au plus pour que le calcul reste rapide dans le navigateur
    (les déformations, sans dimension, n'en dépendent pas).
    """)
    return


@app.cell(hide_code=True)
async def _(io, mo, np):
    async def lire_octets(chemin):
        """Lit un fichier, localement ou par le réseau (navigateur)."""
        try:
            from pyodide.http import pyfetch  # disponible uniquement dans le navigateur
        except ImportError:
            with open(chemin, "rb") as _f:
                return _f.read()
        _reponse = await pyfetch(str(chemin))
        return await _reponse.bytes()

    async def lire_npz(nom):
        with np.load(io.BytesIO(await lire_octets(mo.notebook_location() / "public" / nom))) as _d:
            return {_k: _d[_k] for _k in _d.files}

    # images rendues avec Blender (Resources/blender/generer_images.py)
    RENDU_TRACTION = await lire_npz("essai_traction.npz")
    RENDU_TROU = await lire_npz("plaque_trouee.npz")
    return RENDU_TRACTION, RENDU_TROU


@app.cell(hide_code=True)
def _(mo):
    source = mo.ui.dropdown(
        options=["Essai synthétique", "Fichier .npz (images réelles)"], value="Essai synthétique", label="Source des données"
    )
    fichier_npz = mo.ui.file(filetypes=[".npz"], label="Charger le fichier .npz")
    bruit = mo.ui.slider(0.0, 0.05, value=0.005, step=0.005, label="Bruit d'acquisition (écart-type)", show_value=True)
    mo.vstack([source, fichier_npz])
    return bruit, fichier_npz, source


@app.cell(hide_code=True)
def _(RENDU_TRACTION, ndimage, np):
    def generer_speckle(n, taille=3.0, graine=0):
        """Mouchetis n x n à valeurs dans [0, 1] : bruit blanc lissé puis contrasté."""
        _rng = np.random.default_rng(graine)
        _b = ndimage.gaussian_filter(_rng.standard_normal((n, n)), taille)
        _b = (_b - _b.mean()) / _b.std()
        return 0.5 + 0.5 * np.tanh(_b)

    def transporter(f, deplacement, bruit=0.0, graine=1):
        """Image I_t telle que I_t(phi(X)) = I_0(X), phi(X) = X + u(X) : pour chaque pixel x, on cherche X = x - u(X) par point fixe."""
        _ny, _nx = f.shape
        x, y = np.meshgrid(np.arange(_nx, dtype=float), np.arange(_ny, dtype=float))
        X, Y = x.copy(), y.copy()
        for _ in range(100):
            ux, uy = deplacement(X, Y)
            X, Y = x - ux, y - uy
        g = ndimage.map_coordinates(f, [Y, X], order=3, mode="mirror")
        return g + bruit * np.random.default_rng(graine).standard_normal(g.shape)

    def essai_synthetique(bruit):
        """Essai de traction rendu avec Blender : dictionnaire des données de l'essai (et de la vérité, pour vérifier)."""
        _d = RENDU_TRACTION
        _ims = _d["images"].astype(float) / 65535.0
        _rng = np.random.default_rng(1)
        images = [_ims[0]] + [_im + bruit * _rng.standard_normal(_im.shape) for _im in _ims[1:]]
        return {
            "images": images, "forces": _d["forces"] / 1000.0,  # N -> kN
            "largeur_mm": float(_d["largeur_mm"]),
            "epaisseur_mm": float(_d["epaisseur_mm"]), "roi": tuple(int(_v) for _v in _d["roi"]),
            "synthetique": True, "E_vrai": float(_d["E_vrai"]), "nu_vrai": float(_d["nu_vrai"]),
            "deformation_vraie": _d["deformation_vraie"],
            # bruit d'une image : celui du rendu, plus le bruit ajouté aux images déformées
            "bruit_rendu": float(_d["bruit_rendu"]),
        }

    def essai_npz(contenu, io_module, taille_max=400):
        """Essai réel lu dans un fichier .npz (voir le format ci-dessus)."""
        with np.load(io_module.BytesIO(contenu)) as _d:
            _ims = np.asarray(_d["images"], dtype=float)
            if _ims.ndim == 4:  # images en couleur : on passe en niveaux de gris
                _ims = _ims.mean(axis=-1)
            _q = int(np.ceil(max(_ims.shape[1:]) / taille_max))
            _ny, _nx = _ims.shape[1] // _q, _ims.shape[2] // _q
            _ims = _ims[:, : _ny * _q, : _nx * _q].reshape(len(_ims), _ny, _q, _nx, _q).mean(axis=(2, 4))
            _ims = (_ims - _ims.min()) / (_ims.max() - _ims.min())
            if "roi" in _d.files:
                _roi = tuple(int(_v) // _q for _v in _d["roi"])
            else:
                _roi = (int(0.2 * _nx), int(0.2 * _ny), int(0.8 * _nx), int(0.8 * _ny))
            return {
                "images": list(_ims), "forces": np.asarray(_d["forces"], dtype=float) / 1000.0,  # N -> kN
                "largeur_mm": float(_d["largeur_mm"]), "epaisseur_mm": float(_d["epaisseur_mm"]),
                "roi": _roi, "synthetique": False, "reduction": _q,
            }

    return essai_npz, essai_synthetique, generer_speckle, transporter


@app.cell(hide_code=True)
def _(
    bruit,
    essai_npz,
    essai_synthetique,
    fichier_npz,
    io,
    mo,
    plt,
    source,
):
    if source.value == "Essai synthétique":
        essai = essai_synthetique(bruit.value)
    else:
        mo.stop(not fichier_npz.value, mo.callout(mo.md("Chargez un fichier `.npz` ci-dessus."), kind="info"))
        essai = essai_npz(fichier_npz.contents(), io)
    I0_ref, It_seq, forces = essai["images"][0], essai["images"][1:], essai["forces"]
    S0 = essai["largeur_mm"] * essai["epaisseur_mm"]  # section initiale (mm²)

    _fig, _axes = plt.subplots(1, 3, figsize=(13, 4.4))
    for _ax, _im, _titre in zip(
        _axes,
        (I0_ref, It_seq[len(It_seq) // 2], It_seq[-1]),
        ("Référence $I_0$ (F = 0)", f"Image $I_t$, $t_{{{len(It_seq) // 2 + 1}}}$ (F = {forces[len(It_seq) // 2]:.1f} kN)",
         f"Image $I_t$, $t_{{{len(It_seq)}}}$ (F = {forces[-1]:.1f} kN)"),
    ):
        _ax.imshow(_im, cmap="gray", vmin=0, vmax=1)
        _ax.set_title(_titre)
        _ax.set_axis_off()
    _fig.tight_layout()
    mo.vstack(
        [
            bruit if source.value == "Essai synthétique" else mo.md(""),
            mo.md(f"{len(It_seq)} images déformées, efforts de {forces[0]:.2f} à {forces[-1]:.2f} kN, "
                  f"section $S_0 = {essai['largeur_mm']:g} \\times {essai['epaisseur_mm']:g} = {S0:g}$ mm²."),
            _fig,
        ]
    )
    return I0_ref, It_seq, S0, essai, forces


@app.cell(hide_code=True)
def _(essai, mo):
    _ny, _nx = essai["images"][0].shape
    _x0, _y0, _x1, _y1 = essai["roi"]
    roi_x = mo.ui.range_slider(0, _nx, value=[_x0, _x1], step=1, label="x (px)", show_value=True, full_width=True)
    roi_y = mo.ui.range_slider(0, _ny, value=[_y0, _y1], step=1, label="y (px)", show_value=True, full_width=True)
    mo.vstack(
        [
            mo.md(
                "**Zone d'intérêt.** Sur des images réelles, on voit tout l'essai (mors, bords de l'éprouvette, fond) : "
                "choisissez une zone rectangulaire **à l'intérieur de l'éprouvette**, loin des mors et des bords, "
                "et qui reste dans le champ de la caméra sur toutes les images (vérifiez sur la dernière image)."
            ),
        ]
    )
    return roi_x, roi_y


@app.cell(hide_code=True)
def _(I0_ref, It_seq, mo, plt, roi_x, roi_y):
    ROI = (int(roi_x.value[0]), int(roi_y.value[0]), int(roi_x.value[1]), int(roi_y.value[1]))
    mo.stop(
        ROI[2] - ROI[0] < 40 or ROI[3] - ROI[1] < 40,
        mo.vstack([roi_x, roi_y, mo.callout(mo.md("La zone d'intérêt doit mesurer au moins 40 pixels dans chaque direction."), kind="warn")]),
    )
    _fig, _axes = plt.subplots(1, 2, figsize=(10, 4.6))
    for _ax, _im, _titre in zip(_axes, (I0_ref, It_seq[-1]), ("Référence $I_0$", "Dernière image $I_t$")):
        _ax.imshow(_im, cmap="gray", vmin=0, vmax=1)
        _ax.add_patch(plt.Rectangle((ROI[0] - 0.5, ROI[1] - 0.5), ROI[2] - ROI[0], ROI[3] - ROI[1], fill=False, color="#e6007e", lw=2))
        _ax.set_title(_titre)
        _ax.set_axis_off()
    _axes[0].text(ROI[0], ROI[1] - 4, "zone d'intérêt", color="#e6007e")
    _fig.tight_layout()
    mo.vstack([roi_x, roi_y, _fig])
    return (ROI,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 2. Formulation : une énergie à minimiser

    On note $I_0$ l'image de référence et $I_t$ l'image courante. Comme en mécanique des milieux continus, on décrit le mouvement
    par la **transformation** $\boldsymbol{\varphi}$, qui envoie le point $\boldsymbol{X}$ de la configuration de référence en

    $$\boldsymbol{x} = \boldsymbol{\varphi}(\boldsymbol{X}) = \boldsymbol{X} + \boldsymbol{u}(\boldsymbol{X}),
    \qquad \boldsymbol{F} = \nabla\boldsymbol{\varphi} = \boldsymbol{1} + \nabla\boldsymbol{u}.$$

    On cherche le déplacement $\boldsymbol{u}$, défini sur la zone d'intérêt $\Omega$ de la **configuration de référence**
    (description lagrangienne), qui minimise

    $$\Pi[\boldsymbol{u}] \;=\; \underbrace{\frac{1}{\langle \|\nabla I_0\|^2 \rangle}\int_\Omega \frac{1}{2}\Big(I_0(\boldsymbol{X}) - I_t\big(\boldsymbol{\varphi}(\boldsymbol{X})\big)\Big)^2 \,\mathrm{d}\boldsymbol{X}}_{\Pi_{\text{img}} : \text{ énergie image}}
    \;+\; \alpha \underbrace{\int_\Omega \psi_{\text{reg}}(\nabla \boldsymbol{u}) \,\mathrm{d}\boldsymbol{X}}_{\Pi_{\text{reg}} : \text{ régularisation}}.$$

    * **Énergie image.** Le niveau de gris est transporté par la matière : le point matériel $\boldsymbol{X}$,
      d'intensité $I_0(\boldsymbol{X})$ dans l'image de référence, se retrouve en $\boldsymbol{\varphi}(\boldsymbol{X})$
      avec la même intensité dans l'image courante : $I_t(\boldsymbol{\varphi}(\boldsymbol{X})) = I_0(\boldsymbol{X})$.
      La normalisation par $\langle\|\nabla I_0\|^2\rangle$ (moyenne sur $\Omega$)
      donne à $\Pi_{\text{img}}$ la dimension d'un déplacement au carré (pixels²).
    * **Grands déplacements.** On ne linéarise **pas** l'image : $I_t$ est toujours évaluée à la position actuelle
      $\boldsymbol{\varphi}(\boldsymbol{X})$, si grand que soit $\boldsymbol{u}$.
    * **Régularisation.** Le problème image seul est mal posé (dans une zone uniforme, n'importe quel déplacement convient)
      et sensible au bruit. On lui ajoute un **a priori mécanique** (*prior* en anglais), de densité $\psi_{\text{reg}}$, pondéré par $\alpha$
      (en pixels², avec un module d'Young pris égal à 1).
    * **Discrétisation.** $\boldsymbol{u}$ est cherché dans un espace d'éléments finis Q4 sur un maillage régulier de $\Omega$,
      et les intégrales sont calculées en prenant **chaque pixel comme point d'intégration** (de poids 1 pixel²) :
      $$\Pi(\boldsymbol{U}) = \sum_{\text{éléments } e}\ \sum_{\text{pixels } p \in e} \Big[\psi_{\text{img}}(\boldsymbol{U}_e, p) + \alpha\, \psi_{\text{reg}}(\boldsymbol{U}_e, p)\Big],$$
      où $\boldsymbol{U}$ rassemble les déplacements de tous les nœuds et $\boldsymbol{U}_e$ ceux des 4 nœuds de l'élément $e$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:book:: Rappel : de l'énergie au résidu R et à la tangente K (Newton-Raphson), et pourquoi il faut le gradient de l'image": mo.md(
                r"""
                **Condition de minimum.** Après discrétisation, $\Pi$ est une fonction des $n$ inconnues nodales
                $\boldsymbol{U} = (U_1, \dots, U_n)$. En un minimum, toutes les dérivées partielles s'annulent : on définit le **résidu**
                $$\boldsymbol{R}(\boldsymbol{U}) = \frac{\partial \Pi}{\partial \boldsymbol{U}}, \qquad R_i = \frac{\partial \Pi}{\partial U_i},$$
                et on cherche $\boldsymbol{U}$ tel que $\boldsymbol{R}(\boldsymbol{U}) = \boldsymbol{0}$ : $n$ équations non linéaires à $n$ inconnues.

                **Linéarisation.** Autour d'un itéré $\boldsymbol{U}$, un développement de Taylor à l'ordre 1 du résidu donne
                $$\boldsymbol{R}(\boldsymbol{U} + \delta\boldsymbol{U}) \approx \boldsymbol{R}(\boldsymbol{U}) + \boldsymbol{K}(\boldsymbol{U})\,\delta\boldsymbol{U}, \qquad K_{ij} = \frac{\partial R_i}{\partial U_j} = \frac{\partial^2 \Pi}{\partial U_i\,\partial U_j}.$$
                La **matrice tangente** $\boldsymbol{K}$ est la hessienne de l'énergie : elle est donc symétrique.
                Annuler ce résidu approché donne l'incrément de Newton-Raphson
                $$\boldsymbol{K}(\boldsymbol{U})\,\delta\boldsymbol{U} = -\boldsymbol{R}(\boldsymbol{U}), \qquad \boldsymbol{U} \leftarrow \boldsymbol{U} + \delta\boldsymbol{U}.$$
                Près de la solution, la convergence est quadratique : le nombre de chiffres exacts double à chaque itération.

                **Interprétation énergétique.** C'est aussi minimiser le modèle quadratique
                $\Pi(\boldsymbol{U} + \delta\boldsymbol{U}) \approx \Pi + \boldsymbol{R}\cdot\delta\boldsymbol{U} + \frac12\,\delta\boldsymbol{U}\cdot\boldsymbol{K}\,\delta\boldsymbol{U}$.
                Si $\boldsymbol{K}$ est définie positive, $\boldsymbol{R}\cdot\delta\boldsymbol{U} = -\delta\boldsymbol{U}\cdot\boldsymbol{K}\,\delta\boldsymbol{U} < 0$ :
                $\delta\boldsymbol{U}$ est une direction de descente, et une recherche linéaire (partie 8) garantit que l'énergie baisse.

                **Assemblage.** L'énergie est une somme sur les éléments, et chaque terme ne dépend que des 8 inconnues $\boldsymbol{U}_e$
                de l'élément. On dérive donc **en un pixel** (c'est le rôle de SymPy dans les parties 5 et 6),
                $$R^e_i = \sum_{p \in e} \frac{\partial \psi}{\partial U^e_i}, \qquad K^e_{ij} = \sum_{p \in e} \frac{\partial^2 \psi}{\partial U^e_i\,\partial U^e_j},$$
                puis on range ces contributions aux lignes et colonnes des degrés de liberté globaux de l'élément (partie 7) :
                c'est exactement l'assemblage de la méthode des éléments finis en mécanique.

                **Application à l'énergie image : pourquoi il faut le gradient de l'image.**
                En un pixel, $\psi_{\text{img}} = \frac12 r^2$ avec le résidu image
                $$r(\boldsymbol{U}) = I_0(\boldsymbol{X}) - I_t\big(\boldsymbol{\varphi}(\boldsymbol{X})\big), \qquad \boldsymbol{\varphi}(\boldsymbol{X}) = \boldsymbol{X} + \sum_{a=1}^{4} N_a(\boldsymbol{X})\,\boldsymbol{U}_a .$$
                $I_0(\boldsymbol{X})$ ne dépend pas des inconnues : elles n'apparaissent qu'**à l'intérieur de l'argument** de $I_t$.

                On repère chaque inconnue par son nœud $a$ et sa direction $k \in \{x, y\}$ : $U_{ak}$
                (dans le vecteur global, $U_{2a-2}$ pour $k = x$ et $U_{2a-1}$ pour $k = y$). On utilise la convention de sommation
                d'Einstein sur les indices répétés, et $\delta_{ik}$ est le symbole de Kronecker.

                *Étape 1 : dérivée de la transformation.* Comme $\varphi_i = X_i + N_a\,U_{ai}$,
                $$\frac{\partial \varphi_i}{\partial U_{bk}} = N_b\,\delta_{ik} :$$
                bouger le nœud $b$ dans la direction $k$ déplace le point $\boldsymbol{\varphi}(\boldsymbol{X})$ dans cette même direction, avec le poids $N_b$.

                *Étape 2 : dérivée d'une fonction composée.* $I_t$ est une fonction de la position, évaluée en $\boldsymbol{\varphi}$ :
                $$\frac{\partial r}{\partial U_{bk}} = -\,I_{t,i}(\boldsymbol{\varphi})\,\frac{\partial \varphi_i}{\partial U_{bk}} = -\,I_{t,i}\,N_b\,\delta_{ik} = -\,I_{t,k}(\boldsymbol{\varphi})\,N_b, \qquad\text{soit}\qquad \frac{\partial r}{\partial \boldsymbol{U}_b} = -\,N_b\,\nabla I_t(\boldsymbol{\varphi}).$$
                C'est ici qu'apparaît le **gradient de l'image** $\nabla I_t$, évalué à la position actuelle $\boldsymbol{\varphi}(\boldsymbol{X})$.

                *Étape 3 : résidu.*
                $$R_{bk} = \frac{\partial \psi_{\text{img}}}{\partial U_{bk}} = r\,\frac{\partial r}{\partial U_{bk}} = -\big(I_0 - I_t(\boldsymbol{\varphi})\big)\, I_{t,k}(\boldsymbol{\varphi})\, N_b, \qquad \boldsymbol{R}_b = -\big(I_0 - I_t\big)\,N_b\,\nabla I_t .$$

                *Étape 4 : tangente.* En dérivant encore une fois par rapport à $U_{cl}$ :
                $$K_{bk,cl} = \frac{\partial r}{\partial U_{bk}}\,\frac{\partial r}{\partial U_{cl}} + r\,\frac{\partial^2 r}{\partial U_{bk}\,\partial U_{cl}} \approx N_b\,N_c\; I_{t,k}\, I_{t,l}, \qquad \boldsymbol{K}_{bc} \approx N_b\,N_c\;\nabla I_t \otimes \nabla I_t .$$
                Chaque bloc $2\times2$ (nœuds $b$, $c$) est la matrice $\nabla I_t \otimes \nabla I_t$ pondérée par $N_b N_c$.
                Le second terme contient les **dérivées secondes** de l'image, très sensibles au bruit, et il est petit près de la solution
                ($r \approx 0$) : on le néglige (méthode de **Gauss-Newton**). La tangente reste symétrique et positive.

                **Conclusion.** Sans $\nabla I_t$, ni $\boldsymbol{R}$ ni $\boldsymbol{K}$ ne peuvent être calculés. Intuitivement, l'écart
                $I_0 - I_t$ dit seulement *qu'un* pixel est mal placé ; le gradient dit *dans quelle direction* le déplacer
                (si l'image s'éclaircit vers la droite et que le pixel est trop sombre, il faut aller vers la droite), et de combien :
                là où l'image est uniforme ($\nabla I_t = \boldsymbol{0}$), le pixel n'apporte aucune information.
                Le gradient est calculé une fois pour toutes par FFT (partie 3), et SymPy refait exactement ce calcul à partir de votre
                énergie (partie 5).
                """
            ),
        }
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 3. Gradient de l'image dans l'espace de Fourier (fourni)

    Le résidu et la tangente de l'énergie image font intervenir le **gradient de l'image courante** (voir le calcul détaillé dans
    l'encadré « de l'énergie au résidu R et à la tangente K », en fin de partie 2). La minimisation a donc besoin de $I_t$ **et de son gradient** $\nabla I_t = (I_{t,x}, I_{t,y})$ (notation à virgule :
    $I_{t,x} = \partial I_t/\partial x$) en des points quelconques (non entiers)
    $\boldsymbol{\varphi}(\boldsymbol{X})$. On calcule $I_{t,x}$ et $I_{t,y}$ sur la grille des pixels dans l'espace de Fourier,
    $\widehat{I_{t,x}}(\boldsymbol{\xi}) = 2 i \pi \xi_x \, \widehat{I_t}(\boldsymbol{\xi})$, puis on interpole les trois images
    par splines cubiques (`ndimage.map_coordinates`).

    **Phénomène de Gibbs.** La FFT suppose l'image périodique : le saut entre bords opposés créerait des oscillations parasites.
    On **prolonge l'image par symétrie** (miroir) avant la FFT, ce qui rend le signal continu (illustration repliée ci-dessous).

    *Remarque.* On peut aussi lisser l'image par un filtre gaussien passe-bas (argument `sigma` de `gradient_fourier`) : cela atténue
    le bruit et élargit le bassin de convergence de Newton, utile sur des images bruitées ou de grands déplacements. Les images de ce
    notebook passent sans, on ne l'utilise donc pas (`SIGMA_FILTRE = 0`) pour garder le moins de notions possible.
    """)
    return


@app.cell(hide_code=True)
def _(np):
    def gradient_fourier(img, sigma=0.0):
        """Image filtrée et ses dérivées (img_x, img_y), calculées dans l'espace de Fourier."""
        ny, nx = img.shape
        img_p = np.pad(img, ((0, ny), (0, nx)), mode="symmetric")  # prolongement miroir (2ny, 2nx)
        F = np.fft.fft2(img_p)
        xi_x = np.fft.fftfreq(2 * nx)[None, :]
        xi_y = np.fft.fftfreq(2 * ny)[:, None]
        filtre = np.exp(-2.0 * np.pi**2 * sigma**2 * (xi_x**2 + xi_y**2))
        img_f = np.real(np.fft.ifft2(filtre * F))[:ny, :nx]
        img_x = np.real(np.fft.ifft2(2j * np.pi * xi_x * filtre * F))[:ny, :nx]
        img_y = np.real(np.fft.ifft2(2j * np.pi * xi_y * filtre * F))[:ny, :nx]
        return img_f, img_x, img_y

    return (gradient_fourier,)


@app.cell(hide_code=True)
def _(gradient_fourier, mo, np, plt):
    # illustration : dérivée d'un signal non périodique, avec et sans prolongement miroir
    _ramp = np.tile(np.sin(np.linspace(0, 3, 80)), (8, 1))
    _, _rx_sym, _ = gradient_fourier(_ramp, 0.0)
    _rx_per = np.real(np.fft.ifft2(2j * np.pi * np.fft.fftfreq(80)[None, :] * np.fft.fft2(_ramp)))
    _fig, _ax = plt.subplots(figsize=(9, 3))
    _ax.plot(_rx_per[4], label="FFT sans prolongement (Gibbs)", color="#999999")
    _ax.plot(_rx_sym[4], label="FFT avec prolongement miroir", lw=2)
    _ax.plot(np.gradient(_ramp[4], 1.0), "--", label="différences finies centrées")
    _ax.set_title("Dérivée de $\\sin(3x/79)$ sur une ligne de 80 pixels")
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3)
    _fig.tight_layout()
    mo.accordion({"Illustration : dérivée par FFT avec et sans prolongement miroir": _fig})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 4. Éléments finis : maillage Q4 et pixels comme points d'intégration (fourni)

    La zone d'intérêt est découpée en carrés de $h \times h$ pixels (éléments **Q4** bilinéaires).
    Dans chaque élément, le déplacement au pixel $p$ s'écrit à partir des déplacements des 4 nœuds :

    $$u_x(p) = \sum_{a=1}^{4} N_a(p)\,U_{2a-2}, \qquad u_y(p) = \sum_{a=1}^{4} N_a(p)\,U_{2a-1}, \qquad
    N_a(\xi, \eta) = \tfrac14 (1 + \xi\,\xi_a)(1 + \eta\,\eta_a),$$

    avec $\boldsymbol{U}_e = (U_0, \dots, U_7) = (u_{x,1}, u_{y,1}, \dots, u_{x,4}, u_{y,4})$. Le gradient du déplacement est

    $$H_{ij} = u_{i,j} = \frac{\partial u_i}{\partial X_j} = \sum_a U_{a,i}\, N_{a,j},$$

    où l'on note, comme en mécanique des milieux continus, la dérivation par une virgule : $f_{,j} = \partial f / \partial X_j$.

    Comme le maillage est régulier, les valeurs de $N_a$ et de $\nabla N_a$ aux pixels sont **les mêmes pour tous les éléments** :
    tous les calculs se font sur des tableaux de forme `(nombre d'éléments, h²)`, sans boucle Python.
    """)
    return


@app.cell(hide_code=True)
def _(np):
    def maillage(x0, y0, nex, ney, h):
        """Grille de (nex+1) x (ney+1) nœuds d'origine (x0, y0) et de pas h ; éléments Q4 (sens trigonométrique)."""
        _xs, _ys = x0 + h * np.arange(nex + 1), y0 + h * np.arange(ney + 1)
        _NX, _NY = np.meshgrid(_xs, _ys)
        noeuds = np.column_stack([_NX.ravel(), _NY.ravel()])
        _i, _j = np.meshgrid(np.arange(nex), np.arange(ney))
        _n0 = (_j * (nex + 1) + _i).ravel()
        elems = np.column_stack([_n0, _n0 + 1, _n0 + nex + 2, _n0 + nex + 1])
        return noeuds, elems

    def fonctions_forme(h):
        """N (h², 4), dN/dX (h², 4) et dN/dY (h², 4) aux centres des h x h pixels d'un élément de côté h."""
        _s = (np.arange(h) + 0.5) / h * 2 - 1  # coordonnée locale des centres de pixels
        _XI, _ETA = np.meshgrid(_s, _s)
        xi, eta = _XI.ravel()[:, None], _ETA.ravel()[:, None]
        xa, ea = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1])
        N = 0.25 * (1 + xi * xa) * (1 + eta * ea)
        dNx = 0.25 * xa * (1 + eta * ea) * (2 / h)  # dξ/dX = 2/h
        dNy = 0.25 * ea * (1 + xi * xa) * (2 / h)
        return N, dNx, dNy

    return fonctions_forme, maillage


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Les éléments finis en images

    **Pourquoi ?** Chercher un déplacement indépendant pour chaque pixel donnerait $2 \times 120 \times 120 = 28\,800$ inconnues,
    mal déterminées (un pixel seul ne « voit » pas où il va). On choisit plutôt quelques points, les **nœuds**, et on ne cherche
    que leurs déplacements ; entre les nœuds, le déplacement est **interpolé** par les fonctions de forme $N_a$.

    **Propriétés des fonctions de forme** (figure ci-dessous, première ligne) : en coordonnées réduites $(s, t) \in [0, 1]^2$,
    $N_1 = (1-s)(1-t)$, $N_2 = s\,(1-t)$, $N_3 = s\,t$, $N_4 = (1-s)\,t$. Elles sont **bilinéaires** : $N_a$ vaut 1 au nœud $a$
    et 0 aux trois autres, varie linéairement le long des bords (et de toute droite parallèle à un bord), et $\sum_a N_a = 1$ partout
    (une translation des 4 nœuds déplace tout l'élément en bloc). Les isolignes sont des hyperboles, pas des droites.

    **Aux pixels** (deuxième ligne) : la corrélation n'utilise $N_a$ qu'au centre de chaque pixel, qui est un point d'intégration.
    Les centres des pixels sont à un demi-pixel des nœuds, donc le maximum vaut un peu moins de 1.

    **Interpolation** (troisième ligne) : déplacez le nœud 3 avec les curseurs. Chaque pixel se déplace de
    $\boldsymbol{u}(p) = N_3(p)\,\boldsymbol{U}_3$ : beaucoup près du nœud 3, pas du tout sur les bords opposés.
    Deux éléments voisins partagent leurs nœuds communs, donc le déplacement est **continu** d'un élément à l'autre.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    demo_ux = mo.ui.slider(-5.0, 5.0, value=3.0, step=0.5, label="Déplacement du nœud 3 selon x (px)", show_value=True)
    demo_uy = mo.ui.slider(-5.0, 5.0, value=2.0, step=0.5, label="selon y (px)", show_value=True)
    return demo_ux, demo_uy


@app.cell(hide_code=True)
def _(demo_ux, demo_uy, fonctions_forme, mo, np, plt):
    _h = 10
    _N, _, _ = fonctions_forme(_h)
    _xn, _yn = np.array([0, 1, 1, 0]) * _h - 0.5, np.array([0, 0, 1, 1]) * _h - 0.5  # nœuds sur les bords des pixels
    _px, _py = np.meshgrid(np.arange(_h), np.arange(_h))
    _px, _py = _px.ravel(), _py.ravel()
    _fig = plt.figure(figsize=(13, 9.6), layout="constrained")
    _gs = _fig.add_gridspec(3, 4)
    # fonctions de forme continues (bilinéaires) sur l'élément, coordonnées réduites s, t dans [0, 1]
    _xf = np.linspace(-0.5, _h - 0.5, 201)
    _sf, _tf = np.meshgrid((_xf + 0.5) / _h, (_xf + 0.5) / _h)
    _Nc = [(1 - _sf) * (1 - _tf), _sf * (1 - _tf), _sf * _tf, (1 - _sf) * _tf]
    _ligne = []
    for _rang, _titre in ((0, "continue"), (1, "aux pixels")):
        for _a in range(4):
            _ax = _fig.add_subplot(_gs[_rang, _a])
            _valeurs = _Nc[_a] if _rang == 0 else _N[:, _a].reshape(_h, _h)
            _im = _ax.imshow(_valeurs, cmap="viridis", vmin=0, vmax=1, extent=[-0.5, _h - 0.5, _h - 0.5, -0.5])
            _ax.contour(_xf, _xf, _Nc[_a], levels=np.arange(0.1, 1.0, 0.1), colors="w", linewidths=0.5, alpha=0.6)
            _ax.plot(np.r_[_xn, _xn[0]], np.r_[_yn, _yn[0]], color="k", lw=1)
            _ax.plot(_xn[_a], _yn[_a], "o", color="#e6007e", ms=10, clip_on=False)
            for _b in range(4):
                _ax.annotate(str(_b + 1), (_xn[_b], _yn[_b]), xytext=(6 if _xn[_b] > 0 else -12, 6 if _yn[_b] > 0 else -12),
                             textcoords="offset points", fontsize=9, annotation_clip=False)
            _ax.set_title(f"$N_{_a + 1}$ {_titre}")
            _ax.set_axis_off()
            _ligne.append(_ax)
    _fig.colorbar(_im, ax=_ligne, fraction=0.02, shrink=0.8)
    # interpolation : seul le nœud 3 se déplace
    _U3 = np.array([demo_ux.value, demo_uy.value])
    _ux, _uy = _N[:, 2] * _U3[0], _N[:, 2] * _U3[1]
    _ax = _fig.add_subplot(_gs[2, :2])
    _ax.plot(np.r_[_xn, _xn[0]], np.r_[_yn, _yn[0]], "--", color="#999999", lw=1, label="élément de référence")
    _xd, _yd = _xn.copy(), _yn.copy()
    _xd[2] += _U3[0]
    _yd[2] += _U3[1]
    _ax.plot(np.r_[_xd, _xd[0]], np.r_[_yd, _yd[0]], color="#e6007e", lw=2, label="élément déformé")
    _ax.plot(_px, _py, "+", color="#999999", ms=4)
    _ax.plot(_px + _ux, _py + _uy, ".", color="#00a3e0", ms=5, label="pixels déplacés $X + u(X)$")
    _ax.quiver(_xn[2], _yn[2], _U3[0], _U3[1], angles="xy", scale_units="xy", scale=1, color="#e6007e", width=0.006)
    _ax.set_aspect("equal")
    _ax.invert_yaxis()
    _ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.02, 1))
    _ax.set_title("Interpolation : $u(p) = \\sum_a N_a(p)\\,U_a$ (ici seul $U_3 \\neq 0$)")
    _ax.set_axis_off()
    # profil le long de la diagonale
    _ax = _fig.add_subplot(_gs[2, 3])
    _diag = np.arange(_h) * (_h + 1)
    for _a in range(4):
        _ax.plot(np.arange(_h), _N[_diag, _a], "o-" if _a != 3 else "x--", ms=4,
                 label=f"$N_{_a + 1}$" + (" (= $N_4$ sur la diagonale)" if _a == 1 else ""))
    _ax.plot(np.arange(_h), _N[_diag].sum(1), "k--", label="$\\sum_a N_a$")
    _ax.set_xlabel("pixel le long de la diagonale 1 → 3")
    _ax.set_title("Profils des $N_a$")
    _ax.legend(fontsize=7)
    _ax.grid(alpha=0.3)
    mo.vstack([mo.hstack([demo_ux, demo_uy], justify="start", gap=2), _fig])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 5. Énergie image

    On écrit la densité d'énergie **en un pixel** avec SymPy ; le code la dérive ensuite automatiquement par rapport aux
    8 inconnues de l'élément et la transforme en fonctions NumPy (`sp.lambdify`) évaluées d'un coup sur tous les pixels.

    **L'image est une fonction abstraite.** On ne connaît $I_t$ que par ses valeurs numériques. Pour SymPy, `I_t` est une fonction
    inconnue de deux variables : c'est le code fourni qui lui indique que ses dérivées sont $I_{t,x}$ et $I_{t,y}$ (calculées
    par FFT, partie 3) et qui remplace ensuite $I_t(\dots)$, $I_{t,x}(\dots)$, $I_{t,y}(\dots)$ par leurs valeurs interpolées aux points
    $\boldsymbol{\varphi}(\boldsymbol{X}) = \boldsymbol{X} + \boldsymbol{u}(\boldsymbol{X})$.

    **Ce que calcule SymPy à partir de votre énergie.** On note $r = I_0(\boldsymbol{X}) - I_t(\boldsymbol{\varphi}(\boldsymbol{X}))$
    le résidu image au pixel, de sorte que $\psi_{\text{img}} = \frac12 r^2$. Seule l'image courante dépend des inconnues, à travers
    $\boldsymbol{\varphi}$, avec $\partial \varphi_i / \partial U_{bk} = N_b\,\delta_{ik}$ ($U_{bk}$ : déplacement du nœud $b$ dans la direction $k$).
    La dérivée de la fonction composée donne

    $$\frac{\partial r}{\partial U_{bk}} = -\,I_{t,i}\big(\boldsymbol{\varphi}\big)\,\frac{\partial \varphi_i}{\partial U_{bk}} = -\,I_{t,k}\, N_b .$$

    **Où intervient la dérivée de l'image.** Le gradient $\nabla I_t$, évalué en $\boldsymbol{\varphi}(\boldsymbol{X})$,
    apparaît dans le résidu **et** dans la tangente :

    $$R_{bk} = r\,\frac{\partial r}{\partial U_{bk}} = -\big(I_0 - I_t\big)\, I_{t,k}\, N_b,
    \qquad
    K_{bk,cl} = \frac{\partial r}{\partial U_{bk}}\frac{\partial r}{\partial U_{cl}} +
    \underbrace{r\,\frac{\partial^2 r}{\partial U_{bk} \partial U_{cl}}}_{\text{négligé}} \approx N_b\,N_c\, I_{t,k}\, I_{t,l}.$$

    Par exemple, pour le nœud 1 ($U_0 = U_{1x}$, $U_1 = U_{1y}$) : $K_{0,0} = N_1^2\, I_{t,x}^2$ et $K_{0,1} = N_1^2\, I_{t,x}\, I_{t,y}$.
    * Dans $\boldsymbol{R}$, le gradient « oriente » l'écart de niveaux de gris $I_0 - I_t$ : un pixel trop sombre ou trop clair
      pousse les nœuds voisins dans la direction de $\nabla I_t$, pondérée par $N_a$. Là où l'image est uniforme ($\nabla I_t = \boldsymbol{0}$),
      le pixel n'apporte aucune information : c'est le rôle de la régularisation de combler ce manque.
    * Dans $\boldsymbol{K}$, on obtient le produit $\nabla I_t \otimes \nabla I_t$ : la « raideur » apportée par l'image est forte
      dans la direction du gradient et nulle perpendiculairement : un motif rayé ne renseigne que sur le déplacement perpendiculaire à ses raies.
    * Le terme négligé fait intervenir les **dérivées secondes de l'image**, très sensibles au bruit, et il est petit près
      de la solution (où $r \approx 0$) : c'est la méthode de **Gauss-Newton**. La tangente reste positive et le résidu,
      donc la solution, reste **exact**. Dans le code fourni, cette hypothèse se traduit par des dérivées de $I_{t,x}$, $I_{t,y}$ déclarées nulles.
    * En pratique (partie 7), à chaque itération, `interpoler(U)` évalue $I_t$, $I_{t,x}$, $I_{t,y}$ en $\boldsymbol{\varphi}(\boldsymbol{X})$
      pour tous les pixels, et ces trois tableaux sont passés aux fonctions compilées `R_img` et `K_img` obtenues à partir de vos formules.

    ### TODO 1 : densité d'énergie image
    Avec les symboles fournis (`I0_s` pour $I_0(\boldsymbol{X})$, `phi_x`, `phi_y` pour les composantes de
    $\boldsymbol{\varphi}(\boldsymbol{X}) = \boldsymbol{X} + \boldsymbol{u}(\boldsymbol{X})$, et la fonction abstraite `I_t`), écrivez

    $$\psi_{\text{img}} = \frac12\Big(I_0(\boldsymbol{X}) - I_t\big(\varphi_x(\boldsymbol{X}),\; \varphi_y(\boldsymbol{X})\big)\Big)^2.$$
    """)
    return


@app.cell(hide_code=True)
def _(sp):
    # --- l'image courante I_t comme fonction abstraite (cellule fournie) ---
    def _derivee_nulle(self, argindex=1):
        return sp.S.Zero  # hypothèse de Gauss-Newton : dérivées secondes de l'image négligées

    Itx_img = type("I_t,x", (sp.Function,), {"fdiff": _derivee_nulle})
    Ity_img = type("I_t,y", (sp.Function,), {"fdiff": _derivee_nulle})
    I_t = type("I_t", (sp.Function,), {"fdiff": lambda self, argindex=1: (Itx_img, Ity_img)[argindex - 1](*self.args)})

    # symboles : valeurs aux pixels de I_0(X), et de I_t, I_t,x, I_t,y en phi(X) (remplies numériquement)
    I0_s, It_s, Itx_s, Ity_s = (sp.Symbol(_n) for _n in ("I_0", "I_t", "I_t,x", "I_t,y"))
    X_s, Y_s = sp.symbols("X Y")  # position du pixel
    U_e = sp.symbols("U0:8")  # inconnues de l'élément (ux1, uy1, ..., ux4, uy4)
    N_s = sp.symbols("N1:5")  # fonctions de forme au pixel
    dNx_s = [sp.Symbol(f"N_{{{_a},x}}") for _a in range(1, 5)]  # leurs dérivées N_{a,x}
    dNy_s = [sp.Symbol(f"N_{{{_a},y}}") for _a in range(1, 5)]  # et N_{a,y}

    u_x = sum(N_s[_a] * U_e[2 * _a] for _a in range(4))
    u_y = sum(N_s[_a] * U_e[2 * _a + 1] for _a in range(4))
    # transformation phi(X) = X + u(X)
    phi_x, phi_y = X_s + u_x, Y_s + u_y
    # gradient du déplacement H = ∇u (sert à la régularisation)
    grad_u = sp.Matrix(
        [
            [sum(dNx_s[_a] * U_e[2 * _a] for _a in range(4)), sum(dNy_s[_a] * U_e[2 * _a] for _a in range(4))],
            [sum(dNx_s[_a] * U_e[2 * _a + 1] for _a in range(4)), sum(dNy_s[_a] * U_e[2 * _a + 1] for _a in range(4))],
        ]
    )

    def abstraire(expr):
        """Remplace I_t(...), I_t,x(...), I_t,y(...) par les symboles I_t, I_t,x, I_t,y."""
        return expr.replace(I_t, lambda *a: It_s).replace(Itx_img, lambda *a: Itx_s).replace(Ity_img, lambda *a: Ity_s)

    return (
        I0_s,
        I_t,
        It_s,
        Itx_s,
        Ity_s,
        N_s,
        U_e,
        abstraire,
        dNx_s,
        dNy_s,
        grad_u,
        phi_x,
        phi_y,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md(
                r"""
                `I_t` s'utilise comme une fonction : `I_t(phi_x, phi_y)`. Pour le facteur 1/2, utilisez
                `sp.Rational(1, 2)` (un `0.5` flottant fonctionnerait aussi, mais l'affichage serait moins lisible).
                """
            ),
        }
    )
    return


@app.cell
def _(I0_s, I_t, phi_x, phi_y, sp):
    # >>> ETUDIANT
    # # TODO 1 : densité d'énergie image en un pixel (remplacer None)
    # psi_img = None
    # <<< ETUDIANT
    # >>> SOLUTION
    psi_img = sp.Rational(1, 2) * (I0_s - I_t(phi_x, phi_y)) ** 2
    # <<< SOLUTION
    return (psi_img,)


@app.cell(hide_code=True)
def _(U_e, abstraire, mo, psi_img, sp):
    # --- dérivation automatique (cellule fournie) : résidu (8) et tangente de Gauss-Newton (8 x 8) ---
    mo.stop(psi_img is None, mo.callout(mo.md("**TODO 1** pas encore complété."), kind="warn"))
    R_img = [abstraire(sp.diff(psi_img, _Ui)) for _Ui in U_e]
    K_img = [[abstraire(sp.diff(psi_img, _Ui, _Uj)) for _Uj in U_e] for _Ui in U_e]
    return K_img, R_img


@app.cell(hide_code=True)
def _(I0_s, It_s, Itx_s, Ity_s, K_img, N_s, R_img, U_e, abstraire, mo, psi_img, sp):
    def _verifier():
        _psi = abstraire(psi_img)
        if sp.simplify(_psi - (I0_s - It_s) ** 2 / 2) != 0:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: Après remplacement de $I_t(\\dots)$ par sa valeur, on attend $\\frac12(I_0-I_t)^2$, on obtient ${sp.latex(_psi)}$."), kind="danger")
        if sp.simplify(R_img[0] + N_s[0] * Itx_s * (I0_s - It_s)) != 0 or sp.simplify(K_img[0][1] - N_s[0] ** 2 * Itx_s * Ity_s) != 0:
            return mo.callout(mo.md("::fa6-solid:xmark:: L'énergie n'a pas la bonne dépendance en $\\varphi$ : vérifiez les arguments de `I_t`."), kind="danger")
        return mo.callout(
            mo.md(
                f"::fa6-solid:check:: $\\psi_{{\\text{{img}}}} = {sp.latex(psi_img)}$\n\n"
                "**Ce que fait SymPy, étape par étape** (pour l'inconnue $U_0 = u_{x,1}$) :\n\n"
                f"1. dérivée de la fonction composée, `sp.diff(psi_img, U0)` : ${sp.latex(sp.diff(psi_img, U_e[0]))}$\n"
                f"2. on remplace $I_t(\\varphi)$, $I_{{t,x}}(\\varphi)$, $I_{{t,y}}(\\varphi)$ par leurs valeurs aux pixels (`abstraire`) : "
                f"$R_0 = {sp.latex(R_img[0])}$\n"
                f"3. on dérive une seconde fois ; les dérivées de $I_{{t,x}}$ et $I_{{t,y}}$ sont déclarées nulles (Gauss-Newton) : "
                f"$K_{{0,0}} = {sp.latex(K_img[0][0])}$, $K_{{0,1}} = {sp.latex(K_img[0][1])}$, $K_{{2,5}} = {sp.latex(K_img[2][5])}$."
            ),
            kind="success",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 6. Énergie de régularisation

    La régularisation est une densité d'énergie $\psi_{\text{reg}}(\boldsymbol{H})$ du gradient du déplacement
    $\boldsymbol{H} = \nabla\boldsymbol{u}$ (matrice SymPy `grad_u`, $2\times2$, linéaire en $\boldsymbol{U}_e$). Les régularisations
    disponibles sont rangées dans un **registre** (le dictionnaire `REGULARISATIONS`) : pour en ajouter une, il suffit d'écrire sa densité
    en SymPy, le résidu et la tangente sont obtenus par dérivation automatique.

    Chaque densité reçoit $\boldsymbol{H}$ et les coefficients de Lamé $\lambda$, $\mu$ (module d'Young pris égal à 1, son effet est absorbé
    dans $\alpha$ ; contraintes planes : $\lambda = \frac{\nu}{1-\nu^2}$, $\mu = \frac{1}{2(1+\nu)}$).

    **Ce que calcule SymPy à partir de votre énergie.** Pour l'élasticité linéaire, $\boldsymbol{\varepsilon}$ est linéaire en $\boldsymbol{U}_e$,
    $\boldsymbol{\varepsilon} = \boldsymbol{B}\,\boldsymbol{U}_e$ (en notation de Voigt), et

    $$R_i = \frac{\partial \psi_{\text{reg}}}{\partial U_i} = \boldsymbol{\sigma} : \frac{\partial \boldsymbol{\varepsilon}}{\partial U_i}
    \quad\Longrightarrow\quad \boldsymbol{R}_e = \boldsymbol{B}^T\boldsymbol{\sigma}, \qquad
    \boldsymbol{K}_e = \frac{\partial^2 \psi_{\text{reg}}}{\partial \boldsymbol{U}_e^2} = \boldsymbol{B}^T \boldsymbol{C}\, \boldsymbol{B} :$$

    on retrouve la matrice de rigidité élémentaire classique, sommée ici sur les pixels de l'élément.

    ### TODO 2 : élasticité linéaire
    Complétez `psi_elastique_lineaire(H, lam, mu)` :

    $$\boldsymbol{\varepsilon} = \frac12\big(\boldsymbol{H} + \boldsymbol{H}^T\big), \qquad
    \psi_{\text{reg}} = \frac{\lambda}{2}\big(\operatorname{tr}\boldsymbol{\varepsilon}\big)^2 + \mu\, \boldsymbol{\varepsilon} : \boldsymbol{\varepsilon}.$$

    /// attention | Attention : régularisation en petites perturbations
    L'élasticité linéaire n'est valable qu'en **HPP**. Pour une rotation rigide d'angle $\theta$,
    $\boldsymbol{H} = \boldsymbol{R}_\theta - \boldsymbol{1}$ et $\boldsymbol{\varepsilon} = (\cos\theta - 1)\,\boldsymbol{1} \neq \boldsymbol{0}$ :
    l'énergie est nulle au premier ordre seulement, et une **rotation finie est pénalisée** alors qu'elle ne déforme pas la matière.
    C'est sans conséquence ici (acier, déformations de 0,1 %, éprouvette guidée par les mors), mais pour un polymère ou
    un élastomère en grandes déformations, il faudrait une régularisation **hyperélastique**, écrite avec
    $\boldsymbol{F} = \boldsymbol{1} + \boldsymbol{H}$ (Saint-Venant-Kirchhoff, néo-hookéenne...), et identifier une loi non linéaire
    plutôt qu'un module d'Young. Il suffirait d'ajouter sa densité au registre ci-dessous.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice": mo.md(
                r"""
                Pour une matrice SymPy `A` : transposée `A.T`, trace `A.trace()`. Pour une matrice symétrique,
                $\boldsymbol{\varepsilon}:\boldsymbol{\varepsilon} = \operatorname{tr}(\boldsymbol{\varepsilon}\,\boldsymbol{\varepsilon})$,
                soit `(eps * eps).trace()`.
                """
            )
        }
    )
    return


@app.cell
def _():
    def psi_elastique_lineaire(H, lam, mu):
        """Énergie élastique linéaire (petites déformations) en fonction de H = grad(u)."""
        # >>> ETUDIANT
        # # TODO 2 : remplacer None
        # eps = None
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        eps = (H + H.T) / 2
        return lam / 2 * eps.trace() ** 2 + mu * (eps * eps).trace()
        # <<< SOLUTION

    # Registre des régularisations : nom affiché -> densité psi(H, lam, mu)
    REGULARISATIONS = {
        "Élasticité linéaire": psi_elastique_lineaire,
        # "Mon autre régularisation": psi_autre,   <- il suffit d'ajouter une ligne ici
    }
    return REGULARISATIONS, psi_elastique_lineaire


@app.cell(hide_code=True)
def _(mo, psi_elastique_lineaire, sp):
    def _verifier():
        _a, _b, _c, _d, _l, _m = sp.symbols("a b c d lambda mu")
        try:
            _psi = psi_elastique_lineaire(sp.Matrix([[_a, _b], [_c, _d]]), _l, _m)
        except Exception as _err:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `psi_elastique_lineaire` a levé une erreur : `{_err!r}`"), kind="danger")
        if _psi is None:
            return mo.callout(mo.md("**TODO 2** pas encore complété."), kind="warn")
        _attendu = _l / 2 * (_a + _d) ** 2 + _m * (_a**2 + _d**2 + (_b + _c) ** 2 / 2)
        if sp.expand(_psi - _attendu) != 0:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: Pour $H = \\begin{{pmatrix}} a & b \\\\ c & d\\end{{pmatrix}}$, on obtient ${sp.latex(sp.expand(_psi))}$."), kind="danger")
        return mo.callout(
            mo.md(
                f"::fa6-solid:check:: $\\psi_{{\\text{{reg}}}} = {sp.latex(sp.expand(_psi))}$. "
                f"Une rotation infinitésimale ($b = -c$, $a = d = 0$) ne coûte rien : $\\psi = {sp.latex(_psi.subs({_a: 0, _d: 0, _b: -_c}))}$."
            ),
            kind="success",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Paramètres de la corrélation
    """)
    return


@app.cell(hide_code=True)
def _(REGULARISATIONS, mo):
    choix_reg = mo.ui.dropdown(options=list(REGULARISATIONS), value=list(REGULARISATIONS)[0], label="Régularisation")
    alpha = mo.ui.slider(steps=[0.0, 0.001, 0.01, 0.1, 1.0, 10.0, 100.0], value=0.0, label="Poids α (px²)", show_value=True)
    nu_reg = mo.ui.slider(0.0, 0.49, value=0.3, step=0.01, label="ν de la régularisation", show_value=True)
    poids_eq = mo.ui.slider(steps=[0.0, 1e2, 1e3, 1e4, 1e5], value=1e4, label="Poids de l'écart à l'équilibre α_eq", show_value=True)
    taille_elem = mo.ui.dropdown(options={str(_h): _h for _h in (6, 8, 10, 12, 15, 20, 24, 30)}, value="15", label="Taille des éléments h (px)")
    SIGMA_FILTRE = 0.0  # filtre gaussien (px) : non utilisé, voir la remarque de la partie 3
    extrapoler = mo.ui.checkbox(value=True, label="Initialiser par extrapolation des deux images précédentes")
    panneau = mo.vstack(
        [
            mo.hstack([choix_reg, alpha, nu_reg], justify="start", gap=2),
            mo.hstack([poids_eq, taille_elem], justify="start", gap=2),
            extrapoler,
        ]
    )
    panneau
    return SIGMA_FILTRE, alpha, choix_reg, extrapoler, nu_reg, panneau, poids_eq, taille_elem


@app.cell(hide_code=True)
def _(
    I0_s,
    It_s,
    Itx_s,
    Ity_s,
    K_img,
    N_s,
    REGULARISATIONS,
    R_img,
    U_e,
    choix_reg,
    dNx_s,
    dNy_s,
    grad_u,
    mo,
    sp,
):
    # --- compilation des expressions symboliques en fonctions NumPy (cellule fournie) ---
    lam_s, mu_s = sp.symbols("lambda mu")
    psi_reg = REGULARISATIONS[choix_reg.value](grad_u, lam_s, mu_s)
    mo.stop(psi_reg is None, mo.callout(mo.md("Complétez d'abord le **TODO 2**."), kind="warn"))
    _args_img = [*U_e, *N_s, I0_s, It_s, Itx_s, Ity_s]
    _args_reg = [*U_e, *dNx_s, *dNy_s, lam_s, mu_s]
    noyaux = {
        "psi_img": sp.lambdify([I0_s, It_s], (I0_s - It_s) ** 2 / 2, "numpy"),
        "R_img": sp.lambdify(_args_img, R_img, "numpy"),
        "K_img": sp.lambdify(_args_img, K_img, "numpy"),
        "psi_reg": sp.lambdify(_args_reg, psi_reg, "numpy"),
        "R_reg": sp.lambdify(_args_reg, [sp.diff(psi_reg, _Ui) for _Ui in U_e], "numpy"),
        "K_reg": sp.lambdify(_args_reg, [[sp.diff(psi_reg, _Ui, _Uj) for _Uj in U_e] for _Ui in U_e], "numpy"),
    }
    return (noyaux,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 7. Assemblage (fourni)

    La classe `ProblemeDIC` prépare une paire d'images $(I_0, I_t)$ et sait calculer, pour un vecteur nodal $\boldsymbol{U}$ :

    * `energie(U)` : $\Pi = \Pi_{\text{img}} + \alpha\,\Pi_{\text{reg}} + \alpha_{\text{eq}}\,\Pi_{\text{eq}}$
      (les deux premiers termes sont des sommes de densités sur tous les pixels) ;
    * `residu_tangente(U)` : le résidu global $\boldsymbol{R} = \partial\Pi/\partial\boldsymbol{U}$ et la tangente
      $\boldsymbol{K}$, assemblés à partir des fonctions compilées (somme sur les pixels de chaque élément,
      puis matrice creuse `scipy.sparse`).

    Le dernier terme, l'**écart à l'équilibre**, est une seconde régularisation. Contrairement à l'énergie élastique
    $\Pi_{\text{reg}}$, il ne pénalise pas une déformation uniforme : il filtre le bruit des cartes de déformation
    sans biaiser la déformation moyenne, donc $E$. Son poids $\alpha_{\text{eq}}$ se règle avec les autres paramètres.
    Par défaut, $\alpha = 0$ : l'écart à l'équilibre suffit seul. Pour comparer avec la seule énergie élastique (votre TODO 2),
    mettez $\alpha_{\text{eq}} = 0$ et augmentez $\alpha$.

    /// details | L'énergie d'écart à l'équilibre $\Pi_{\text{eq}}$
    **Idée.** Le champ mesuré est celui d'un solide **en équilibre**. On ne connaît pas les efforts, mais on sait qu'en
    tout nœud sans effort extérieur, la somme des forces que lui transmettent les éléments voisins est nulle.

    **Forces nodales.** Avec la rigidité élastique $\boldsymbol{K}_{\text{el}}$ du maillage (loi de Hooke en contraintes
    planes, avec le $\nu$ de la régularisation, intégrée par Gauss à $2 \times 2$ points), le champ nodal $\boldsymbol{U}$
    donne les forces nodales $\boldsymbol{f} = \boldsymbol{K}_{\text{el}}\,\boldsymbol{U}$. À l'équilibre, sans force de volume,
    $\boldsymbol{f}_a = \boldsymbol{0}$ en tout nœud $a$ **intérieur** à la zone d'intérêt.

    **Bord de la zone d'intérêt.** Sur le bord, la matière coupée transmet des efforts inconnus : on n'impose pas
    $\boldsymbol{f}_a = \boldsymbol{0}$. On demande seulement que la traction $\boldsymbol{t} = \boldsymbol{\sigma}\,\boldsymbol{n}$
    varie peu le long du bord. En chaque nœud $a$ du bord, on compare les tractions moyennes $\bar{\boldsymbol{t}}_a^{-}$ et
    $\bar{\boldsymbol{t}}_a^{+}$ des deux arêtes, de longueur $L$, qui s'y rejoignent (les coins sont exclus, la normale y change).

    **Énergie.** On somme les carrés de ces écarts :

    $$\Pi_{\text{eq}} = \frac{1}{2}\sum_{a\ \text{intérieur}} \big|\boldsymbol{f}_a\big|^2 +
    \frac{1}{2}\sum_{a\ \text{bord}} \big|L\,\bar{\boldsymbol{t}}_a^{-} - L\,\bar{\boldsymbol{t}}_a^{+}\big|^2
    = \frac{1}{2}\,\boldsymbol{U}^{\mathsf T}\boldsymbol{K}_{\text{eq}}\,\boldsymbol{U},$$

    les forces étant divisées par la moyenne de la diagonale de $\boldsymbol{K}_{\text{el}}$, pour que $\alpha_{\text{eq}}$
    ne dépende ni du module ni de la taille des éléments.

    **Propriétés.**

    * $\Pi_{\text{eq}}$ est quadratique : $\boldsymbol{K}_{\text{eq}}$ est calculée une fois pour toutes (fonction `ecart_equilibre`),
      et Newton ajoute simplement $\alpha_{\text{eq}}\boldsymbol{K}_{\text{eq}}\boldsymbol{U}$ au résidu et
      $\alpha_{\text{eq}}\boldsymbol{K}_{\text{eq}}$ à la tangente.
    * Un champ de déformation uniforme est en équilibre ($\boldsymbol{f}_a = \boldsymbol{0}$) et donne une traction constante
      sur chaque côté : $\Pi_{\text{eq}} = 0$. Il n'est **pas** pénalisé. L'énergie élastique $\Pi_{\text{reg}}$, au contraire,
      vaut $\frac12 \boldsymbol{\varepsilon} : \mathbb{C} : \boldsymbol{\varepsilon}$ et tire toute déformation vers zéro.
    * Le bruit de mesure, lui, n'est pas en équilibre : il est fortement pénalisé, surtout aux petites longueurs d'onde.

    Cette régularisation est celle de la méthode de l'écart à l'équilibre (*equilibrium gap*) appliquée à la corrélation
    d'images, par exemple dans la bibliothèque `dolfin_warp` (Genet *et al.*, *Medical Image Analysis*, 2018), avec un terme
    de volume et un terme sur les tractions au bord.
    ///

    La cellule suivante vérifie que le résidu est bien la dérivée de l'énergie (comparaison à une différence finie) :
    c'est un test de vos TODO 1 et 2.
    """)
    return


@app.cell(hide_code=True)
def _(fonctions_forme, gradient_fourier, maillage, ndimage, np, sparse):
    def _empiler(valeurs, forme):
        """Liste (éventuellement imbriquée) de tableaux ou de constantes -> tableau (..., 8) ou (..., 8, 8)."""
        if isinstance(valeurs, (list, tuple)):
            return np.stack([_empiler(_v, forme) for _v in valeurs], axis=-1)
        return np.broadcast_to(np.asarray(valeurs, dtype=float), forme)

    def ecart_equilibre(noeuds, elems, lam, mu, interieur=None, surface=1.0, avec_rigidite=False):
        """Matrice K_eq (creuse, ndof x ndof) de l'énergie d'écart à l'équilibre : Pi_eq = 1/2 U^T K_eq U.
        interieur : nœuds où l'on impose f = K_el U = 0 (par défaut, ceux qui ne sont pas sur le bord du maillage).
        surface : poids du terme de bord, qui pénalise la variation de la traction le long du bord (coins exclus) ; 0 : sans.
        avec_rigidite : renvoie aussi la rigidité K_el non normalisée (module d'Young 1), qui donne les forces nodales."""
        _ndof = 2 * len(noeuds)
        _dofs = np.stack([2 * elems, 2 * elems + 1], axis=-1).reshape(-1, 8)
        _xa, _ea = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1])
        _D = np.array([[lam + 2 * mu, lam, 0], [lam, lam + 2 * mu, 0], [0, 0, mu]])
        _x = noeuds[elems]  # (n_el, 4, 2)

        def _B(xi, eta):
            """Matrice B (déformations = B U_e) et jacobien au point (xi, eta) de chaque élément."""
            _dxi, _deta = 0.25 * _xa * (1 + eta * _ea), 0.25 * _ea * (1 + xi * _xa)
            _J = np.stack([[_x[:, :, 0] @ _dxi, _x[:, :, 0] @ _deta], [_x[:, :, 1] @ _dxi, _x[:, :, 1] @ _deta]])
            _det = _J[0, 0] * _J[1, 1] - _J[0, 1] * _J[1, 0]
            _dX = (_J[1, 1][:, None] * _dxi - _J[1, 0][:, None] * _deta) / _det[:, None]
            _dY = (-_J[0, 1][:, None] * _dxi + _J[0, 0][:, None] * _deta) / _det[:, None]
            _b = np.zeros((len(elems), 3, 8))
            _b[:, 0, 0::2], _b[:, 1, 1::2] = _dX, _dY
            _b[:, 2, 0::2], _b[:, 2, 1::2] = _dY, _dX
            return _b, _det

        # rigidité intégrée par Gauss (2 x 2 points) et non sur les pixels : un petit élément découpé en escalier par la
        # grille des pixels aurait une rigidité faussée, différente selon son orientation
        _Ke = np.zeros((len(elems), 8, 8))
        for _xi in (-1 / np.sqrt(3), 1 / np.sqrt(3)):
            for _eta in (-1 / np.sqrt(3), 1 / np.sqrt(3)):
                _b, _det = _B(_xi, _eta)
                _Ke += np.einsum("eki,kl,elj->eij", _b, _D, _b) * np.abs(_det)[:, None, None]
        _I, _J = np.repeat(_dofs, 8, axis=1).ravel(), np.tile(_dofs, (1, 8)).ravel()
        _Kel = sparse.csr_matrix((_Ke.ravel(), (_I, _J)), shape=(_ndof, _ndof))
        _diag = _Kel.diagonal()
        _s = np.mean(_diag[_diag > 0])  # adimensionnée : le poids ne dépend pas de la taille des éléments
        _Kel_brute = _Kel
        _Kel = _Kel / _s
        # arêtes du bord : celles qui n'appartiennent qu'à un seul élément
        _loc = np.array([[0, 1], [1, 2], [2, 3], [3, 0]])
        _ar = elems[:, _loc]  # (n_el, 4, 2)
        _, _inv, _nb = np.unique(np.sort(_ar, axis=-1).reshape(-1, 2), axis=0, return_inverse=True, return_counts=True)
        _libre = (_nb[_inv.ravel()] == 1).reshape(len(elems), 4)
        if interieur is None:
            interieur = np.ones(len(noeuds), dtype=bool)
            interieur[_ar[_libre].ravel()] = False
        _P = sparse.diags(np.repeat(interieur, 2).astype(float))
        K_eq = _Kel.T @ _P @ _Kel  # |f|^2 sur les nœuds intérieurs, f = K_el U
        if surface:
            # traction moyenne t = sigma . n sur chaque arête du bord (sigma au milieu de l'arête), T_a U_e = L t
            _milieux = [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
            _T, _par_noeud = {}, {}
            for _k in range(4):
                _e = np.where(_libre[:, _k])[0]
                if len(_e) == 0:
                    continue
                _b, _ = _B(*_milieux[_k])
                _d = _x[_e, _loc[_k, 1]] - _x[_e, _loc[_k, 0]]
                _n = np.c_[_d[:, 1], -_d[:, 0]]
                _n *= np.sign(np.sum(_n * (_x[_e, _loc[_k, 0]] - _x[_e].mean(1)), axis=1))[:, None]  # normale sortante
                for _i, _el in enumerate(_e):
                    _nx, _ny = _n[_i]
                    _T[(_el, _k)] = (np.array([[_nx, 0, _ny], [0, _ny, _nx]]) @ _D @ _b[_el], _n[_i] / np.hypot(_nx, _ny))
                    for _a in _ar[_el, _k]:
                        _par_noeud.setdefault(_a, []).append((_el, _k))
            # en chaque nœud du bord (hors coins), écart entre les tractions des deux arêtes qui s'y rejoignent
            _lig, _col, _val, _r = [], [], [], 0
            for _a, _deux in _par_noeud.items():
                if len(_deux) != 2 or _T[_deux[0]][1] @ _T[_deux[1]][1] < 0.9:
                    continue
                for _sgn, (_el, _k) in zip((1.0, -1.0), _deux):
                    for _c in range(2):
                        _lig += [_r + _c] * 8
                        _col += list(_dofs[_el])
                        _val += list(_sgn * _T[(_el, _k)][0][_c] / _s)
                _r += 2
            _G = sparse.csr_matrix((_val, (_lig, _col)), shape=(max(_r, 1), _ndof))
            K_eq = K_eq + float(surface) * (_G.T @ _G)
        return (K_eq.tocsr(), _Kel_brute.tocsr()) if avec_rigidite else K_eq.tocsr()

    class ProblemeDIC:
        def __init__(self, I0, It, roi, h, sigma, alpha, lam, mu, noyaux, masque=None, alpha_eq=0.0):
            x0, y0, x1, y1 = roi
            self.h, self.nex, self.ney = h, (x1 - x0) // h, (y1 - y0) // h
            self.alpha, self.lam, self.mu, self.k = alpha, lam, mu, noyaux
            # nœuds sur les bords des pixels : l'élément (i, j) contient exactement h x h centres de pixels
            self.noeuds, self.elems = maillage(x0 - 0.5, y0 - 0.5, self.nex, self.ney, h)
            _px, _py = np.meshgrid(np.arange(h), np.arange(h))
            # masque (optionnel) : on ne garde que les éléments dont tous les pixels vérifient masque(X, Y)
            _org = (self.noeuds[self.elems[:, 0]] + 0.5).astype(int)
            self.garde = np.ones(len(self.elems), dtype=bool)
            if masque is not None:
                self.garde = masque(_org[:, :1] + _px.ravel()[None, :], _org[:, 1:] + _py.ravel()[None, :]).all(axis=1)
                self.elems = self.elems[self.garde]
            self.N, self.dNx, self.dNy = fonctions_forme(h)
            self.ndof = 2 * len(self.noeuds)
            self.dofs = np.stack([2 * self.elems, 2 * self.elems + 1], axis=-1).reshape(-1, 8)
            self.I = np.repeat(self.dofs, 8, axis=1).ravel()
            self.J = np.tile(self.dofs, (1, 8)).ravel()
            # nœuds qui n'appartiennent à aucun élément (dans le trou) : bloqués par un terme diagonal
            _utilises = np.zeros(self.ndof, dtype=bool)
            _utilises[self.dofs.ravel()] = True
            self.utilises = _utilises
            self.bloque = sparse.diags((~_utilises).astype(float))
            # coordonnées (entières) des pixels de chaque élément : tableaux (n_el, h²)
            _org = (self.noeuds[self.elems[:, 0]] + 0.5).astype(int)
            self.X = _org[:, :1] + _px.ravel()[None, :]
            self.Y = _org[:, 1:] + _py.ravel()[None, :]
            I0_f, I0x, I0y = gradient_fourier(I0, sigma)
            It_f, Itx, Ity = gradient_fourier(It, sigma)  # I_t et son gradient, calculés une fois par image (partie 3)
            self.I0 = I0_f[self.Y, self.X]
            self.norme = np.mean(I0x[self.Y, self.X] ** 2 + I0y[self.Y, self.X] ** 2)
            # coefficients des splines cubiques, calculés une fois pour toutes
            self.splines = [ndimage.spline_filter(_a, order=3, mode="mirror") for _a in (It_f, Itx, Ity)]
            self._N = [self.N[None, :, _a] for _a in range(4)]
            self._dN = [self.dNx[None, :, _a] for _a in range(4)] + [self.dNy[None, :, _a] for _a in range(4)]
            # écart à l'équilibre (voir la boîte de la partie 7) : volume et bord de la zone d'intérêt
            self.alpha_eq = alpha_eq
            self.K_eq = ecart_equilibre(self.noeuds, self.elems, lam, mu) if alpha_eq > 0 else None

        def deplacement_pixels(self, u):
            """Déplacements (ux, uy) en chaque pixel : tableaux (n_el, h²)."""
            Ue = u[self.dofs]
            return Ue[:, 0::2] @ self.N.T, Ue[:, 1::2] @ self.N.T

        def gradient_pixels(self, u):
            """H = grad(u) en chaque pixel : (Hxx, Hxy, Hyx, Hyy), tableaux (n_el, h²)."""
            Ue = u[self.dofs]
            return Ue[:, 0::2] @ self.dNx.T, Ue[:, 0::2] @ self.dNy.T, Ue[:, 1::2] @ self.dNx.T, Ue[:, 1::2] @ self.dNy.T

        def interpoler(self, u, avec_gradient=True):
            """I_t (et I_t,x, I_t,y) aux points phi(X) = X + u(X)."""
            _ux, _uy = self.deplacement_pixels(u)
            _pts = [self.Y + _uy, self.X + _ux]
            _n = 3 if avec_gradient else 1
            return [ndimage.map_coordinates(_c, _pts, order=3, mode="mirror", prefilter=False) for _c in self.splines[:_n]]

        def _cols(self, u):
            Ue = u[self.dofs]
            return [Ue[:, _i : _i + 1] for _i in range(8)]

        def energie(self, u):
            """(Pi, Pi_img, Pi_reg)."""
            (_It,) = self.interpoler(u, avec_gradient=False)
            Pi_img = np.sum(self.k["psi_img"](self.I0, _It)) / self.norme
            Pi_reg = np.sum(_empiler(self.k["psi_reg"](*self._cols(u), *self._dN, self.lam, self.mu), self.I0.shape))
            if self.K_eq is not None and self.alpha_eq > 0:
                Pi_eq = 0.5 * u @ (self.K_eq @ u)
                return Pi_img + self.alpha * Pi_reg + self.alpha_eq * Pi_eq, Pi_img, Pi_reg + self.alpha_eq / max(self.alpha, 1e-12) * Pi_eq
            return Pi_img + self.alpha * Pi_reg, Pi_img, Pi_reg

        def residu_tangente(self, u):
            """Résidu global R (ndof,) et tangente K (matrice creuse ndof x ndof)."""
            # le gradient de l'image courante en phi(X) entre ici, dans R_img et K_img
            _It, _Itx, _Ity = self.interpoler(u)
            _forme = self.I0.shape
            _a = (*self._cols(u), *self._N, self.I0, _It, _Itx, _Ity)
            _b = (*self._cols(u), *self._dN, self.lam, self.mu)
            Re = _empiler(self.k["R_img"](*_a), _forme).sum(1) / self.norme + self.alpha * _empiler(self.k["R_reg"](*_b), _forme).sum(1)
            Ke = _empiler(self.k["K_img"](*_a), _forme).sum(1) / self.norme + self.alpha * _empiler(self.k["K_reg"](*_b), _forme).sum(1)
            R = np.bincount(self.dofs.ravel(), Re.ravel(), self.ndof)
            K = sparse.csr_matrix((Ke.ravel(), (self.I, self.J)), shape=(self.ndof, self.ndof)) + self.bloque
            if self.K_eq is not None and self.alpha_eq > 0:
                R, K = R + self.alpha_eq * (self.K_eq @ u), K + self.alpha_eq * self.K_eq
            return R, K

        def tracer_maillage(self, ax, u=None, couleur="#e6007e", lw=0.7, amplification=1.0):
            """Trace le maillage, déformé par le champ nodal u s'il est donné (configuration actuelle phi(X)).
            amplification > 1 : la translation moyenne est conservée, l'écart à cette translation est amplifié."""
            _x, _y = self.noeuds[:, 0].copy(), self.noeuds[:, 1].copy()
            if u is not None:
                _ux, _uy = u[0::2], u[1::2]
                _mx, _my = _ux[self.utilises[0::2]].mean(), _uy[self.utilises[1::2]].mean()
                _x = _x + _mx + amplification * (_ux - _mx)
                _y = _y + _my + amplification * (_uy - _my)
            _c = np.c_[self.elems, self.elems[:, :1], np.full(len(self.elems), -1)].ravel()
            _xs, _ys = np.r_[_x, np.nan][_c], np.r_[_y, np.nan][_c]  # un seul tracé, éléments séparés par NaN
            ax.plot(_xs, _ys, color=couleur, lw=lw)

        def vers_image(self, valeurs):
            """Tableau (n_el, h²) -> image (ney*h, nex*h) de la zone d'intérêt."""
            _h = self.h
            _tout = np.full((len(self.garde), _h * _h), np.nan)  # NaN dans les éléments retirés
            _tout[self.garde] = valeurs
            return _tout.reshape(self.ney, self.nex, _h, _h).transpose(0, 2, 1, 3).reshape(self.ney * _h, self.nex * _h)

    return ProblemeDIC, ecart_equilibre


@app.cell(hide_code=True)
def _(
    ProblemeDIC,
    ROI,
    alpha,
    I0_ref,
    It_seq,
    mo,
    noyaux,
    np,
    nu_reg,
    poids_eq,
    SIGMA_FILTRE,
    taille_elem,
):
    def creer_probleme(k, h=None, sigma_f=None, alpha_r=None, alpha_e=None):
        """Problème DIC entre I_0 et l'image courante numéro k (0 = première). Paramètres par défaut : ceux des curseurs."""
        _nu = nu_reg.value
        return ProblemeDIC(
            I0_ref, It_seq[k], ROI,
            taille_elem.value if h is None else h,
            SIGMA_FILTRE if sigma_f is None else sigma_f,
            alpha.value if alpha_r is None else alpha_r,
            _nu / (1 - _nu**2), 1 / (2 * (1 + _nu)), noyaux,
            alpha_eq=poids_eq.value if alpha_e is None else alpha_e,
        )

    def _test_derivee():
        _p = creer_probleme(0, alpha_r=1.0)  # alpha > 0 : le test porte aussi sur votre énergie élastique (TODO 2)
        _rng = np.random.default_rng(3)
        _u = 0.5 * _rng.standard_normal(_p.ndof)
        _d = _rng.standard_normal(_p.ndof)
        _R, _K = _p.residu_tangente(_u)
        _eps = 1e-4
        _df = (_p.energie(_u + _eps * _d)[0] - _p.energie(_u - _eps * _d)[0]) / (2 * _eps)
        _ecart = abs(_df - _R @ _d) / abs(_df)
        _sym = abs(_K - _K.T).max()
        _vp = _d @ (_K @ _d)
        if _ecart < 2e-2 and _sym < 1e-8 and _vp > 0:
            return mo.callout(
                mo.md(f"::fa6-solid:check:: Résidu cohérent avec l'énergie : dérivée directionnelle {_df:.5g} (différences finies) contre "
                      f"{_R @ _d:.5g} (résidu), écart relatif {_ecart:.1e}. Tangente symétrique et positive."),
                kind="success",
            )
        return mo.callout(
            mo.md(f"::fa6-solid:xmark:: Différences finies {_df:.5g} contre résidu {_R @ _d:.5g} (écart relatif {_ecart:.1e}), "
                  f"asymétrie de K : {_sym:.1e}, dᵀKd = {_vp:.3g}. Revoyez les TODO 1 et 2."),
            kind="danger",
        )

    _test_derivee()
    return (creer_probleme,)


@app.cell(hide_code=True)
def _(I0_ref, creer_probleme, mo, np, plt, taille_elem):
    _p = creer_probleme(0)
    _fig, _axes = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.4, 1]})
    _ax = _axes[0]
    _ax.imshow(I0_ref, cmap="gray", vmin=0, vmax=1)
    _p.tracer_maillage(_ax)
    _ax.plot(_p.noeuds[:, 0], _p.noeuds[:, 1], ".", color="#e6007e", ms=3)
    _ax.set_title(f"Maillage Q4 sur $I_0$ : {_p.nex} × {_p.ney} éléments de {_p.h} px, {_p.ndof} inconnues")
    _ax.set_axis_off()
    # zoom sur 2 x 2 éléments : nœuds et pixels (points d'intégration)
    _ie = (_p.ney // 2) * _p.nex + _p.nex // 2
    _x0, _y0 = _p.noeuds[_p.elems[_ie, 0]]
    _ax.add_patch(plt.Rectangle((_x0, _y0), 2 * _p.h, 2 * _p.h, fill=False, color="#00a3e0", lw=2))
    _ax = _axes[1]
    _ax.imshow(I0_ref, cmap="gray", vmin=0, vmax=1)
    _ax.set_xlim(_x0 - 1, _x0 + 2 * _p.h + 1)
    _ax.set_ylim(_y0 + 2 * _p.h + 1, _y0 - 1)
    _p.tracer_maillage(_ax, lw=2)
    _px, _py = np.meshgrid(np.arange(np.ceil(_x0), _x0 + 2 * _p.h), np.arange(np.ceil(_y0), _y0 + 2 * _p.h))
    _ax.plot(_px.ravel(), _py.ravel(), "+", color="#00a3e0", ms=5, label="centres des pixels = points d'intégration")
    _ax.plot(_p.noeuds[:, 0], _p.noeuds[:, 1], "o", color="#e6007e", ms=7, label="nœuds")
    _ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), fontsize=8, ncol=2)
    _ax.set_title("Zoom sur 2 × 2 éléments")
    _ax.set_axis_off()
    _fig.tight_layout()
    mo.vstack(
        [
            taille_elem,
            mo.md("**Discrétisation.** Le maillage suit la zone d'intérêt et la taille d'éléments $h$ choisies (partie 6). "
                  "Chaque élément contient exactement $h \\times h$ pixels, qui servent de points d'intégration."),
            _fig,
        ]
    )
    return


@app.cell(hide_code=True)
def _(creer_probleme, mo, np, plt):
    _p = creer_probleme(0, alpha_e=0.0)  # sans écart à l'équilibre, qui couple aussi les nœuds voisins de voisins
    _, _K = _p.residu_tangente(np.zeros(_p.ndof))
    _ie = (_p.ney // 2) * _p.nex + _p.nex // 2
    _d = _p.dofs[_ie]
    _fig, _axes = plt.subplots(1, 2, figsize=(12, 5.2))
    _ax = _axes[0]
    _p.tracer_maillage(_ax, couleur="#999999", lw=0.6)
    _e = _p.elems[_ie]
    _ax.fill(_p.noeuds[_e, 0], _p.noeuds[_e, 1], color="#e6007e", alpha=0.3)
    _pos = [((-6, 6), "right", "bottom"), ((6, 6), "left", "bottom"), ((6, -6), "left", "top"), ((-6, -6), "right", "top")]
    for _a, _n in enumerate(_e):
        _ax.plot(*_p.noeuds[_n], "o", color="#e6007e")
        _ax.annotate(f"nœud {_n}\nddl {2 * _n}, {2 * _n + 1}", _p.noeuds[_n], xytext=_pos[_a][0], textcoords="offset points",
                     ha=_pos[_a][1], va=_pos[_a][2], fontsize=8, bbox=dict(boxstyle="round", fc="white", ec="#e6007e", lw=0.5))
    _ax.set_aspect("equal")
    _ax.invert_yaxis()
    _ax.set_title(f"Élément {_ie} et ses 4 nœuds (numérotation globale)")
    _ax.set_axis_off()
    _ax = _axes[1]
    _ax.spy(_K, markersize=0.4, color="#002d72")
    _ii, _jj = np.meshgrid(_d, _d)
    _ax.plot(_jj.ravel(), _ii.ravel(), "s", color="#e6007e", ms=2.5)
    _ax.set_title(f"Matrice tangente K ({_p.ndof} × {_p.ndof}, {100 * _K.nnz / _p.ndof**2:.1f} % de termes non nuls)")
    _fig.tight_layout()
    mo.vstack(
        [
            mo.md(r"""
    **Assemblage.** Chaque élément produit un résidu élémentaire $\boldsymbol{R}_e$ (8 termes) et une matrice
    $\boldsymbol{K}_e$ ($8 \times 8$), qui ne concernent que ses 4 nœuds, soit 8 degrés de liberté (ddl). On les **ajoute** aux lignes et colonnes
    correspondantes du système global : en rose, la contribution de l'élément choisi. Un nœud n'est couplé qu'aux nœuds des
    éléments qui l'entourent, d'où une matrice **creuse** (presque entièrement nulle) et **en bande**, que `scipy.sparse` stocke
    et résout efficacement.
    """),
            _fig,
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 8. Algorithme de Newton avec recherche linéaire (fourni)

    On cherche $\boldsymbol{U}$ tel que $\boldsymbol{R}(\boldsymbol{U}) = \boldsymbol{0}$ (voir le rappel sur Newton-Raphson
    à la fin de la partie 2). À chaque itération :

    1. on calcule $\boldsymbol{R}$ et $\boldsymbol{K}$, puis la **direction de Newton** $\delta\boldsymbol{U}$,
       solution de $\boldsymbol{K}\,\delta\boldsymbol{U} = -\boldsymbol{R}$ (`spsolve`) ;
    2. **recherche linéaire par rebroussement** (*backtracking*) : on part d'un pas $t = 1$ et on le divise par 2 tant que
       l'énergie ne baisse pas assez (condition d'Armijo)
       $\Pi(\boldsymbol{U} + t\,\delta\boldsymbol{U}) \le \Pi(\boldsymbol{U}) + c\, t\, \boldsymbol{R}\cdot\delta\boldsymbol{U}$, avec $c = 10^{-4}$ ;
    3. mise à jour $\boldsymbol{U} \leftarrow \boldsymbol{U} + t\,\delta\boldsymbol{U}$, jusqu'à $\|t\,\delta\boldsymbol{U}\| \le 10^{-3}\,\|\boldsymbol{U}\|$.

    Comme $\boldsymbol{K}$ est positive, $\boldsymbol{R}\cdot\delta\boldsymbol{U} < 0$ : $\delta\boldsymbol{U}$ est une direction de descente,
    et un pas assez petit fait toujours baisser l'énergie. La recherche linéaire évite qu'un pas de Newton trop long
    (loin de la solution, l'énergie image n'est pas quadratique) fasse diverger l'algorithme. Vous réutiliserez cette idée au TODO 5.
    """)
    return


@app.cell(hide_code=True)
def _(np, spsolve):
    def newton(probleme, u0, tol=1e-3, itmax=30, c_armijo=1e-4, t_min=1 / 64):
        u = u0.copy()
        _E = probleme.energie(u)
        Pi = _E[0]
        # historique : énergies et champ nodal à chaque itération (pour visualiser la convergence)
        historique = [{"it": 0, "Pi": Pi, "Pi_img": _E[1], "Pi_reg": _E[2], "t": None, "u": u.copy()}]
        for it in range(1, itmax + 1):
            R, K = probleme.residu_tangente(u)
            du = spsolve(K, -R)
            t, pente = 1.0, R @ du
            _E = probleme.energie(u + t * du)
            while _E[0] > Pi + c_armijo * t * pente and t > t_min:
                t = t / 2
                _E = probleme.energie(u + t * du)
            u, Pi = u + t * du, _E[0]
            historique.append({"it": it, "Pi": Pi, "Pi_img": _E[1], "Pi_reg": _E[2], "t": t, "u": u.copy()})
            if np.linalg.norm(t * du) < tol * max(np.linalg.norm(u), 1e-12):
                break
        return u, historique

    def correler_sequence(creer, n, extrapoler=True, iterateur=lambda r: r):
        """Corrèle les n images dans l'ordre ; chaque solution initialise l'image suivante."""
        resultats, _u, _u_prec = [], None, None
        for _k in iterateur(range(n)):
            _p = creer(_k)
            if _u is None:
                _u0 = np.zeros(_p.ndof)
            elif extrapoler and _u_prec is not None:
                _u0 = 2 * _u - _u_prec
            else:
                _u0 = _u
            _u_prec = _u
            _u, _hist = newton(_p, _u0)
            resultats.append({"probleme": _p, "u": _u, "historique": _hist})
        return resultats

    return correler_sequence, newton


@app.cell(hide_code=True)
def _(mo, panneau):
    lancer = mo.ui.run_button(label="Lancer la corrélation sur toute la séquence", kind="success")
    amplification = mo.ui.slider(
        steps=[1, 10, 50, 100, 200, 500], value=100, label="Amplification de la déformation (affichage du maillage)", show_value=True
    )
    mo.vstack(
        [
            mo.md(r"""
    ---
    ## 9. Corrélation de la séquence d'images

    On traite les images **dans l'ordre** : la solution de l'image $k$ sert à initialiser l'image $k+1$
    (ou, si la case est cochée, l'extrapolation $2\boldsymbol{U}_k - \boldsymbol{U}_{k-1}$). Chaque image est toujours comparée
    à la **référence** $I_0$ (description lagrangienne totale), si bien que les erreurs ne se cumulent pas.
    Réglez les paramètres puis lancez le calcul (quelques secondes dans le navigateur).
    """),
            panneau,
            lancer,
        ]
    )
    return amplification, lancer


@app.cell(hide_code=True)
def _(correler_sequence, creer_probleme, extrapoler, It_seq, lancer, mo, time):
    mo.stop(not lancer.value, mo.callout(mo.md("Cliquez sur le bouton pour lancer la corrélation."), kind="info"))
    _t0 = time.perf_counter()
    resultats = correler_sequence(
        creer_probleme, len(It_seq), extrapoler.value,
        iterateur=lambda r: mo.status.progress_bar(r, title="Corrélation des images"),
    )
    _duree = time.perf_counter() - _t0
    mo.md(
        f"Séquence traitée en **{_duree:.1f} s** ; itérations de Newton par image : "
        + ", ".join(str(len(_r["historique"]) - 1) for _r in resultats) + "."
    )
    return (resultats,)


@app.cell(hide_code=True)
def _(It_seq, amplification, forces, mo, plt, resultats):
    # aperçu immédiat : chaque image courante avec le maillage déformé obtenu
    _n = len(resultats)
    _nc = min(_n, 6)
    _nl = -(-_n // _nc)
    _fig, _axes = plt.subplots(_nl, _nc, figsize=(2.6 * _nc, 2.8 * _nl), squeeze=False)
    for _ax in _axes.ravel():
        _ax.set_axis_off()
    for _k, (_ax, _r) in enumerate(zip(_axes.ravel(), resultats)):
        _p = _r["probleme"]
        _ax.imshow(It_seq[_k], cmap="gray", vmin=0, vmax=1)
        _p.tracer_maillage(_ax, _r["u"], lw=0.5, amplification=amplification.value)
        _ax.set_title(f"$t_{{{_k + 1}}}$ : F = {forces[_k]:.1f} kN", fontsize=9)
    _fig.suptitle(f"Maillage déformé (déformation amplifiée × {amplification.value}) superposé à chaque image courante $I_t$", fontsize=11)
    _fig.tight_layout()
    mo.vstack([amplification, _fig])
    return


@app.cell(hide_code=True)
def _(mo, resultats):
    image_affichee = mo.ui.slider(0, len(resultats), value=len(resultats), step=1, label="Image affichée (0 = référence)", show_value=True)
    return (image_affichee,)


@app.cell(hide_code=True)
def _(I0_ref, It_seq, amplification, image_affichee, mo, np, plt, resultats):
    _k = image_affichee.value - 1  # -1 : image de référence, non déformée
    _p = resultats[max(_k, 0)]["probleme"]
    _u = resultats[_k]["u"] if _k >= 0 else np.zeros(_p.ndof)
    _ux, _uy = _p.deplacement_pixels(_u)
    _Hxx, _Hxy, _Hyx, _Hyy = _p.gradient_pixels(_u)
    _exy = 0.5 * (_Hxy + _Hyx)  # déformations (petites perturbations) : partie symétrique de H
    (_It,) = _p.interpoler(_u, avec_gradient=False) if _k >= 0 else (_p.I0,)
    _ext = [_p.X.min() - 0.5, _p.X.max() + 0.5, _p.Y.max() + 0.5, _p.Y.min() - 0.5]

    _fig = plt.figure(figsize=(16, 6.4))
    _gs = _fig.add_gridspec(2, 4)
    _axes = {(0, 0): _fig.add_subplot(_gs[0, :2]), (0, 1): _fig.add_subplot(_gs[0, 2]), (0, 2): _fig.add_subplot(_gs[0, 3]),
             (1, 0): _fig.add_subplot(_gs[1, 0]), (1, 1): _fig.add_subplot(_gs[1, 1]), (1, 2): _fig.add_subplot(_gs[1, 2]),
             (1, 3): _fig.add_subplot(_gs[1, 3])}
    _ax = _axes[0, 0]
    _ax.imshow(It_seq[_k] if _k >= 0 else I0_ref, cmap="gray", vmin=0, vmax=1)
    _p.tracer_maillage(_ax, _u, lw=0.6, amplification=amplification.value)
    _ax.set_title(f"Image $I_t$, $t_{{{_k + 1}}}$, et maillage déformé (× {amplification.value})" if _k >= 0
                  else "Référence $I_0$ et maillage initial")
    _ax.set_axis_off()

    def _carte(ax, valeurs, titre, cmap="viridis", vmin=None, vmax=None):
        _im = ax.imshow(_p.vers_image(valeurs), extent=_ext, cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(titre)
        ax.set_axis_off()
        plt.colorbar(_im, ax=ax, fraction=0.046, shrink=0.7)

    _carte(_axes[0, 1], _ux, "$u_x$ (px)")
    _carte(_axes[0, 2], _uy, "$u_y$ (px)")
    # même échelle pour les trois déformations et pour toutes les images (celle de la dernière image), centrée sur zéro
    _Hd = resultats[-1]["probleme"].gradient_pixels(resultats[-1]["u"])
    _le = max(np.percentile(np.abs(np.r_[_Hd[0].ravel(), _Hd[3].ravel()]), 99.5), 1e-4)
    _carte(_axes[1, 0], _Hxx, "Déformation $\\varepsilon_{xx}$", cmap="RdBu_r", vmin=-_le, vmax=_le)
    _carte(_axes[1, 1], _Hyy, "Déformation $\\varepsilon_{yy}$", cmap="RdBu_r", vmin=-_le, vmax=_le)
    _carte(_axes[1, 2], _exy, "Déformation $\\varepsilon_{xy}$", cmap="RdBu_r", vmin=-_le, vmax=_le)
    _rl = max(np.abs(_p.I0 - _It).max(), 1e-3)
    _carte(_axes[1, 3], np.abs(_p.I0 - _It), "Résidu image $|I_0 - I_t(\\varphi(X))|$", cmap="inferno", vmin=0, vmax=_rl)
    # marges fixes (pas de tight_layout) : les cadres ne bougent pas quand on change d'image
    _fig.subplots_adjust(left=0.01, right=0.95, bottom=0.02, top=0.93, wspace=0.2, hspace=0.15)
    mo.vstack([mo.hstack([image_affichee, amplification], justify="start", gap=2), _fig])
    return


@app.cell(hide_code=True)
def _(image_affichee, mo):
    depart_nul = mo.ui.dropdown(
        options=["Translation d'ensemble seule", "Image précédente (comme dans la séquence)", "Déplacement nul"],
        value="Translation d'ensemble seule",
        label="Point de départ de Newton",
    )
    mo.vstack(
        [
            mo.md(rf"""
    ### Convergence pas à pas (image {max(image_affichee.value, 1)})

    Faites défiler les itérations de Newton : le maillage se déforme pour **se caler sur l'image courante**,
    le résidu image $|I_0 - I_t(\varphi(X))|$ s'efface et l'énergie diminue à chaque pas (recherche linéaire).

    Par défaut, Newton repart ici de la seule **translation d'ensemble** de la solution : il doit retrouver toute la déformation,
    et l'on voit le mouchetis apparaître dans le résidu puis s'effacer. Dans la séquence, chaque image part de la solution
    de l'image précédente (extrapolée) : elle est déjà presque convergée, le résidu est d'emblée au niveau du bruit et une ou
    deux itérations suffisent. Essayez aussi de partir d'un déplacement nul : sur les dernières images, que se passe-t-il ?
    """),
        ]
    )
    return (depart_nul,)


@app.cell(hide_code=True)
def _(depart_nul, image_affichee, mo, newton, np, resultats):
    _r = resultats[max(image_affichee.value, 1) - 1]  # la référence n'a rien à converger : image 1
    if depart_nul.value == "Déplacement nul":
        _, historique_vu = newton(_r["probleme"], np.zeros(_r["probleme"].ndof))
    elif depart_nul.value == "Translation d'ensemble seule":
        _u0 = np.zeros(_r["probleme"].ndof)
        _u0[0::2] = _r["u"][0::2][_r["probleme"].utilises[0::2]].mean()
        _u0[1::2] = _r["u"][1::2][_r["probleme"].utilises[1::2]].mean()
        _, historique_vu = newton(_r["probleme"], _u0)
    else:
        historique_vu = _r["historique"]
    probleme_vu = _r["probleme"]
    iteration = mo.ui.slider(0, len(historique_vu) - 1, value=0, step=1, label="Itération de Newton", show_value=True, full_width=True)
    return historique_vu, iteration, probleme_vu


@app.cell(hide_code=True)
def _(It_seq, amplification, depart_nul, historique_vu, image_affichee, iteration, mo, np, plt, probleme_vu):
    _p, _h = probleme_vu, historique_vu[iteration.value]
    (_It,) = _p.interpoler(_h["u"], avec_gradient=False)
    _x0, _y0, _x1, _y1 = _p.X.min(), _p.Y.min(), _p.X.max(), _p.Y.max()
    _fig, _axes = plt.subplots(1, 3, figsize=(15, 4.6))
    _ax = _axes[0]
    _ax.imshow(It_seq[max(image_affichee.value, 1) - 1], cmap="gray", vmin=0, vmax=1)
    _p.tracer_maillage(_ax, _h["u"], amplification=amplification.value)
    _m = 0.25 * (_x1 - _x0)
    _ax.set_xlim(_x0 - _m, _x1 + _m)
    _ax.set_ylim(_y1 + _m, _y0 - _m)
    _ax.set_title(f"$I_t$ et maillage (× {amplification.value}), itération {_h['it']}" + ("" if _h["t"] is None else f" (pas t = {_h['t']:g})"))
    _ax.set_axis_off()
    _ax = _axes[1]
    # échelle de couleur fixée par le résidu de l'itération 0, pour voir le résidu diminuer d'une itération à l'autre
    (_It0,) = _p.interpoler(historique_vu[0]["u"], avec_gradient=False)
    _vmax = max(float(np.percentile(np.abs(_p.I0 - _It0), 99)), 1e-3)
    _imr = _ax.imshow(_p.vers_image(np.abs(_p.I0 - _It)), cmap="inferno", vmin=0, vmax=_vmax,
                      extent=[_x0 - 0.5, _x1 + 0.5, _y1 + 0.5, _y0 - 0.5])
    plt.colorbar(_imr, ax=_ax, fraction=0.046, shrink=0.7)
    _ax.set_title(f"Résidu $|I_0 - I_t(\\varphi(X))|$ (RMS {np.sqrt(np.mean((_p.I0 - _It) ** 2)):.3f})")
    _ax.set_axis_off()
    _ax = _axes[2]
    _its = [_e["it"] for _e in historique_vu]
    _ax.semilogy(_its, [_e["Pi"] for _e in historique_vu], "o-", color="#002d72", label="$\\Pi$ total")
    _ax.semilogy(_its, [_e["Pi_img"] for _e in historique_vu], "s--", color="#e6007e", label="$\\Pi_{img}$")
    _ax.semilogy(_its, [_p.alpha * _e["Pi_reg"] if _p.alpha * _e["Pi_reg"] > 1e-10 else np.nan for _e in historique_vu], "^--", color="#00a3e0", label="$\\alpha\\,\\Pi_{reg}$")
    _ax.axvline(_h["it"], color="k", lw=1)
    _ax.set_xlabel("itération de Newton")
    _ax.set_ylabel("énergie (px²)")
    _ax.xaxis.get_major_locator().set_params(integer=True)
    _ax.set_title("Énergies au fil des itérations")
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3, which="both")
    # marges fixes (pas de tight_layout) : les cadres ne bougent pas d'une itération ou d'une image à l'autre
    _fig.subplots_adjust(left=0.01, right=0.98, bottom=0.12, top=0.9, wspace=0.3)
    mo.vstack([iteration, mo.hstack([image_affichee, amplification, depart_nul], justify="start", gap=2), _fig])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 10. Post-traitement : déformations moyennes

    En grandes transformations, on mesure l'allongement d'une fibre matérielle initialement parallèle à $\boldsymbol{e}_x$ par
    l'**élongation** $\lambda_x = \|\boldsymbol{F}\,\boldsymbol{e}_x\|$, avec $\boldsymbol{F} = \boldsymbol{I} + \boldsymbol{H}$ le gradient de la transformation.
    La **déformation nominale** (celle de l'essai de traction classique : allongement / longueur initiale) est

    $$\varepsilon_{xx} = \lambda_x - 1 = \sqrt{(1 + H_{xx})^2 + H_{yx}^2} - 1, \qquad
    \varepsilon_{yy} = \lambda_y - 1 = \sqrt{H_{xy}^2 + (1 + H_{yy})^2} - 1.$$

    Contrairement à $H_{xx}$, ces quantités ne sont pas modifiées par une rotation de l'éprouvette dans les mors.

    ### TODO 3 : déformations moyennes
    Complétez `deformations_moyennes(Hxx, Hxy, Hyx, Hyy)` qui renvoie les moyennes de $\varepsilon_{xx}$ et $\varepsilon_{yy}$
    sur tous les pixels (les quatre arguments sont des tableaux NumPy de même forme).
    """)
    return


@app.cell
def _(np):
    def deformations_moyennes(Hxx, Hxy, Hyx, Hyy):
        """Déformations nominales moyennes (eps_xx, eps_yy) sur la zone d'intérêt."""
        # >>> ETUDIANT
        # # TODO 3 : remplacer None
        # eps_xx = None
        # eps_yy = None
        # <<< ETUDIANT
        # >>> SOLUTION
        eps_xx = np.mean(np.sqrt((1 + Hxx) ** 2 + Hyx**2)) - 1
        eps_yy = np.mean(np.sqrt(Hxy**2 + (1 + Hyy) ** 2)) - 1
        # <<< SOLUTION
        return eps_xx, eps_yy

    return (deformations_moyennes,)


@app.cell(hide_code=True)
def _(deformations_moyennes, mo, np):
    def _verifier():
        _a = np.deg2rad(10.0)
        _F = np.array([[np.cos(_a), -np.sin(_a)], [np.sin(_a), np.cos(_a)]]) @ np.diag([1.2, 0.9])
        _H = [np.full((3, 4), _F[0, 0] - 1), np.full((3, 4), _F[0, 1]), np.full((3, 4), _F[1, 0]), np.full((3, 4), _F[1, 1] - 1)]
        try:
            _exx, _eyy = deformations_moyennes(*_H)
        except Exception as _err:
            return mo.callout(mo.md(f"::fa6-solid:xmark:: `deformations_moyennes` a levé une erreur : `{_err!r}`"), kind="danger")
        if _exx is None or _eyy is None:
            return mo.callout(mo.md("**TODO 3** pas encore complété."), kind="warn")
        if abs(float(_exx) - 0.2) < 1e-9 and abs(float(_eyy) + 0.1) < 1e-9:
            return mo.callout(mo.md("::fa6-solid:check:: Pour un étirement de 1,2 × 0,9 suivi d'une rotation de 10°, on retrouve bien $\\varepsilon_{xx} = 0{,}2$ et $\\varepsilon_{yy} = -0{,}1$."), kind="success")
        return mo.callout(
            mo.md(f"::fa6-solid:xmark:: Étirement 1,2 × 0,9 puis rotation de 10° : attendu (0,2 ; −0,1), obtenu ({float(_exx):.4f} ; {float(_eyy):.4f})."),
            kind="danger",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(S0, deformations_moyennes, essai, forces, mo, np, plt, resultats):
    _eps = [deformations_moyennes(*_r["probleme"].gradient_pixels(_r["u"])) for _r in resultats]
    mo.stop(_eps[0][0] is None, mo.callout(mo.md("Complétez le **TODO 3**."), kind="warn"))
    eps_xx = np.array([float(_e[0]) for _e in _eps])
    eps_yy = np.array([float(_e[1]) for _e in _eps])
    sig_nom = forces / S0  # contrainte nominale (kN/mm² = GPa)

    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(12, 4))
    _a1.plot(eps_xx, sig_nom, "o", label="DIC + capteur d'effort")
    if essai["synthetique"]:
        _a1.plot(essai["deformation_vraie"], sig_nom, "+", ms=12, label="valeurs imposées aux images")
    _a1.set_xlabel("$\\varepsilon_{xx}$ (nominale)")
    _a1.set_ylabel("$F / S_0$ (GPa)")
    _a1.set_title("Courbe de traction")
    _a1.grid(alpha=0.3)
    _a1.legend()
    _a2.plot(eps_xx, eps_yy, "o")
    _a2.set_xlabel("$\\varepsilon_{xx}$")
    _a2.set_ylabel("$\\varepsilon_{yy}$")
    _a2.set_title("Contraction transverse")
    _a2.grid(alpha=0.3)
    _fig.tight_layout()
    _fig
    return eps_xx, eps_yy


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 11. Identification de $(E, \nu)$

    On cherche les paramètres $\boldsymbol{\theta} = (E, \nu)$ qui expliquent au mieux les $n$ paliers mesurés, au sens des moindres carrés :

    $$J(E, \nu) = \sum_{k=1}^{n} \underbrace{\frac12\left(\frac{E\,\varepsilon_{xx,k} - F_k / S_0}{\sigma_{\text{réf}}}\right)^2 +
    \frac12\left(\frac{\varepsilon_{yy,k} + \nu\,\varepsilon_{xx,k}}{\varepsilon_{\text{réf}}}\right)^2}_{j_k}.$$

    Les échelles $\sigma_{\text{réf}}$ et $\varepsilon_{\text{réf}}$ (la plus grande contrainte et la plus grande déformation mesurées)
    rendent les deux termes sans dimension et comparables.

    On écrit $J$ **symboliquement** : toutes les données ($w$, $e$, $F_k$, $\varepsilon_{xx,k}$, $\varepsilon_{yy,k}$) sont des symboles.
    SymPy fournit alors le gradient $\nabla_{\boldsymbol\theta} J$ pour la minimisation, et toutes les dérivées croisées utiles
    au calcul de sensibilité (partie 12).

    ### TODO 4 : terme de coût d'un palier
    Complétez `terme_cout(E, nu, F, S, exx, eyy, sig_ref, eps_ref)` qui renvoie l'expression SymPy de $j_k$ ($S = w\,e$).

    ### TODO 5 : descente de gradient avec recherche linéaire
    Complétez `descente_gradient` : partant de $\boldsymbol\theta_0$, on répète
    $\boldsymbol\theta \leftarrow \boldsymbol\theta - t\,\nabla J(\boldsymbol\theta)$, où le pas $t$ est choisi par rebroussement
    (on part de $t = t_0$ et on divise par 2 tant que $J(\boldsymbol\theta - t\nabla J) > J(\boldsymbol\theta) - c\,t\,\|\nabla J\|^2$),
    jusqu'à ce que $\|t\,\nabla J\| <$ `tol`.

    **Mise à l'échelle (fournie).** Pour l'acier, $E \approx 200$ GPa et $\nu \approx 0{,}3$ : $J$ varie environ $1/E^2$ fois moins vite
    selon $E$ que selon $\nu$, et la descente de gradient piétinerait. On cherche donc $E = E_0\,e$, avec $E_0 = \sigma_{\text{ref}}/\varepsilon_{\text{ref}}$
    (un module apparent) et $e$ sans dimension, proche de 1 : les deux inconnues $\boldsymbol\theta = (e, \nu)$ ont alors le même ordre de grandeur.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "::fa6-solid:lightbulb:: Indice TODO 4": mo.md(
                r"""
                C'est une simple expression : `(E * exx - F / S)**2 / (2 * sig_ref**2) + ...`.
                Les arguments sont des symboles SymPy (ou des nombres) : n'utilisez pas de fonction NumPy.
                """
            ),
            "::fa6-solid:lightbulb:: Indice TODO 5": mo.md(
                r"""
                ```python
                g = grad(theta)
                t = t0
                while J(theta - t * g) > J(theta) - c_armijo * t * (g @ g):
                    t = t / 2
                theta = theta - t * g
                ```
                """
            ),
        }
    )
    return


@app.cell
def _():
    def terme_cout(E, nu, F, S, exx, eyy, sig_ref, eps_ref):
        """Contribution j_k d'un palier à la fonction coût (expression SymPy)."""
        # >>> ETUDIANT
        # # TODO 4 : remplacer None
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        return (E * exx - F / S) ** 2 / (2 * sig_ref**2) + (eyy + nu * exx) ** 2 / (2 * eps_ref**2)
        # <<< SOLUTION

    return (terme_cout,)


@app.cell
def _(np):
    def descente_gradient(J, grad, theta0, t0=1.0, c_armijo=1e-4, tol=1e-8, itmax=500):
        """Minimise J (fonction de theta, tableau NumPy) ; renvoie theta et l'historique des valeurs de J."""
        theta = np.array(theta0, dtype=float)
        historique = [J(theta)]
        for _it in range(itmax):
            # >>> ETUDIANT
            # # TODO 5 : gradient, pas t par rebroussement, mise à jour de theta (remplacer None)
            # g = None
            # t = None
            # if g is None or t is None:
            #     return None, historique
            # <<< ETUDIANT
            # >>> SOLUTION
            g = grad(theta)
            t = t0
            while J(theta - t * g) > J(theta) - c_armijo * t * (g @ g):
                t = t / 2
            theta = theta - t * g
            # <<< SOLUTION
            historique.append(J(theta))
            if np.linalg.norm(t * g) < tol:
                break
        return theta, historique

    return (descente_gradient,)


@app.cell(hide_code=True)
def _(eps_xx, eps_yy, essai, forces, mo, np, sp, terme_cout):
    # --- fonction coût symbolique et ses dérivées (cellule fournie) ---
    E_s, nu_s = sp.symbols("E nu", positive=True)
    w_s, ep_s = sp.symbols("w e", positive=True)  # largeur et épaisseur (mm)
    _n = len(forces)
    F_k = sp.symbols(f"F1:{_n + 1}")
    exx_k = sp.symbols(f"epsilon_xx1:{_n + 1}")
    eyy_k = sp.symbols(f"epsilon_yy1:{_n + 1}")
    _sig_ref = float(max(forces) / (essai["largeur_mm"] * essai["epaisseur_mm"]))
    _eps_ref = float(max(abs(eps_xx)))
    # mise à l'échelle : on cherche E = E_0 * e, avec e sans dimension, pour que les deux paramètres aient le même
    # ordre de grandeur (sinon la descente de gradient est extrêmement lente : J varie 1/E² fois moins vite selon E que selon nu)
    E_0 = _sig_ref / _eps_ref
    _termes = [terme_cout(E_0 * E_s, nu_s, F_k[_i], w_s * ep_s, exx_k[_i], eyy_k[_i], _sig_ref, _eps_ref) for _i in range(_n)]
    mo.stop(_termes[0] is None, mo.callout(mo.md("Complétez le **TODO 4**."), kind="warn"))
    J_sym = sum(_termes)
    theta_s = [E_s, nu_s]
    donnees_s = [w_s, ep_s, *F_k, *exx_k, *eyy_k]
    donnees_num = [float(_v) for _v in (essai["largeur_mm"], essai["epaisseur_mm"], *forces, *eps_xx, *eps_yy)]
    grad_sym = [sp.diff(J_sym, _t) for _t in theta_s]
    _J_num = sp.lambdify([theta_s, donnees_s], J_sym, "numpy")
    _g_num = sp.lambdify([theta_s, donnees_s], grad_sym, "numpy")

    def J_theta(theta):
        return float(_J_num(list(theta), donnees_num))

    def grad_theta(theta):
        return np.array(_g_num(list(theta), donnees_num), dtype=float)

    mo.md(f"Un terme de la fonction coût : $j_1 = {sp.latex(_termes[0])}$")
    return E_0, J_theta, donnees_num, donnees_s, grad_sym, grad_theta, theta_s


@app.cell(hide_code=True)
def _(E_0, J_theta, S0, descente_gradient, eps_xx, eps_yy, essai, forces, grad_theta, mo, np, plt):
    theta_opt, _hist = descente_gradient(J_theta, grad_theta, [1.0, 0.3])
    mo.stop(theta_opt is None, mo.callout(mo.md("Complétez le **TODO 5**."), kind="warn"))
    E_id, nu_id = E_0 * theta_opt[0], theta_opt[1]
    # solution exacte des moindres carrés (J est quadratique) pour comparaison
    _E_ls = np.sum(forces / S0 * eps_xx) / np.sum(eps_xx**2)
    _nu_ls = -np.sum(eps_yy * eps_xx) / np.sum(eps_xx**2)

    _fig, _ax = plt.subplots(figsize=(7, 3.5))
    _ax.semilogy(np.array(_hist) - min(_hist) + 1e-16, "o-", ms=3)
    _ax.set_xlabel("itération")
    _ax.set_ylabel("$J - J_{\\min}$")
    _ax.set_title("Convergence de la descente de gradient")
    _ax.grid(alpha=0.3, which="both")
    _fig.tight_layout()

    _ok = abs(E_id - _E_ls) < 1e-3 * _E_ls and abs(nu_id - _nu_ls) < 1e-3
    _txt = (
        f"**Résultat** ({len(_hist) - 1} itérations) : $E = {E_id:.2f}$ GPa, $\\nu = {nu_id:.4f}$. "
        f"Solution exacte des moindres carrés : $E = {_E_ls:.2f}$ GPa, $\\nu = {_nu_ls:.4f}$."
    )
    if essai["synthetique"]:
        _txt += (f"\n\nValeurs utilisées pour fabriquer les images : $E_{{\\text{{vrai}}}} = {essai['E_vrai']}$ GPa, "
                 f"$\\nu_{{\\text{{vrai}}}} = {essai['nu_vrai']}$ ; écart sur $E$ : {100 * (E_id / essai['E_vrai'] - 1):+.2f} %.")
    mo.vstack([mo.callout(mo.md(("::fa6-solid:check:: " if _ok else "::fa6-solid:xmark:: La descente n'a pas convergé vers le minimum. ") + _txt), kind="success" if _ok else "danger"), _fig])
    return E_id, nu_id, theta_opt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 12. Sensibilités et budget d'incertitude

    ### 12.1 Sensibilité aux données, par dérivation symbolique
    À l'optimum, le gradient est nul : $\nabla_{\boldsymbol\theta} J(\boldsymbol\theta^*, \boldsymbol p) = \boldsymbol 0$, où $\boldsymbol p$ rassemble
    les données ($w$, $e$, les efforts $F_k$ et les déformations mesurées). Si une donnée varie de $\mathrm{d}p$, l'optimum se déplace
    de façon à garder ce gradient nul. En dérivant cette condition (théorème des fonctions implicites) :

    $$\underbrace{\frac{\partial^2 J}{\partial \boldsymbol\theta^2}}_{\boldsymbol{\mathcal H}}\,\frac{\mathrm{d}\boldsymbol\theta^*}{\mathrm{d}\boldsymbol p} +
    \frac{\partial^2 J}{\partial \boldsymbol\theta\, \partial \boldsymbol p} = \boldsymbol 0
    \quad\Longrightarrow\quad
    \frac{\mathrm{d}\boldsymbol\theta^*}{\mathrm{d}\boldsymbol p} = -\,\boldsymbol{\mathcal H}^{-1}\,\frac{\partial^2 J}{\partial \boldsymbol\theta\, \partial \boldsymbol p}.$$

    Toutes ces dérivées sont obtenues par SymPy à partir de **votre** fonction coût. Vérification immédiate :
    comme $E \propto 1/(w\,e)$, on doit trouver $\frac{w}{E}\frac{\partial E}{\partial w} = -1$.

    ### 12.2 Budget d'incertitude
    Si les données sont indépendantes, d'incertitudes-types $u(p_i)$, la loi de propagation (GUM) donne

    $$u(E)^2 = \sum_i \left(\frac{\partial E}{\partial p_i}\right)^2 u(p_i)^2.$$

    Réglez l'incertitude de chaque source ci-dessous. Pour la DIC, l'incertitude sur la déformation moyenne peut être estimée
    en corrélant deux images prises sans chargement ou, sur images synthétiques, en comparant aux valeurs imposées.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    u_largeur = mo.ui.slider(0.0, 0.2, value=0.05, step=0.01, label="u(w) : pied à coulisse (mm)", show_value=True)
    u_epaisseur = mo.ui.slider(0.0, 0.2, value=0.05, step=0.01, label="u(e) : pied à coulisse (mm)", show_value=True)
    u_effort = mo.ui.slider(0.0, 2.0, value=0.5, step=0.1, label="u(F)/F : capteur d'effort (%)", show_value=True)
    u_deformation = mo.ui.slider(0.0, 1e-4, value=2e-5, step=1e-6, label="u(ε) : DIC (absolue)", show_value=True)
    return u_deformation, u_effort, u_epaisseur, u_largeur


@app.cell(hide_code=True)
def _(
    E_0,
    E_id,
    donnees_num,
    donnees_s,
    essai,
    forces,
    grad_sym,
    mo,
    np,
    nu_id,
    plt,
    sp,
    theta_opt,
    theta_s,
    u_deformation,
    u_effort,
    u_epaisseur,
    u_largeur,
):
    # --- sensibilités par le théorème des fonctions implicites (dérivées SymPy) ---
    _Hs = sp.Matrix([[sp.diff(_g, _t) for _t in theta_s] for _g in grad_sym])
    _Bs = sp.Matrix([[sp.diff(_g, _p) for _p in donnees_s] for _g in grad_sym])
    _H = np.array(sp.lambdify([theta_s, donnees_s], _Hs, "numpy")(list(theta_opt), donnees_num), dtype=float)
    _B = np.array(sp.lambdify([theta_s, donnees_s], _Bs, "numpy")(list(theta_opt), donnees_num), dtype=float)
    sensibilites = -np.linalg.solve(_H, _B)  # (2, n_donnees) : de/dp (ligne 0), dnu/dp (ligne 1)
    sensibilites[0] *= E_0  # dE/dp = E_0 de/dp
    _n = len(forces)

    # incertitudes-types de chaque donnée, regroupées par source
    _u = np.concatenate([[u_largeur.value, u_epaisseur.value], u_effort.value / 100 * forces, np.full(2 * _n, u_deformation.value)])
    _groupes = {
        "largeur w": [0], "épaisseur e": [1], "efforts F_k": list(range(2, 2 + _n)),
        "déformations ε_xx,k": list(range(2 + _n, 2 + 2 * _n)), "déformations ε_yy,k": list(range(2 + 2 * _n, 2 + 3 * _n)),
    }
    _contrib = {_nom: np.sqrt(np.sum((sensibilites[:, _idx] * _u[_idx]) ** 2, axis=1)) for _nom, _idx in _groupes.items()}
    _uE = np.sqrt(sum(_c[0] ** 2 for _c in _contrib.values()))
    _unu = np.sqrt(sum(_c[1] ** 2 for _c in _contrib.values()))
    _lignes = "\n".join(
        f"| {_nom} | {_c[0]:.4f} | {100 * _c[0] ** 2 / max(_uE**2, 1e-30):.1f} % | {_c[1]:.4f} |" for _nom, _c in _contrib.items()
    )
    _tableau = mo.md(
        f"Sensibilités normalisées : $\\frac{{w}}{{E}}\\frac{{\\partial E}}{{\\partial w}} = {sensibilites[0, 0] * essai['largeur_mm'] / E_id:+.3f}$, "
        f"$\\frac{{e}}{{E}}\\frac{{\\partial E}}{{\\partial e}} = {sensibilites[0, 1] * essai['epaisseur_mm'] / E_id:+.3f}$, "
        f"$\\sum_k \\frac{{F_k}}{{E}}\\frac{{\\partial E}}{{\\partial F_k}} = {np.sum(sensibilites[0, 2:2 + _n] * forces) / E_id:+.3f}$.\n\n"
        "| source | contribution à u(E) (GPa) | part de u(E)² | contribution à u(ν) |\n|---|---|---|---|\n" + _lignes
        + f"\n| **total** | **{_uE:.4f}** | 100 % | **{_unu:.4f}** |\n\n"
        f"**Résultat** : $E = {E_id:.1f} \\pm {2 * _uE:.1f}$ GPa et $\\nu = {nu_id:.3f} \\pm {2 * _unu:.3f}$ (incertitudes élargies, $k = 2$)."
    )
    _fig, _ax = plt.subplots(figsize=(8, 3.2))
    _ax.bar(range(1, _n + 1), sensibilites[0, 2 + _n : 2 + 2 * _n], color="#2c6fbb")
    _ax.set_xlabel("palier k")
    _ax.set_ylabel("$\\partial E / \\partial \\varepsilon_{xx,k}$ (GPa)")
    _ax.set_title("Sensibilité de E à la déformation mesurée à chaque palier")
    _ax.grid(alpha=0.3)
    _fig.tight_layout()
    mo.vstack(
        [
            mo.hstack([u_largeur, u_epaisseur], justify="start", gap=2),
            mo.hstack([u_effort, u_deformation], justify="start", gap=2),
            _tableau,
            _fig,
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    choix_etude = mo.ui.dropdown(
        options={
            "poids de régularisation α": ("alpha", [0.0, 0.01, 0.1, 1.0, 10.0, 100.0]),
            "taille des éléments h": ("h", [6, 8, 10, 15, 20, 30]),
        },
        value="poids de régularisation α",
        label="Paramètre étudié",
    )
    lancer_etude = mo.ui.run_button(label="Lancer l'étude (une corrélation complète par valeur)")
    mo.vstack(
        [
            mo.md(r"""
    ### 12.3 Sensibilité aux paramètres de la corrélation
    Les paramètres de la DIC ($\alpha$, $h$) ne sont pas des données mesurées : ils sont choisis par l'expérimentateur,
    mais ils influencent les déformations mesurées, donc $E$. On ne les dérive pas : on relance la chaîne complète
    (corrélation, déformations moyennes, identification) pour plusieurs valeurs. Comptez quelques secondes par valeur dans le navigateur.
    """),
            mo.hstack([choix_etude, lancer_etude], justify="start", gap=2),
        ]
    )
    return choix_etude, lancer_etude


@app.cell(hide_code=True)
def _(
    S0,
    choix_etude,
    correler_sequence,
    creer_probleme,
    deformations_moyennes,
    essai,
    extrapoler,
    forces,
    It_seq,
    lancer_etude,
    mo,
    np,
    plt,
):
    mo.stop(not lancer_etude.value, mo.callout(mo.md("Choisissez un paramètre et lancez l'étude."), kind="info"))
    _nom, _valeurs = choix_etude.value
    _E = []
    for _v in mo.status.progress_bar(_valeurs, title=f"Étude de {_nom}"):
        _kw = {"alpha": {"alpha_r": _v}, "h": {"h": _v}, "sigma": {"sigma_f": _v}}[_nom]
        _res = correler_sequence(lambda k, _kw=_kw: creer_probleme(k, **_kw), len(It_seq), extrapoler.value)
        _exx = np.array([float(deformations_moyennes(*_r["probleme"].gradient_pixels(_r["u"]))[0]) for _r in _res])
        _E.append(np.sum(forces / S0 * _exx) / np.sum(_exx**2))
    _fig, _ax = plt.subplots(figsize=(8, 3.5))
    _ax.plot(range(len(_valeurs)), _E, "o-")
    _ax.set_xticks(range(len(_valeurs)), [str(_v) for _v in _valeurs])
    if essai["synthetique"]:
        _ax.axhline(essai["E_vrai"], color="k", ls="--", label="$E_{\\mathrm{vrai}}$")
        _ax.legend()
    _etiquette = {"alpha": "poids de régularisation α (px²)", "h": "taille des éléments h (px)", "sigma": "filtre gaussien σ (px)"}[_nom]
    _ax.set_xlabel(_etiquette)
    _ax.set_ylabel("E identifié (GPa)")
    _ax.set_title("Influence des paramètres de la corrélation sur le module identifié")
    _ax.grid(alpha=0.3)
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 13. Analyse

    **Questions.**

    1. **Budget d'incertitude.** Quelle source domine l'incertitude sur $E$ avec les valeurs par défaut ? Quelle mesure faudrait-il
       améliorer en priorité ? Pourquoi les sensibilités à $w$ et à $e$ valent-elles exactement $-E/w$ et $-E/e$ ?
    2. **Paliers.** Comment varie $\partial E / \partial \varepsilon_{xx,k}$ d'un palier à l'autre ? Faut-il préférer beaucoup de petits
       paliers ou quelques grands ?
    3. **Régularisation.** Lancez l'étude sur $\alpha$. Pourquoi le module identifié **augmente**-t-il avec $\alpha$, alors que le champ
       de déformation est homogène ? (Pensez aux bords libres de la zone d'intérêt : un état de contrainte uniforme n'est en équilibre
       qu'avec des efforts sur ces bords.) Quel $\alpha$ choisiriez-vous ?
    4. **Taille des éléments.** Même question pour $h$, puis en augmentant le bruit d'acquisition. Quel compromis
       retrouvez-vous entre incertitude et biais ?
    5. **Petites perturbations.** Remplacez dans le TODO 3 la déformation nominale par la composante $E_{xx}$ du tenseur de Green-Lagrange
       ($E_{xx} = \varepsilon_{xx} + \varepsilon_{xx}^2/2$ en traction pure), puis par $H_{xx}$. De combien $E$ identifié change-t-il ?
       Pourquoi peut-on confondre toutes ces mesures de déformation sur de l'acier, et pas sur un élastomère ?
    6. **Jour du TP.** Sur les images réelles, quelles hypothèses de ce notebook pourraient ne plus être vérifiées
       (éclairage constant, mouvement hors plan, homogénéité du champ, comportement linéaire) ? Comment le verriez-vous dans les résultats ?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # >>> ETUDIANT
    # mo.md(r"""
    # **Vos réponses** (cellule à modifier) :
    #
    # 1. ...
    # """)
    # <<< ETUDIANT
    # >>> SOLUTION
    mo.callout(
        mo.md(r"""
        **Éléments de réponse.**

        1. Avec $u(w) = u(e) = 0{,}05$ mm sur une éprouvette de $10 \times 2$ mm, l'épaisseur domine : son incertitude relative
           (2,5 %) est cinq fois celle de la largeur. Il faut d'abord mesurer l'épaisseur plus précisément (micromètre).
           Comme $E$ identifié est proportionnel à $1/(w\,e)$, $\partial E/\partial w = -E/w$ exactement.
        2. $E^* = \sum_k \sigma_k\varepsilon_k / \sum_k \varepsilon_k^2$, donc $\partial E/\partial \varepsilon_k = (\sigma_k - 2E\varepsilon_k)/\sum_j\varepsilon_j^2
           \approx -E\,\varepsilon_k/\sum_j\varepsilon_j^2$ : la sensibilité croît avec le palier, car les grands paliers pèsent plus
           dans les moindres carrés. Avec une erreur absolue $u(\varepsilon)$ identique à chaque palier, $u(E)/E \approx u(\varepsilon)/\sqrt{\sum_k\varepsilon_k^2}$ :
           multiplier les paliers et aller loin en déformation réduit l'incertitude, tant que le comportement reste linéaire.
        3. L'énergie élastique pénalise **toute** déformation, même homogène. Sans effort sur le bord de la zone d'intérêt,
           la régularisation « tire » les bords vers l'intérieur : la déformation mesurée est sous-estimée, donc $E$ surestimé.
           Le biais croît avec $\alpha$. On choisit le plus petit $\alpha$ qui stabilise la mesure (ici $\alpha \lesssim 0{,}1$ sans écart à l'équilibre).
           Les régularisations par **écart à l'équilibre** (*equilibrium gap*) évitent ce biais : avec $\alpha_{\text{eq}}$ actif, $\alpha = 0$ suffit (réglage par défaut), et l'énergie élastique ne sert plus qu'à la comparaison.
        4. De petits éléments donnent une mesure plus bruitée (moins de pixels par inconnue) ; de grands éléments
           ou une forte régularisation réduisent le bruit mais peuvent introduire un biais. Sur un champ homogène, le biais lié à $h$
           est faible, et l'on peut prendre de grands éléments.
        5. Les mesures diffèrent de termes d'ordre $\varepsilon^2$ : l'écart relatif vaut $\varepsilon_{xx}/2 \approx 0{,}1$ % à 0,2 % de déformation,
           négligeable devant les autres incertitudes. C'est la définition même des petites perturbations. Sur un élastomère à 20 %,
           l'écart atteindrait 10 % : il faudrait choisir un couple contrainte / déformation cohérent (nominale avec Piola-Kirchhoff 1,
           Green-Lagrange avec Piola-Kirchhoff 2), une loi hyperélastique et une régularisation objective.
        6. Variations d'éclairage (résidu image structuré), mouvement hors plan (fausse dilatation isotrope, donc biais sur $E$ et $\nu$),
           champ non homogène près des mors (déformations non uniformes sur la carte de $\lambda_x$), comportement non linéaire ou viscoélastique
           (courbe de traction non linéaire). Le résidu image et les cartes de déformation sont les premiers indicateurs à regarder.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 14. Exploiter un champ éléments finis

    La corrélation ne fournit pas un nuage de points isolés : elle fournit un **champ éléments finis** complet, c'est-à-dire
    des déplacements nodaux $\boldsymbol U$, des fonctions de forme qui en donnent le déplacement et le gradient en **chaque pixel**,
    un résidu image en chaque pixel et la matrice tangente $\boldsymbol K$ du problème entier. Trois post-traitements en
    découlent directement ; ils portent sur la dernière image de la séquence.

    ### 14.1 Le résidu image : la mesure se contrôle elle-même
    À convergence, chaque pixel est expliqué par **une seule** cinématique, partagée par toute la zone d'intérêt.
    Si cette cinématique est la bonne, le résidu $r = I_0 - I_t(\boldsymbol\varphi(\boldsymbol X))$ ne contient plus que le bruit
    des images. Le résidu de chaque image est donc un **certificat** de la mesure, sans avoir besoin de connaître la solution.
    """)
    return


@app.cell(hide_code=True)
def _(bruit, essai, mo, np, plt, resultats):
    _rms = []
    for _r in resultats:
        (_It,) = _r["probleme"].interpoler(_r["u"], avec_gradient=False)
        _rms.append(float(np.sqrt(np.mean((_r["probleme"].I0 - _It) ** 2))))
    _p, _u = resultats[-1]["probleme"], resultats[-1]["u"]
    (_It,) = _p.interpoler(_u, avec_gradient=False)
    residu_final = (_p.I0 - _It).ravel()

    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(12, 3.6))
    _a1.bar(range(1, len(_rms) + 1), _rms, color="#002d72", label="RMS du résidu")
    if essai["synthetique"]:
        # I_0 porte le bruit du rendu, I_t celui du rendu plus le bruit ajouté : le résidu ne peut pas descendre en dessous
        _a1.axhline(np.sqrt(2 * essai["bruit_rendu"] ** 2 + bruit.value**2), color="#e6007e", ls="--",
                    label="bruit attendu de $I_0 - I_t$")
    _a1.set_xlabel("palier k")
    _a1.set_ylabel("RMS de $I_0 - I_t(\\varphi)$")
    _a1.set_title("Résidu à convergence, image par image")
    _a1.legend(fontsize=8)
    _a1.grid(alpha=0.3)
    _s = residu_final.std()
    _a2.hist(residu_final, bins=60, density=True, color="#00a3e0", alpha=0.8, label="résidu, dernière image")
    _x = np.linspace(residu_final.min(), residu_final.max(), 200)
    _a2.plot(_x, np.exp(-_x**2 / (2 * _s**2)) / (_s * np.sqrt(2 * np.pi)), "k--", label="loi normale de même écart-type")
    _a2.set_xlabel("résidu (niveaux de gris)")
    _a2.set_title("Distribution du résidu")
    _a2.legend(fontsize=8)
    _fig.tight_layout()
    mo.vstack([_fig, mo.md(f"RMS du résidu sur la dernière image : **{_rms[-1]:.4f}**.")])
    return (residu_final,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 14.2 L'incertitude de mesure, sans essai supplémentaire
    Toutes les inconnues nodales sont déterminées **ensemble**, par un seul système $\boldsymbol K\,\delta\boldsymbol U = -\boldsymbol R$.
    Un bruit d'écart-type $\sigma_r$ sur le résidu image se propage donc linéairement aux déplacements, avec la **matrice de covariance**

    $$\boldsymbol C_U = \frac{\sigma_r^2}{\langle\|\nabla I_0\|^2\rangle}\;\boldsymbol K^{-1}\,\boldsymbol K_{\text{img}}\,\boldsymbol K^{-1},$$

    où $\boldsymbol K_{\text{img}}$ est la part image de la tangente (sans régularisation). La diagonale de $\boldsymbol C_U$ donne
    l'incertitude-type de chaque déplacement nodal ; les termes hors diagonale disent comment les erreurs de nœuds voisins sont
    **corrélées**. Toute grandeur linéaire en $\boldsymbol U$, $q = \boldsymbol g\cdot\boldsymbol U$ (une déformation moyenne,
    une contrainte moyenne sur une section…), a alors pour incertitude-type $u(q) = \sqrt{\boldsymbol g^\top \boldsymbol C_U\,\boldsymbol g}$.
    On estime $\sigma_r$ par le RMS du résidu de la partie 14.1.
    """)
    return


@app.cell(hide_code=True)
def _(mo, np, plt, residu_final, resultats):
    _p, _u = resultats[-1]["probleme"], resultats[-1]["u"]
    _a = _p.alpha
    _, _K = _p.residu_tangente(_u)
    _p.alpha = 0.0
    _, _K_img = _p.residu_tangente(_u)  # même calcul sans régularisation : part image de la tangente
    _p.alpha = _a
    _Kd = _K.toarray()
    _A = np.linalg.solve(_Kd, _K_img.toarray())  # K^-1 K_img
    covariance_U = float(np.mean(residu_final**2)) / _p.norme * np.linalg.solve(_Kd, _A.T).T  # K^-1 K_img K^-1
    _uU = np.sqrt(np.clip(np.diag(covariance_U), 0, None))

    # déformation moyenne <H_xx> = g . U (moyenne des dérivées des fonctions de forme sur tous les pixels)
    _g = np.zeros(_p.ndof)
    for _e in range(len(_p.elems)):
        _g[_p.dofs[_e, 0::2]] += _p.dNx.sum(0)
    _g /= _p.I0.size
    u_eps_dic = float(np.sqrt(_g @ covariance_U @ _g))

    _fig, _axes = plt.subplots(1, 2, figsize=(12, 4.6))
    _vmax = _uU[_p.utilises].max()
    for _ax, _comp, _titre in ((_axes[0], 0, "$u(U_x)$ aux nœuds (px)"), (_axes[1], 1, "$u(U_y)$ aux nœuds (px)")):
        _p.tracer_maillage(_ax, couleur="#cccccc", lw=0.5)
        _sc = _ax.scatter(_p.noeuds[:, 0], _p.noeuds[:, 1], c=_uU[_comp::2], cmap="magma_r", vmin=0, vmax=_vmax, s=40, edgecolor="k", lw=0.3)
        _ax.set_aspect("equal")
        _ax.invert_yaxis()
        _ax.set_axis_off()
        _ax.set_title(_titre)
        plt.colorbar(_sc, ax=_ax, fraction=0.046)
    _fig.tight_layout()
    mo.vstack(
        [
            _fig,
            mo.md(
                f"Incertitude-type des déplacements nodaux : de **{_uU[_p.utilises].min():.4f}** à **{_vmax:.4f}** px "
                f"(médiane {np.median(_uU[_p.utilises]):.4f} px). "
                f"Incertitude-type sur la déformation moyenne : $u(\\langle\\varepsilon_{{xx}}\\rangle) =$ **{u_eps_dic:.1e}** : "
                f"c'est la valeur à reporter dans le curseur $u(\\varepsilon)$ du budget (partie 12.2)."
            ),
        ]
    )
    return covariance_U, u_eps_dic


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 14.3 Des déplacements aux contraintes : l'équilibre section par section
    Le champ mesuré vit dans le **même espace éléments finis** qu'un calcul de structure : ses déformations s'obtiennent en dérivant
    exactement les fonctions de forme, sans différences finies sur des points bruités. Avec $(E, \nu)$ identifiés et la loi de Hooke
    en contraintes planes, on en déduit la contrainte $\sigma_{xx} = \frac{E}{1 - \nu^2}(\varepsilon_{xx} + \nu\,\varepsilon_{yy})$
    en chaque pixel, que l'on moyenne sur chaque **colonne d'éléments** (une section droite de l'éprouvette).
    L'équilibre impose que cette contrainte moyenne soit la **même** dans toutes les sections, égale à $F/S_0$.
    Chaque moyenne est linéaire en $\boldsymbol U$ : son incertitude se lit sur $\boldsymbol C_U$ (partie 14.2).
    """)
    return


@app.cell(hide_code=True)
def _(E_id, S0, covariance_U, forces, mo, np, nu_id, plt, resultats):
    _p, _u = resultats[-1]["probleme"], resultats[-1]["u"]
    _x_org = _p.noeuds[_p.elems[:, 0], 0]
    _col = np.round((_x_org - _x_org.min()) / _p.h).astype(int)
    _nc = _col.max() + 1
    _G = np.zeros((_nc, _p.ndof))  # sigma_xx moyen de la colonne c = G[c] . U
    _c = E_id / (1 - nu_id**2)
    for _e in range(len(_p.elems)):
        _G[_col[_e], _p.dofs[_e, 0::2]] += _c * _p.dNx.sum(0)
        _G[_col[_e], _p.dofs[_e, 1::2]] += _c * nu_id * _p.dNy.sum(0)
    _G /= (np.bincount(_col, minlength=_nc) * _p.h**2)[:, None]
    _sig = _G @ _u
    _us = np.sqrt(np.einsum("ij,jk,ik->i", _G, covariance_U, _G))
    _xc = _x_org.min() + _p.h * (np.arange(_nc) + 0.5)

    _fig, _ax = plt.subplots(figsize=(9, 3.8))
    _ax.errorbar(_xc, _sig, yerr=2 * _us, fmt="o", color="#002d72", capsize=3, label="$\\langle\\sigma_{xx}\\rangle$ de la section $\\pm 2u$")
    _ax.axhline(forces[-1] / S0, color="#e6007e", ls="--", label="$F / S_0$ (capteur d'effort)")
    _ax.set_xlabel("position de la section x (px)")
    _ax.set_ylabel("contrainte (GPa)")
    _ax.set_title(f"Contrainte moyenne par section, dernière image (h = {_p.h} px)")
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3)
    _fig.tight_layout()
    _dans = int(np.sum(np.abs(_sig - forces[-1] / S0) <= 2 * _us))
    mo.vstack(
        [
            _fig,
            mo.md(f"{_dans} sections sur {_nc} sont compatibles avec $F/S_0$ à $\\pm 2u$ près ; "
                  f"incertitude-type d'une section : {np.median(_us):.3f} GPa ; dispersion observée : {_sig.std(ddof=1):.3f} GPa."),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    7. **Résidu.** Le RMS du résidu est-il au niveau du bruit des images, et cela pour tous les paliers ? Qu'en concluez-vous sur la
       cinématique choisie ? Où et comment le résidu signalerait-il un défaut de la mesure (reflet, poussière, fissure) ?
    8. **Incertitude.** Où les déplacements nodaux sont-ils les moins bien connus ? Expliquez-le en comptant les éléments, donc les pixels,
       qui renseignent chaque nœud. Comparez $u(\langle\varepsilon_{xx}\rangle)$ à la valeur du curseur $u(\varepsilon)$ de la partie 12.2 et
       refaites le budget. Pourquoi faut-il toute la matrice $\boldsymbol C_U$, et pas seulement sa diagonale, pour obtenir cette incertitude ?
    9. **Équilibre.** Les contraintes par section sont-elles compatibles avec $F/S_0$ ? Diminuez $h$ (partie 6) puis relancez :
       que deviennent les barres d'incertitude, et la dispersion observée est-elle bien prédite par $\boldsymbol C_U$ ?
       Si l'on ne disposait que de déplacements mesurés en des points isolés, chacun calculé indépendamment des autres,
       que faudrait-il ajouter pour obtenir ces trois post-traitements ?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # >>> ETUDIANT
    # mo.md(r"""
    # **Vos réponses** (cellule à modifier) :
    #
    # 7. ...
    # """)
    # <<< ETUDIANT
    # >>> SOLUTION
    mo.callout(
        mo.md(r"""
        **Éléments de réponse** (réglages par défaut : $h = 15$ px, $\alpha = 0$, $\alpha_{\text{eq}} = 10^4$, bruit 0,005).

        7. Le RMS du résidu vaut entre 0,005 et 0,0066 selon le palier, sous la ligne du bruit attendu (≈ 0,007 : le bruit du rendu,
           présent sur les deux images, plus le bruit ajouté aux images courantes). L'interpolation de $I_t$ à des positions non entières
           moyenne des pixels voisins et filtre une partie du bruit, d'autant plus que le déplacement tombe loin d'un nombre entier de pixels :
           d'où les variations d'un palier à l'autre. Le résidu reste au niveau du bruit et sa distribution est
           gaussienne : la cinématique explique tout ce qui n'est pas du bruit, la mesure est validée sans connaître la solution.
           Un défaut apparaîtrait comme une zone de résidu élevé et **structuré** (non gaussien), localisée sur les pixels concernés
           (voir la fissure, partie 15) ; une variation d'éclairage, comme un résidu qui croît avec le palier.
        8. Les incertitudes vont d'environ 0,0007 px au centre à 0,003 px aux coins : un nœud intérieur est partagé par 4 éléments
           ($4h^2$ pixels) et tenu par l'équilibre de ses voisins, un nœud de bord par 2 éléments, un coin par 1 seul.
           On trouve $u(\langle\varepsilon_{xx}\rangle) \approx 5 \times 10^{-6}$, bien moins que la valeur par défaut du budget
           ($2 \times 10^{-5}$, prudente) ; la DIC reste de toute façon minoritaire devant l'épaisseur. Sans écart à l'équilibre
           ($\alpha_{\text{eq}} = 0$), les incertitudes sont environ 5 fois plus grandes (0,004 à 0,016 px) et
           $u(\langle\varepsilon_{xx}\rangle) \approx 1{,}3 \times 10^{-5}$ : la régularisation apporte une information (l'équilibre)
           que les images seules ne donnent pas.
           Les erreurs de deux nœuds voisins sont corrélées (ils partagent des pixels et la régularisation les couple) ; une déformation
           est une **différence** de déplacements, dont la variance dépend de ces covariances : la diagonale seule donnerait un résultat faux.
        9. Avec $h = 15$ px, $u \approx 0{,}003$ GPa par section et les 17 sections sont compatibles avec $F/S_0 = 0{,}40$ GPa ;
           la dispersion observée (≈ 0,002 GPa) est du même ordre. En changeant $h$ (20, 10 puis 6 px), $u$ ne varie presque plus
           (0,003, 0,004 puis 0,006 GPa) et $u(\langle\varepsilon_{xx}\rangle)$ reste entre 5 et $7 \times 10^{-6}$ : l'écart à l'équilibre
           couple les éléments, si bien que raffiner n'ajoute presque pas d'inconnues indépendantes. Sans écart à l'équilibre, au contraire,
           $u$ passe de 0,024 GPa ($h = 20$) à 0,035, 0,07 puis 0,16 GPa ($h = 6$) : moins de pixels par inconnue, et une déformation est
           une dérivée. Une section hors de $\pm 2u$ de temps en temps est attendue sur des dizaines de sections.
           Avec des points isolés indépendants, il faudrait construire un maillage et une interpolation pour dériver les déplacements
           (ce qui amplifie le bruit), estimer les corrélations entre points voisins (inconnues si les zones de calcul se recouvrent),
           et définir un résidu unique par pixel : autant d'étapes que la formulation éléments finis fournit d'emblée.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo):
    saut = mo.ui.slider(0.0, 4.0, value=2.0, step=0.5, label="Saut de déplacement δ (px)", show_value=True)
    mo.vstack(
        [
            mo.md(r"""
    ---
    ## 15. Pour finir : une fissure que l'on ne peut pas mesurer

    Le déplacement cherché est **continu** : les éléments Q4 partagent leurs nœuds. Que se passe-t-il si l'éprouvette se fissure ?
    On fabrique une paire d'images où une fissure verticale, placée au milieu d'une colonne d'éléments, s'ouvre de $\delta$ pixels :
    $u_x$ fait un **saut** de $\delta$ à la traversée de la fissure. On corrèle cette paire avec les mêmes réglages que précédemment.
    """),
        ]
    )
    return (saut,)


@app.cell(hide_code=True)
def _(
    ProblemeDIC,
    alpha,
    generer_speckle,
    mo,
    newton,
    noyaux,
    np,
    nu_reg,
    plt,
    poids_eq,
    saut,
    SIGMA_FILTRE,
    taille_elem,
    transporter,
):
    _h = taille_elem.value
    _roi = (20, 20, 20 + _h * (160 // _h), 20 + _h * (160 // _h))
    _xf = 19.5 + _h * ((160 // _h) // 2) + _h / 2  # fissure au milieu d'une colonne d'éléments
    _I0 = generer_speckle(200, graine=7)
    _delta = saut.value

    def _u_fissure(X, Y):
        return 2e-3 * (X - 100) + _delta * (X > _xf), -6e-4 * (Y - 100)

    _It = transporter(_I0, _u_fissure, 0.005, graine=11)
    _nu = nu_reg.value
    _p = ProblemeDIC(_I0, _It, _roi, _h, SIGMA_FILTRE, alpha.value, _nu / (1 - _nu**2), 1 / (2 * (1 + _nu)), noyaux,
                     alpha_eq=poids_eq.value)
    _u, _hist = newton(_p, np.zeros(_p.ndof))
    _ux, _ = _p.deplacement_pixels(_u)
    (_Itu,) = _p.interpoler(_u, avec_gradient=False)
    _res = np.abs(_p.I0 - _Itu)
    _ext = [_p.X.min() - 0.5, _p.X.max() + 0.5, _p.Y.max() + 0.5, _p.Y.min() - 0.5]

    _fig, _axes = plt.subplots(1, 4, figsize=(17, 4.4), gridspec_kw={"width_ratios": [1, 1, 1, 1.2]})
    _ax = _axes[0]
    _ax.imshow(_It, cmap="gray", vmin=0, vmax=1)
    _p.tracer_maillage(_ax, _u, lw=0.6)
    _ax.axvline(_xf, color="#00a3e0", ls="--", lw=1)
    _ax.set_title(f"$I_t$ et maillage ({len(_hist) - 1} itérations)")
    _ax.set_axis_off()
    _ax = _axes[1]
    _im = _ax.imshow(_p.vers_image(_ux), extent=_ext, cmap="viridis")
    _ax.axvline(_xf, color="w", ls="--", lw=1)
    plt.colorbar(_im, ax=_ax, fraction=0.046)
    _ax.set_title("$u_x$ mesuré (px)")
    _ax.set_axis_off()
    _ax = _axes[2]
    _im = _ax.imshow(_p.vers_image(_res), extent=_ext, cmap="inferno", vmin=0, vmax=max(_res.max(), 1e-3))
    plt.colorbar(_im, ax=_ax, fraction=0.046)
    _ax.set_title("Résidu $|I_0 - I_t(\\varphi(X))|$")
    _ax.set_axis_off()
    _ax = _axes[3]
    _xs = np.arange(_roi[0], _roi[2])
    _ligne = _p.vers_image(_ux)[(_roi[3] - _roi[1]) // 2]
    _ax.plot(_xs, _u_fissure(_xs.astype(float), 0.0)[0], "k--", label="vrai (saut)")
    _ax.plot(_xs, _ligne, color="#e6007e", lw=2, label="mesuré (continu)")
    for _xn in np.unique(_p.noeuds[:, 0]):
        _ax.axvline(_xn, color="#cccccc", lw=0.5)
    _ax.set_xlabel("x (px)  (traits gris : nœuds)")
    _ax.set_ylabel("$u_x$ (px)")
    _ax.set_title("Profil horizontal au milieu de la zone")
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3)
    _fig.tight_layout()
    _rms_loin = np.sqrt(np.mean(_res[np.abs(_p.X - _xf) > _h] ** 2))
    _rms_pres = np.sqrt(np.mean(_res[np.abs(_p.X - _xf) <= _h / 2] ** 2))
    mo.vstack(
        [
            saut,
            _fig,
            mo.md(f"Résidu RMS loin de la fissure : **{_rms_loin:.3f}** ; dans l'élément fissuré : **{_rms_pres:.3f}**."),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    10. Comment le champ continu représente-t-il le saut ? Sur quelle largeur la déformation apparente est-elle « étalée » ?
       Quelle déformation $\varepsilon_{xx}$ lirait-on dans l'élément fissuré, et que vaudrait le module identifié si l'on ignorait la fissure ?
    11. Pourquoi le **résidu image** révèle-t-il la fissure, alors que le champ de déplacement, lui, reste lisse ? Que se passe-t-il
       si l'on augmente $h$ ou $\alpha$ ?
    12. Quelles cinématiques permettraient de capter la discontinuité ?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # >>> ETUDIANT
    # mo.md(r"""
    # **Vos réponses** (cellule à modifier) :
    #
    # 10. ...
    # """)
    # <<< ETUDIANT
    # >>> SOLUTION
    mo.callout(
        mo.md(r"""
        **Éléments de réponse.**

        10. Les fonctions de forme Q4 sont continues : le saut $\delta$ est remplacé par une rampe sur la largeur d'un élément, soit
           une déformation apparente $\varepsilon_{xx} \approx \delta / h$ (13 % pour $\delta = 2$ px et $h = 15$ px, sans écart à l'équilibre ; avec $\alpha_{\text{eq}} = 10^4$, le saut est étalé sur plusieurs éléments et le pic tombe vers 4 %), sans aucun rapport
           avec le matériau. Moyennée sur la zone d'intérêt, elle s'ajouterait à la déformation élastique et ferait chuter $E$ identifié.
        11. Aucun champ continu ne peut amener simultanément les pixels des deux lèvres au bon endroit : dans l'élément fissuré,
           les niveaux de gris ne correspondent plus et le résidu reste élevé, alors qu'il est au niveau du bruit ailleurs.
           Le résidu est donc l'indicateur de l'**adéquation de la cinématique** choisie. Augmenter $h$ ou $\alpha$ étale encore plus
           le saut et augmente le résidu sur une bande plus large.
        12. Des éléments discontinus (Galerkin discontinu, X-FEM avec enrichissement de type Heaviside), un maillage qui suit
           la fissure avec des nœuds dédoublés, ou une corrélation locale par imagettes indépendantes.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 16. Bonus : un essai hétérogène pour mieux mesurer $\nu$

    Sur l'éprouvette lisse, $\nu$ ne s'obtient que par le rapport $-\varepsilon_{yy}/\varepsilon_{xx}$ de deux petites déformations
    **moyennes** : la DIC n'y sert qu'à faire un extensomètre sans contact. Son vrai intérêt est de mesurer des **champs hétérogènes**,
    dont la forme dépend des paramètres du matériau.

    On considère une **plaque trouée** (trou de rayon $a$) en traction sous la contrainte lointaine $S$. Pour une plaque grande
    devant le trou, en contraintes planes, le champ de déplacement est connu (**solution de Kirsch**) :

    $$u_r = \frac{S}{4G}\left[r\left(\frac{\kappa - 1}{2} + \cos 2\theta\right) + \frac{a^2}{r}\big(1 + (1+\kappa)\cos 2\theta\big) -
    \frac{a^4}{r^3}\cos 2\theta\right],\qquad
    u_\theta = \frac{S}{4G}\left[(1 - \kappa)\frac{a^2}{r} - r - \frac{a^4}{r^3}\right]\sin 2\theta,$$

    avec $G = \frac{E}{2(1+\nu)}$ et $\kappa = \frac{3 - \nu}{1 + \nu}$. Loin du trou, on retrouve la traction uniforme ; près du trou,
    la concentration de contrainte (facteur 3) et la forme du champ dépendent de $\nu$.

    **Identification par descente de gradient.** On ne recale pas une formule sur le champ mesuré : on fait porter
    $(E, \nu)$ par la corrélation elle-même.

    * **ν, par le résidu image.** Pour un $\nu$ donné, on corrèle avec un écart à l'équilibre **quasi imposé**
      ($\alpha_{\text{eq}} = 10^6$, sans énergie élastique), dont la rigidité $\mathbb K(\nu)$ porte ce $\nu$ : le champ mesuré
      $\boldsymbol u^*(\nu)$ est alors un champ élastique de coefficient $\nu$, libre sur le bord du trou, piloté par l'image sur le bord
      de la zone d'intérêt (un terme de bord faible, poids 0,1, y lisse seulement la traction). Avec un mauvais $\nu$, ce champ ne peut pas suivre les images près du trou : le résidu image
      $\Pi_{\text{img}}(\boldsymbol u^*(\nu))$ augmente. C'est la condition de bord libre qui rend le champ sensible à $\nu$.
    * **E, par l'effort.** Le champ $\boldsymbol u^*$ ne dépend pas de $E$ ; $E$ vient de l'équilibre avec le chargement connu.
      Avec le **champ virtuel** $\boldsymbol v = (x - x_c)\,\boldsymbol e_x$ (déformation virtuelle uniforme $\varepsilon_{xx} = 1$),
      le travail des forces nodales $\mathbb K(E, \nu)\,\{U^*\}$ vaut $E\,W_1(\nu)$ et doit égaler le travail du chargement,
      $W_{\text{ext}} = \int_\Omega \sigma_{xx}\,\mathrm d\Omega$, connu par la contrainte lointaine $S$ (méthode des champs virtuels).

    On minimise, en variables adimensionnées $E = E_0\,e$ et $\nu = \nu_0 + \delta\nu\, s$ (comme en partie 12),

    $$J(e, s) = \frac{n_{\text{pix}}}{2}\,\frac{\Pi_{\text{img}}\big(\boldsymbol u^*(\nu)\big) - \Pi_{\text{ref}}}{\Pi_{\text{ref}}} +
    \frac12\left(\frac{E\,W_1(\nu)}{W_{\text{ext}}} - 1\right)^2 ,$$

    avec **votre** `descente_gradient` (TODO 5). Le premier terme est un $\chi^2$ : une unité de $J$ correspond à peu près à un écart-type.
    Le gradient demande $\mathrm d\boldsymbol u^*/\mathrm d\nu$ : comme en partie 12, on dérive la condition d'optimalité
    $\boldsymbol R(\boldsymbol u^*(\nu), \nu) = \boldsymbol 0$ (théorème des fonctions implicites),

    $$\mathbb K_{\text{tan}}\,\frac{\mathrm d\boldsymbol u^*}{\mathrm d\nu} = -\frac{\partial \boldsymbol R}{\partial \nu}
    = -\alpha_{\text{eq}}\,\frac{\partial \mathbb K_{\text{eq}}}{\partial \nu}\,\{U^*\},
    \qquad \frac{\mathrm d\Pi_{\text{img}}}{\mathrm d\nu} = \boldsymbol R_{\text{img}} \cdot \frac{\mathrm d\boldsymbol u^*}{\mathrm d\nu},$$

    soit une seule résolution linéaire de plus par itération, avec la tangente de Newton. Quelques itérations suffisent.

    **Vérification croisée.** On recale aussi, sur le champ final, la solution de Kirsch et un mouvement de corps rigide
    au sens des moindres carrés sur le domaine maillé (linéaire en $1/E$, $t_x$, $t_y$, $\omega$ pour $\nu$ fixé) :
    les deux identifications doivent concorder.

    **Un maillage qui épouse le trou.** Les images sont, comme pour l'éprouvette lisse, rendues avec Blender : une plaque mouchetée
    percée d'un vrai trou, à travers lequel on voit la paillasse. La zone d'intérêt, un carré centré sur le trou, est maillée
    « en O » : des quadrangles dont les nœuds intérieurs sont **sur le bord du trou** (à 0,5 px près),
    rangés en couches circulaires près du trou, qui se redressent progressivement pour rejoindre le carré. Les couches s'épaississent en s'éloignant du trou pour que les éléments restent proches de carrés : petits près du trou,
    où le champ varie vite, de l'ordre de $h/3$ sur le bord de la zone d'intérêt (6 px au moins).
    Les éléments ne sont plus des carrés de $h \times h$ pixels : chacun a sa forme, ses pixels et ses fonctions de forme
    $N_a(\xi(\boldsymbol X), \eta(\boldsymbol X))$, obtenues en inversant la transformation isoparamétrique
    $\boldsymbol X = \sum_a N_a(\xi, \eta)\,\boldsymbol X_a$ pixel par pixel. Les énergies, le résidu, la tangente et l'algorithme
    de Newton sont **exactement les mêmes**.

    Ce maillage est construit pour l'essai : il est symétrique comme le trou, sans lignes de raccord où les éléments
    se déformeraient, et ses éléments rapetissent là où la déformation varie vite.

    Les éléments sont petits, donc chacun voit peu de pixels : il faut régulariser davantage. Une énergie élastique forte tirerait
    toutes les déformations vers zéro et biaiserait $E$. On ajoute plutôt un **écart à l'équilibre** : avec la matrice de rigidité
    $\mathbb K$ du maillage, les forces nodales $\mathbb K\,\{U\}$ doivent être nulles en tout nœud qui ne reçoit pas d'effort
    extérieur : les nœuds intérieurs, **et ceux du bord du trou**, qui est libre. On pénalise
    $\alpha_{eq}\,\tfrac12 \|\mathbb P\,\mathbb K\,\{U\}\|^2$, où $\mathbb P$ retient ces nœuds. Seuls ceux du bord de la zone
    d'intérêt en sont exclus : la matière coupée y transmet des efforts que l'on ne connaît pas.
    Un champ élastique équilibré, comme celui de Kirsch, n'est pas pénalisé, quelle que soit la concentration de déformation au bord
    du trou ; seul le bruit, qui n'est pas équilibré, l'est. Pour la première corrélation, faite avec le $\nu$ de la régularisation,
    une petite énergie élastique ($\alpha = 30$) tient en plus les nœuds du bord de la zone d'intérêt ; l'identification,
    elle, n'utilise que l'écart à l'équilibre (voir l'encadré « À propos de la régularisation » du sujet).

    C'est l'un des atouts de la corrélation éléments finis : la cinématique mesurée peut suivre la **géométrie** de l'éprouvette,
    là où les déformations sont les plus fortes (le facteur 3 de concentration de contrainte est atteint au bord même du trou).
    """)
    return


@app.cell(hide_code=True)
def _(ProblemeDIC, ecart_equilibre, gradient_fourier, ndimage, np, sparse):
    def maillage_o(c, a, L, h, p=3):
        """Maillage Q4 « en O » épousant le trou (centre c, rayon a) dans le carré de demi-côté L, en pixels.
        Près du trou, les couches sont des cercles ; elles se déforment progressivement (poids t**p) pour rejoindre le carré :
        pas de ligne de raccord, et des éléments proches de carrés partout. Environ h sur le bord du carré."""
        _ncote = max(2, int(round(2 * L / h)))  # éléments par côté du carré
        _nt = 4 * _ncote  # éléments sur un tour
        # couches dont l'épaisseur croît en progression géométrique, de la longueur d'un arc sur le trou (d0)
        # à celle d'un élément sur le bord du carré (d1)
        _d0, _d1 = 2 * np.pi * a / _nt, 2 * L / _ncote
        _meilleur = None
        for _nr in range(2, 80):
            _dr = _d0 * (_d1 / _d0) ** (np.arange(_nr) / (_nr - 1))
            if _meilleur is None or abs(_dr.sum() - (L - a)) < abs(_meilleur.sum() - (L - a)):
                _meilleur = _dr
        _t = np.r_[0.0, np.cumsum(_meilleur)] / _meilleur.sum()
        _nr = len(_meilleur)
        # point i du tour : angle régulier sur le cercle, abscisse régulière sur le côté correspondant du carré
        _q, _s = np.arange(_nt) // _ncote, (np.arange(_nt) % _ncote) / _ncote
        _phi = -np.pi / 4 + np.pi / 2 * (_q + _s)
        _cos, _sin = np.cos(np.pi / 2 * _q), np.sin(np.pi / 2 * _q)
        _cx, _cy = np.full(_nt, float(L)), -L + 2 * L * _s  # côté droit, puis tourné de q x 90°
        _carre = np.column_stack([_cos * _cx - _sin * _cy, _sin * _cx + _cos * _cy])
        _dir = np.column_stack([np.cos(_phi), np.sin(_phi)])
        _rayon, _w = a + (L - a) * _t, _t**p
        _pts = (1 - _w)[:, None, None] * _rayon[:, None, None] * _dir[None] + _w[:, None, None] * _carre[None]
        noeuds = _pts.reshape(-1, 2) + np.asarray(c, dtype=float)
        _j, _i = np.meshgrid(np.arange(_nr), np.arange(_nt), indexing="ij")
        _n = lambda jj, ii: (jj * _nt + ii % _nt).ravel()
        elems = np.column_stack([_n(_j, _i), _n(_j, _i + 1), _n(_j + 1, _i + 1), _n(_j + 1, _i)])
        return noeuds, elems

    def pixels_elements(noeuds, elems, garder):
        """Pixels (centres entiers) de chaque élément, coordonnées locales (xi, eta) par inversion de la transformation Q4.
        Renvoie X, Y, N, dN/dX, dN/dY et le poids (1 = vrai pixel, 0 = remplissage), tableaux (n_el, n_max[, 4])."""
        _xa, _ea = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1])
        _pris = set()
        _listes = []
        for _e in elems:
            _x = noeuds[_e]
            _px, _py = np.meshgrid(np.arange(np.floor(_x[:, 0].min()), np.ceil(_x[:, 0].max()) + 1),
                                   np.arange(np.floor(_x[:, 1].min()), np.ceil(_x[:, 1].max()) + 1))
            _px, _py = _px.ravel(), _py.ravel()
            _xi, _eta = np.zeros_like(_px), np.zeros_like(_px)
            for _ in range(12):  # Newton : X(xi, eta) = pixel
                _N = 0.25 * (1 + _xi[:, None] * _xa) * (1 + _eta[:, None] * _ea)
                _Nxi = 0.25 * _xa * (1 + _eta[:, None] * _ea)
                _Neta = 0.25 * _ea * (1 + _xi[:, None] * _xa)
                _rx, _ry = _N @ _x[:, 0] - _px, _N @ _x[:, 1] - _py
                _J11, _J12, _J21, _J22 = _Nxi @ _x[:, 0], _Neta @ _x[:, 0], _Nxi @ _x[:, 1], _Neta @ _x[:, 1]
                _det = _J11 * _J22 - _J12 * _J21
                _xi = _xi - (_J22 * _rx - _J12 * _ry) / _det
                _eta = _eta - (-_J21 * _rx + _J11 * _ry) / _det
            _ok = (np.abs(_xi) <= 1 + 1e-9) & (np.abs(_eta) <= 1 + 1e-9) & garder(_px, _py)
            _ok &= np.array([(int(_a), int(_b)) not in _pris for _a, _b in zip(_px, _py)], dtype=bool)
            _pris.update(zip(_px[_ok].astype(int), _py[_ok].astype(int)))
            _xi, _eta, _px, _py = _xi[_ok], _eta[_ok], _px[_ok], _py[_ok]
            _N = 0.25 * (1 + _xi[:, None] * _xa) * (1 + _eta[:, None] * _ea)
            _Nxi = 0.25 * _xa * (1 + _eta[:, None] * _ea)
            _Neta = 0.25 * _ea * (1 + _xi[:, None] * _xa)
            _J11, _J12, _J21, _J22 = _Nxi @ _x[:, 0], _Neta @ _x[:, 0], _Nxi @ _x[:, 1], _Neta @ _x[:, 1]
            _det = _J11 * _J22 - _J12 * _J21
            _dNx = (_J22[:, None] * _Nxi - _J21[:, None] * _Neta) / _det[:, None]  # dN/dX = J^-T dN/dxi
            _dNy = (-_J12[:, None] * _Nxi + _J11[:, None] * _Neta) / _det[:, None]
            _listes.append((_px, _py, _N, _dNx, _dNy))
        _n = max(1, max(len(_l[0]) for _l in _listes))
        _sortie = [np.zeros((len(elems), _n)), np.zeros((len(elems), _n))] + [np.zeros((len(elems), _n, 4)) for _ in range(3)]
        _poids = np.zeros((len(elems), _n))
        for _i, (_px, _py, _N, _dNx, _dNy) in enumerate(_listes):
            _m = len(_px)
            if _m == 0:  # élément sans pixel utilisable : remplissage seul, il ne contribue à rien
                _sortie[0][_i], _sortie[1][_i] = np.round(noeuds[elems[_i, 0]])
                continue
            _sortie[0][_i, :_m], _sortie[1][_i, :_m] = _px, _py
            _sortie[0][_i, _m:], _sortie[1][_i, _m:] = _px[0], _py[0]  # remplissage : un pixel de l'élément, sans poids
            _sortie[2][_i, :_m], _sortie[3][_i, :_m], _sortie[4][_i, :_m] = _N, _dNx, _dNy
            _poids[_i, :_m] = 1.0
        X, Y, N, dNx, dNy = _sortie
        return X.astype(int), Y.astype(int), N, dNx, dNy, _poids

    class ProblemeDICMaillage(ProblemeDIC):
        """Même problème que ProblemeDIC, sur un maillage Q4 quelconque : chaque élément a ses pixels et ses fonctions de forme.
        Les pixels de remplissage (poids nul) ont N = 0 et I_0 = I_t : ils ne contribuent ni à l'énergie, ni à R, ni à K."""

        def __init__(self, I0, It, noeuds, elems, garder, sigma, alpha, lam, mu, noyaux, alpha_eq=0.0, bord=None):
            # alpha : énergie de régularisation de ProblemeDIC ; alpha_eq : écart à l'équilibre aux nœuds non chargés (voir plus bas)
            self.h, self.alpha, self.alpha_eq, self.lam, self.mu, self.k = None, alpha, alpha_eq, lam, mu, noyaux
            self.noeuds, self.elems = noeuds, elems
            self.X, self.Y, self.N, self.dNx, self.dNy, self.poids = pixels_elements(noeuds, elems, garder)
            self.garde = np.ones(len(elems), dtype=bool)
            self.ndof = 2 * len(noeuds)
            self.dofs = np.stack([2 * elems, 2 * elems + 1], axis=-1).reshape(-1, 8)
            self.I = np.repeat(self.dofs, 8, axis=1).ravel()
            self.J = np.tile(self.dofs, (1, 8)).ravel()
            self.utilises = np.ones(self.ndof, dtype=bool)
            self.bloque = sparse.csr_matrix((self.ndof, self.ndof))
            self.forme_image = I0.shape
            I0_f, I0x, I0y = gradient_fourier(I0, sigma)
            It_f, Itx, Ity = gradient_fourier(It, sigma)
            _vrai = self.poids > 0
            self.I0 = np.where(_vrai, I0_f[self.Y, self.X], It_f[self.Y, self.X])
            self.norme = np.mean((I0x[self.Y, self.X] ** 2 + I0y[self.Y, self.X] ** 2)[_vrai])
            self.splines = [ndimage.spline_filter(_a, order=3, mode="mirror") for _a in (It_f, Itx, Ity)]
            self._N = [self.N[:, :, _a] for _a in range(4)]
            self._dN = [self.dNx[:, :, _a] for _a in range(4)] + [self.dNy[:, :, _a] for _a in range(4)]
            # Régularisation par écart à l'équilibre (boîte de la partie 7) : f = K_el U = 0 sur les nœuds sans effort extérieur,
            # bord(x, y) donne les autres. Le bord du trou est libre : ses nœuds sont gardés. Le champ de Kirsch n'est pas pénalisé
            # (à l'erreur de discrétisation près), contrairement à l'énergie élastique, qui tire les déformations vers zéro.
            # Pas de terme de surface ici : la traction varie le long du bord carré (champ de Kirsch).
            _interieur = np.ones(len(noeuds), dtype=bool) if bord is None else ~bord(noeuds[:, 0], noeuds[:, 1])
            self.K_eq = ecart_equilibre(noeuds, elems, lam, mu, interieur=_interieur, surface=False)

        def deplacement_pixels(self, u):
            Ue = u[self.dofs]
            return np.einsum("ea,epa->ep", Ue[:, 0::2], self.N), np.einsum("ea,epa->ep", Ue[:, 1::2], self.N)

        def gradient_pixels(self, u):
            Ue = u[self.dofs]
            _g = lambda _U, _dN: np.einsum("ea,epa->ep", _U, _dN)
            return _g(Ue[:, 0::2], self.dNx), _g(Ue[:, 0::2], self.dNy), _g(Ue[:, 1::2], self.dNx), _g(Ue[:, 1::2], self.dNy)

        def vers_image(self, valeurs):
            """Tableau (n_el, n_max) -> image entière, NaN hors des éléments."""
            _im = np.full(self.forme_image, np.nan)
            _v = self.poids > 0
            _im[self.Y[_v], self.X[_v]] = valeurs[_v]
            return _im

    # régularisation : un peu d'énergie élastique (tient le bord de la zone d'intérêt) et un fort écart à l'équilibre (nœuds non chargés, y compris le bord libre du trou)
    ALPHA_TROU, ALPHA_EQ = 30.0, 1e4
    return ALPHA_EQ, ALPHA_TROU, ProblemeDICMaillage, maillage_o


@app.cell(hide_code=True)
def _(mo):
    contrainte_trou = mo.ui.slider(0.0, 0.3, value=0.3, step=0.05, label="Contrainte lointaine S (GPa, 0 = référence)", show_value=True)
    bruit_trou = mo.ui.slider(0.0, 0.02, value=0.005, step=0.0025, label="Bruit d'acquisition", show_value=True)
    return bruit_trou, contrainte_trou


@app.cell(hide_code=True)
def _(
    ALPHA_EQ,
    ALPHA_TROU,
    ProblemeDICMaillage,
    RENDU_TROU,
    SIGMA_FILTRE,
    bruit_trou,
    contrainte_trou,
    PolyCollection,
    descente_gradient,
    ecart_equilibre,
    io,
    maillage_o,
    mo,
    newton,
    noyaux,
    np,
    nu_reg,
    spsolve,
    plt,
    taille_elem,
):
    _E_vrai, _nu_vrai = float(RENDU_TROU["E_vrai"]), float(RENDU_TROU["nu_vrai"])
    _a, _c = float(RENDU_TROU["rayon_px"]), tuple(RENDU_TROU["centre_px"])  # px
    # _k = -1 : image de référence (S = 0)
    _k = int(np.argmin(np.abs(RENDU_TROU["contraintes"] - contrainte_trou.value))) if contrainte_trou.value > 0 else -1
    _S = float(RENDU_TROU["contraintes"][_k]) if _k >= 0 else 0.0

    def kirsch(X, Y, E, nu, S):
        """Déplacements (px) de Kirsch en contraintes planes ; à l'intérieur du trou, on prolonge par la valeur au bord."""
        _dx, _dy = X - _c[0], Y - _c[1]
        _r = np.maximum(np.hypot(_dx, _dy), _a)
        _t = np.arctan2(_dy, _dx)
        _G, _kk = E / (2 * (1 + nu)), (3 - nu) / (1 + nu)
        _ur = S / (4 * _G) * (_r * ((_kk - 1) / 2 + np.cos(2 * _t)) + _a**2 / _r * (1 + (1 + _kk) * np.cos(2 * _t)) - _a**4 / _r**3 * np.cos(2 * _t))
        _ut = S / (4 * _G) * ((1 - _kk) * _a**2 / _r - _r - _a**4 / _r**3) * np.sin(2 * _t)
        return _ur * np.cos(_t) - _ut * np.sin(_t), _ur * np.sin(_t) + _ut * np.cos(_t)

    # images rendues avec Blender, plus le bruit d'acquisition choisi
    _ims = RENDU_TROU["images"].astype(float) / 65535.0
    _I0 = _ims[0]
    _It = _ims[_k + 1] + bruit_trou.value * np.random.default_rng(4).standard_normal(_I0.shape)
    _h = taille_elem.value
    _L = 90  # demi-côté de la zone d'intérêt (px), un carré centré sur le trou
    _nu_r = nu_reg.value
    # maillage qui épouse le trou : nœuds intérieurs sur un cercle de rayon a + 0,5 px (au plus près du bord libre, voir l'identification),
    # éléments 3 fois plus fins que h sur le bord de la zone d'intérêt (6 px au moins), plus petits près du trou
    _rt = _a + 0.5  # rayon du bord intérieur du maillage
    _noeuds, _elems = maillage_o(_c, _rt, _L, max(_h / 3, 6))
    _p = ProblemeDICMaillage(_I0, _It, _noeuds, _elems, lambda X, Y: np.hypot(X - _c[0], Y - _c[1]) > _rt,
                             SIGMA_FILTRE, ALPHA_TROU, _nu_r / (1 - _nu_r**2), 1 / (2 * (1 + _nu_r)), noyaux, alpha_eq=ALPHA_EQ,
                             # nœuds sans écart à l'équilibre : seulement ceux du bord de la zone d'intérêt, où la matière
                             # coupée transmet des efforts inconnus. Le bord du trou est libre : K U = 0 y est vrai aussi.
                             bord=lambda x, y: np.maximum(np.abs(x - _c[0]), np.abs(y - _c[1])) > _L - 0.5)
    _zoom = [_c[0] - _L - 8, _c[0] + _L + 8, _c[1] + _L + 8, _c[1] - _L - 8]

    def _reference():
        """S = 0 : on montre seulement l'image de référence et le maillage."""
        _f, _ax = plt.subplots(figsize=(6, 5))
        _ax.imshow(_I0, cmap="gray", vmin=0, vmax=1)
        _p.tracer_maillage(_ax, lw=0.6)
        _ax.set_xlim(_zoom[0], _zoom[1])
        _ax.set_ylim(_zoom[2], _zoom[3])
        _ax.set_title(f"Référence $I_0$ et maillage ({len(_p.elems)} éléments)")
        _ax.set_axis_off()
        _f.tight_layout()
        return mo.vstack([mo.hstack([contrainte_trou, bruit_trou], justify="start", gap=2), _f,
                          mo.md("Image de référence : pas de chargement, rien à identifier. Choisissez $S > 0$.")])

    mo.stop(_k < 0, _reference())

    # initialisation : translation d'ensemble estimée au pixel près par corrélation de phase (FFT) sur la zone d'intérêt.
    # Sans elle, avec de petits éléments, Newton peut s'accrocher à une tache voisine du mouchetis (déplacement de plusieurs pixels).
    _y0, _y1, _x0, _x1 = int(_c[1] - _L), int(_c[1] + _L), int(_c[0] - _L), int(_c[0] + _L)
    _z0, _zt = _I0[_y0:_y1, _x0:_x1], _It[_y0:_y1, _x0:_x1]
    _Fc = np.fft.fft2(_zt - _zt.mean()) * np.conj(np.fft.fft2(_z0 - _z0.mean()))
    _iy, _ix = np.unravel_index(np.argmax(np.abs(np.fft.ifft2(_Fc / (np.abs(_Fc) + 1e-12)))), _z0.shape)
    _u0 = np.zeros(_p.ndof)
    _u0[0::2] = _ix - _z0.shape[1] if _ix > _z0.shape[1] // 2 else _ix
    _u0[1::2] = _iy - _z0.shape[0] if _iy > _z0.shape[0] // 2 else _iy
    _u, _hist = newton(_p, _u0)  # première corrélation, avec le nu de la régularisation : point de départ

    # ---------- identification de (E, nu) par descente de gradient (DIC « intégrée ») ----------
    # 1. Pour un nu donné, on corrèle avec un écart à l'équilibre quasi imposé (alpha_eq très grand, sans énergie élastique) :
    #    le champ mesuré est alors un champ élastique de coefficient nu, piloté par l'image sur le bord carré.
    #    Le résidu image Pi_img(nu) est le plus petit pour le bon nu.
    # 2. E n'intervient pas dans ce champ : il vient de l'effort. Avec le champ virtuel v = (x - x_c) e_x (déformation
    #    uniforme eps_xx = 1), le travail des forces nodales K_el(E) U vaut E * W1(nu) ; il doit égaler le travail extérieur
    #    W_ext du chargement exercé sur le domaine (contrainte lointaine S connue).
    _xn, _yn = _noeuds[:, 0], _noeuds[:, 1]
    # nœuds sans effort extérieur : tous sauf ceux du bord carré. Le bord du trou est libre ; c'est cette condition
    # (traction nulle) qui rend le champ sensible à nu : avec des déplacements imposés partout au bord, nu ne compterait presque pas
    _int = np.maximum(np.abs(_xn - _c[0]), np.abs(_yn - _c[1])) <= _L - 0.5
    _vx = np.zeros(_p.ndof)
    _vx[0::2] = _xn - _c[0]

    def _sxx_kirsch(X, Y):
        """Contrainte sigma_xx de Kirsch (plaque infinie, contrainte lointaine S selon x)."""
        _r, _t = np.hypot(X - _c[0], Y - _c[1]), np.arctan2(Y - _c[1], X - _c[0])
        _q = (_a / _r) ** 2
        _srr = _S / 2 * (1 - _q) + _S / 2 * (1 - 4 * _q + 3 * _q**2) * np.cos(2 * _t)
        _stt = _S / 2 * (1 + _q) - _S / 2 * (1 + 3 * _q**2) * np.cos(2 * _t)
        _srt = -_S / 2 * (1 + 2 * _q - 3 * _q**2) * np.sin(2 * _t)
        return _srr * np.cos(_t) ** 2 + _stt * np.sin(_t) ** 2 - 2 * _srt * np.sin(_t) * np.cos(_t)

    # W_ext = intégrale de sigma_xx sur le domaine maillé (travail du chargement dans le champ virtuel), en GPa.px²
    _g = np.linspace(-_L, _L, 901)
    _GX, _GY = np.meshgrid(_g + _c[0], _g + _c[1])
    _Wext = float(np.sum(np.where(np.hypot(_GX - _c[0], _GY - _c[1]) > _rt, _sxx_kirsch(_GX, _GY), 0.0)) * (_g[1] - _g[0]) ** 2)

    _ALPHA_IDENT = 1e6
    _p.alpha, _p.alpha_eq = 0.0, _ALPHA_IDENT
    _npix = int(np.sum(_p.poids > 0))
    _cache, _dernier = {}, [_u]

    # terme de bord faible (poids 0,1) : il lisse le bord carré sans gêner la traction de Kirsch, qui y varie lentement
    def _matrices(nu):
        return ecart_equilibre(_noeuds, _elems, nu / (1 - nu**2), 1 / (2 * (1 + nu)), interieur=_int, surface=0.1, avec_rigidite=True)

    def _correler(nu):
        """Corrélation à nu fixé (mise en cache) : champ u, Pi_img, K_eq et K_el (E = 1)."""
        if nu not in _cache:
            _Keq, _Kel = _matrices(nu)
            _p.K_eq = _Keq
            _uu, _ = newton(_p, _dernier[0], tol=1e-7)  # convergence serrée : J doit être lisse en nu pour la descente
            _dernier[0] = _uu
            _cache[nu] = (_uu, _p.energie(_uu)[1], _Keq, _Kel)
        return _cache[nu]

    # paramètres adimensionnés, du même ordre de grandeur (comme pour la partie 12) : E = E_0 e, nu = nu_0 + d_nu s
    _E0, _nu0, _dnu = 200.0, 0.2, 0.02
    _Pref = _correler(_nu0)[1]
    _chemin = []

    def _J(theta):
        _E, _nu = _E0 * theta[0], _nu0 + _dnu * theta[1]
        _uu, _Pimg, _, _Kel = _correler(_nu)
        _rF = _E * (_vx @ (_Kel @ _uu)) / _Wext - 1
        # terme image normalisé comme un chi² (Pi_img / Pi_ref ~ 1 par pixel) : une unité de J ~ un écart-type
        return 0.5 * _npix * (_Pimg - _Pref) / _Pref + 0.5 * _rF**2

    def _gradJ(theta):
        _E, _nu = _E0 * theta[0], _nu0 + _dnu * theta[1]
        _chemin.append((_E, _nu))
        _uu, _Pimg, _Keq, _Kel = _correler(_nu)
        # dérivées des matrices par rapport à nu (différences finies sur l'assemblage, qui ne coûte presque rien)
        _d = 1e-4
        (_Kp, _Elp), (_Km, _Elm) = _matrices(_nu + _d), _matrices(_nu - _d)
        _dKeq, _dKel = (_Kp - _Km) / (2 * _d), (_Elp - _Elm) / (2 * _d)
        # sensibilité du champ (théorème des fonctions implicites) : R(u(nu), nu) = 0  =>  K du/dnu = -dR/dnu
        _p.K_eq, _p.alpha_eq = _Keq, 0.0
        _Rimg, _ = _p.residu_tangente(_uu)  # gradient de Pi_img seul
        _p.alpha_eq = _ALPHA_IDENT
        _, _K = _p.residu_tangente(_uu)
        _du = spsolve(_K.tocsc(), -_ALPHA_IDENT * (_dKeq @ _uu))
        _W1 = _vx @ (_Kel @ _uu)
        _rF = _E * _W1 / _Wext - 1
        _dPimg = _Rimg @ _du
        _dW1 = _vx @ (_dKel @ _uu) + _vx @ (_Kel @ _du)
        return np.array([_rF * _E0 * _W1 / _Wext,
                         _dnu * (0.5 * _npix * _dPimg / _Pref + _rF * _E / _Wext * _dW1)])

    _theta, _histJ = descente_gradient(_J, _gradJ, [1.0, 0.0], tol=5e-2, itmax=30)
    mo.stop(_theta is None, mo.callout(mo.md("Complétez d'abord la descente de gradient (TODO 5, partie 12)."), kind="warn"))
    E_trou, nu_trou = float(_E0 * _theta[0]), float(_nu0 + _dnu * _theta[1])
    _gfin = float(np.linalg.norm(_gradJ(_theta)))  # gradient au point final (ajoute ce point au chemin) : contrôle de convergence
    _u = _correler(nu_trou)[0]

    # ---- la corrélation est finie : on oublie les pixels, tout est lu sur le maillage ----
    # Le résultat est un champ éléments finis : connu en tout point (x, y) par les fonctions de forme, avec ses dérivées exactes.
    _xa, _ea = np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1])
    _xe = _noeuds[_elems]  # (n_el, 4, 2)
    _Ue = _u[_p.dofs]
    _UX, _UY = _Ue[:, 0::2], _Ue[:, 1::2]

    def _evaluer(el, xi, eta):
        """Champ EF dans les éléments el aux coordonnées réduites (xi, eta) : position, déplacement, gradient, aire locale (det J)."""
        _N = 0.25 * (1 + xi[:, None] * _xa) * (1 + eta[:, None] * _ea)
        _dxi = 0.25 * _xa * (1 + eta[:, None] * _ea)
        _deta = 0.25 * _ea * (1 + xi[:, None] * _xa)
        _x, _y = _xe[el, :, 0], _xe[el, :, 1]
        _j11, _j12 = np.sum(_x * _dxi, 1), np.sum(_x * _deta, 1)
        _j21, _j22 = np.sum(_y * _dxi, 1), np.sum(_y * _deta, 1)
        _det = _j11 * _j22 - _j12 * _j21
        _dX = (_j22[:, None] * _dxi - _j21[:, None] * _deta) / _det[:, None]
        _dY = (-_j12[:, None] * _dxi + _j11[:, None] * _deta) / _det[:, None]
        _ux_, _uy_ = _UX[el], _UY[el]
        return {"X": np.sum(_x * _N, 1), "Y": np.sum(_y * _N, 1), "ux": np.sum(_ux_ * _N, 1), "uy": np.sum(_uy_ * _N, 1),
                "Hxx": np.sum(_ux_ * _dX, 1), "Hxy": np.sum(_ux_ * _dY, 1), "Hyx": np.sum(_uy_ * _dX, 1), "Hyy": np.sum(_uy_ * _dY, 1),
                "det": np.abs(_det)}

    def _en_points(Xq, Yq):
        """Champ EF aux points (Xq, Yq) : on cherche l'élément qui contient chaque point (inversion de la transformation par Newton)."""
        _cg = _xe.mean(axis=1)
        _cand = np.argsort((Xq[:, None] - _cg[:, 0]) ** 2 + (Yq[:, None] - _cg[:, 1]) ** 2, axis=1)[:, :12]
        _res_el, _res_xi, _res_eta = np.zeros(Xq.size, int), np.zeros(Xq.size), np.zeros(Xq.size)
        _trouve = np.zeros(Xq.size, bool)
        for _k in range(_cand.shape[1]):
            _el = _cand[:, _k]
            _xi, _eta = np.zeros(Xq.size), np.zeros(Xq.size)
            for _it in range(8):
                _f = _evaluer(_el, _xi, _eta)
                _dxi = 0.25 * _xa * (1 + _eta[:, None] * _ea)
                _deta = 0.25 * _ea * (1 + _xi[:, None] * _xa)
                _j11, _j12 = np.sum(_xe[_el, :, 0] * _dxi, 1), np.sum(_xe[_el, :, 0] * _deta, 1)
                _j21, _j22 = np.sum(_xe[_el, :, 1] * _dxi, 1), np.sum(_xe[_el, :, 1] * _deta, 1)
                _rx, _ry = Xq - _f["X"], Yq - _f["Y"]
                _dd = _j11 * _j22 - _j12 * _j21
                _xi, _eta = _xi + (_j22 * _rx - _j12 * _ry) / _dd, _eta + (-_j21 * _rx + _j11 * _ry) / _dd
            _ok = ~_trouve & (np.abs(_xi) <= 1 + 1e-6) & (np.abs(_eta) <= 1 + 1e-6)
            _res_el[_ok], _res_xi[_ok], _res_eta[_ok] = _el[_ok], _xi[_ok], _eta[_ok]
            _trouve |= _ok
        return _evaluer(_res_el, _res_xi, _res_eta), _trouve

    # sous-cellules : chaque élément est découpé en _ns x _ns cellules (coordonnées réduites) ; leurs centres servent à tracer les
    # cartes et à intégrer sur le domaine (poids = aire de la cellule)
    _ns = 4
    _bs = np.linspace(-1, 1, _ns + 1)
    _nel = len(_elems)
    _polys, _morceaux = [], []
    for _i in range(_ns):
        for _j in range(_ns):
            _polys.append(np.stack([0.25 * (1 + _s1 * _xa) * (1 + _s2 * _ea) @ _xe for _s1, _s2 in
                                    [(_bs[_i], _bs[_j]), (_bs[_i + 1], _bs[_j]), (_bs[_i + 1], _bs[_j + 1]), (_bs[_i], _bs[_j + 1])]], axis=1))
            _morceaux.append(_evaluer(np.arange(_nel), np.full(_nel, 0.5 * (_bs[_i] + _bs[_i + 1])), np.full(_nel, 0.5 * (_bs[_j] + _bs[_j + 1]))))
    _polys = np.concatenate(_polys)
    _G = {k: np.concatenate([m[k] for m in _morceaux]) for k in _morceaux[0]}
    _aire = _G["det"] * (2 / _ns) ** 2  # aire de chaque sous-cellule
    _moy = lambda f: float(np.sum(f * _aire) / np.sum(_aire))  # moyenne sur le domaine maillé

    # vérification croisée : recalage du champ de Kirsch sur le champ mesuré (moindres carrés linéaires en 1/E, tx, ty, omega),
    # pondérés par l'aire : c'est une intégrale sur le domaine maillé
    _X, _Y = _G["X"], _G["Y"]
    _w = np.sqrt(np.r_[_aire, _aire])
    _b = np.concatenate([_G["ux"], _G["uy"]]) * _w
    _un, _zero = np.ones(_X.size), np.zeros(_X.size)

    def _ajuster(nu):
        _gx, _gy = kirsch(_X, _Y, 1.0, nu, _S)  # champ pour E = 1 : u = g / E
        _A = np.column_stack([np.r_[_gx, _gy], np.r_[_un, _zero], np.r_[_zero, _un], np.r_[-(_Y - _c[1]), _X - _c[0]]]) * _w[:, None]
        _x, *_ = np.linalg.lstsq(_A, _b, rcond=None)
        return _x, 0.5 * np.sum((_A @ _x - _b) ** 2)

    _nus = np.linspace(0.0, 0.5, 101)
    _Jk = np.array([_ajuster(_nu)[1] for _nu in _nus])
    _i = min(max(int(np.argmin(_Jk)), 1), len(_nus) - 2)
    _c2 = np.polyfit(_nus[_i - 1 : _i + 2], _Jk[_i - 1 : _i + 2], 2)  # raffinement parabolique
    nu_kirsch = float(-_c2[1] / (2 * _c2[0]))
    E_kirsch = float(1 / _ajuster(nu_kirsch)[0][0])

    # nu « apparent » à partir des déformations moyennes, comme sur l'éprouvette lisse
    _lx = _moy(np.sqrt((1 + _G["Hxx"]) ** 2 + _G["Hyx"] ** 2)) - 1
    _ly = _moy(np.sqrt(_G["Hxy"] ** 2 + (1 + _G["Hyy"]) ** 2)) - 1
    _nu_app = float(-_ly / _lx)

    # profil de eps_xx sur l'axe vertical du trou (theta = ±90°), là où la concentration de contrainte est maximale
    _r = np.linspace(_a, _L, 200)
    _d = 1e-3
    _eps_kirsch = (kirsch(_c[0] + _d, _c[1] - _r, _E_vrai, _nu_vrai, _S)[0] - kirsch(_c[0] - _d, _c[1] - _r, _E_vrai, _nu_vrai, _S)[0]) / (2 * _d)
    # lu sur le maillage aux mêmes points, sur les deux demi-axes (au-dessus et au-dessous du trou)
    _rq = np.linspace(_rt + 1e-3, _L - 0.5, 120)
    _haut, _ok_h = _en_points(np.full(_rq.size, float(_c[0])), _c[1] - _rq)
    _bas, _ok_b = _en_points(np.full(_rq.size, float(_c[0])), _c[1] + _rq)

    def _carte_trou(ax, valeurs, cmap, vmin, vmax):
        """valeurs : tableau aux centres des sous-cellules (même ordre que _polys)."""
        _col = PolyCollection(_polys, array=valeurs, cmap=cmap, edgecolors="face", linewidths=0.3)
        _col.set_clim(vmin, vmax)
        ax.add_collection(_col)
        _tb = np.linspace(0, 2 * np.pi, 721)  # bord du trou du maillage, tracé lissé (sinon l'image le dessine en marches de pixels d'écran)
        ax.plot(_c[0] + _rt * np.cos(_tb), _c[1] + _rt * np.sin(_tb), color="#555555", lw=0.8)
        _p.tracer_maillage(ax, couleur=(0, 0, 0, 0.12), lw=0.12)  # arêtes discrètes : on devine le maillage sans masquer la carte
        return _col

    _fig, _axes = plt.subplots(2, 3, figsize=(18, 10))
    _axes = _axes[:, [0, 2, 1]]  # colonnes 0-1 : comme avant ; colonne du milieu : déplacements
    _ax = _axes[0, 0]
    _ax.imshow(_I0, cmap="gray", vmin=0, vmax=1)
    _p.tracer_maillage(_ax, lw=0.6)  # maillage de la configuration de référence, non déformé
    _ax.set_xlim(_zoom[0], _zoom[1])
    _ax.set_ylim(_zoom[2], _zoom[3])
    _ax.set_title(f"Maillage qui épouse le trou, sur $I_0$ ({len(_p.elems)} éléments)")
    _ax.set_axis_off()
    _ax = _axes[0, 1]
    _ax.imshow(_I0, cmap="gray", vmin=0, vmax=1, alpha=0.35)
    _m = _carte_trou(_ax, _G["Hxx"], cmap="viridis", vmin=0.0, vmax=3.2 * _S / _E_vrai)
    plt.colorbar(_m, ax=_ax, fraction=0.046)
    _ax.set_xlim(_zoom[0], _zoom[1])
    _ax.set_ylim(_zoom[2], _zoom[3])
    _ax.set_title("$\\varepsilon_{xx}$ mesuré")
    _ax.set_axis_off()
    # déplacements mesurés, translation d'ensemble retirée (sinon elle masque tout : environ 3 px)
    for _ax, _nom in ((_axes[0, 2], "u_x"), (_axes[1, 2], "u_y")):
        _comp = _G[_nom.replace("_", "")]
        _cent = _comp - _moy(_comp)
        _lim = np.abs(_cent).max()
        _ax.imshow(_I0, cmap="gray", vmin=0, vmax=1, alpha=0.35)
        _m = _carte_trou(_ax, _cent, cmap="RdBu_r", vmin=-_lim, vmax=_lim)
        plt.colorbar(_m, ax=_ax, fraction=0.046, label="px")
        _ax.set_xlim(_zoom[0], _zoom[1])
        _ax.set_ylim(_zoom[2], _zoom[3])
        _ax.set_title(f"${_nom}$ mesuré, moins sa moyenne ({_moy(_comp):+.2f} px)")
        _ax.set_axis_off()
    _ax = _axes[1, 0]
    _ax.plot(_r / _a, _eps_kirsch * 1e3, "k-", lw=2, label="Kirsch (valeurs vraies)")
    _ax.plot(_rq[_ok_h] / _a, _haut["Hxx"][_ok_h] * 1e3, "-", lw=1.5, color="#e6007e", label="DIC, demi-axe au-dessus du trou")
    _ax.plot(_rq[_ok_b] / _a, _bas["Hxx"][_ok_b] * 1e3, "--", lw=1.5, color="#00a3e0", label="DIC, demi-axe au-dessous du trou")
    _ax.axvline(1, color="#999999", lw=0.8)
    _ax.set_xlabel("distance au centre du trou $r / a$ (axe vertical)")
    _ax.set_ylabel("$\\varepsilon_{xx}$ (‰)")
    _ax.set_title("$\\varepsilon_{xx}$ sur l'axe vertical du trou, lu sur le maillage")
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3)
    _ax = _axes[1, 1]
    _ch = np.array(_chemin)
    _ax.plot(_ch[:, 1], _ch[:, 0], "o-", color="#e6007e", ms=4, label="itérés de la descente")
    _ax.plot(*_ch[0, ::-1], "s", color="#999999", ms=8, label="départ")
    _ax.plot(_nu_vrai, _E_vrai, "*", color="k", ms=14, label="valeurs vraies")
    _ax.plot(nu_kirsch, E_kirsch, "x", color="#00a3e0", ms=10, mew=2, label="recalage de Kirsch")
    _ax.set_xlabel("ν")
    _ax.set_ylabel("E (GPa)")
    _ax.set_title(f"Descente de gradient sur (E, ν) : {len(_histJ) - 1} itérations, $\\|\\nabla J\\|$ final = {_gfin:.0e}")
    _ax.annotate(f"E = {E_trou:.1f} GPa\nν = {nu_trou:.3f}", (nu_trou, E_trou), xytext=(-70, -30), textcoords="offset points",
                 fontsize=8, arrowprops=dict(arrowstyle="-", color="#999999"))
    _ax.legend(fontsize=8)
    _ax.grid(alpha=0.3)
    _fig.subplots_adjust(left=0.04, right=0.97, bottom=0.06, top=0.95, wspace=0.3, hspace=0.25)  # marges fixes : la figure ne bouge pas avec S

    # contraintes : loi de Hooke (contraintes planes) avec (E, nu) identifiés, sur le maillage qui épouse le trou
    _tk = np.linspace(-np.pi, np.pi, 361)
    _fig2, (_b1, _b2) = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1, 1.5]})
    _tg = np.arctan2(_G["Y"] - _c[1], _G["X"] - _c[0])
    _eg = 0.5 * (_G["Hxy"] + _G["Hyx"])
    _sxg = E_trou / (1 - nu_trou**2) * (_G["Hxx"] + nu_trou * _G["Hyy"])
    _syg = E_trou / (1 - nu_trou**2) * (_G["Hyy"] + nu_trou * _G["Hxx"])
    _sttg = _sxg * np.sin(_tg) ** 2 + _syg * np.cos(_tg) ** 2 - 2 * E_trou / (1 + nu_trou) * _eg * np.sin(_tg) * np.cos(_tg)
    # profil au bord : points du champ éléments finis tous à la même distance du centre (première rangée de sous-cellules
    # des éléments qui touchent le trou), pour comparer à Kirsch au même rayon : sigma_tt varie très vite près du bord.
    _rg = np.hypot(_G["X"] - _c[0], _G["Y"] - _c[1])
    _bord = _rg < _rg.min() + 0.2
    _rm = float(np.mean(_rg[_bord]))
    _m = _carte_trou(_b1, _sttg / _S, cmap="RdBu_r", vmin=-3, vmax=3)
    plt.colorbar(_m, ax=_b1, fraction=0.046, label="$\\sigma_{\\theta\\theta} / S$")
    _b1.set_aspect("equal")
    _b1.set_xlim(_zoom[0], _zoom[1])
    _b1.set_ylim(_zoom[2], _zoom[3])
    _b1.set_title("Contrainte orthoradiale reconstruite")
    _b1.set_axis_off()
    _kirsch_tt = _S / 2 * (1 + _a**2 / _rm**2) - _S / 2 * (1 + 3 * _a**4 / _rm**4) * np.cos(2 * _tk)
    _ordre = np.argsort(_tg[_bord])
    _b2.plot(np.degrees(_tg[_bord][_ordre]), _sttg[_bord][_ordre] / _S, ".-", ms=3, lw=0.8, color="#e6007e",
             label=f"DIC + loi de Hooke identifiée, à r = {_rm / _a:.3f} a")
    _b2.plot(np.degrees(_tk), _kirsch_tt / _S, "k-", lw=2, label=f"Kirsch à r = {_rm / _a:.3f} a")
    _b2.set_xlabel("angle θ autour du trou (°), 0° = direction de traction")
    _b2.set_ylabel("$\\sigma_{\\theta\\theta} / S$")
    _b2.set_title("Contrainte au bord du trou")
    _b2.set_xticks(range(-180, 181, 45))
    _b2.legend(fontsize=8)
    _b2.grid(alpha=0.3)
    _fig2.subplots_adjust(left=0.03, right=0.98, bottom=0.14, top=0.9, wspace=0.3)

    def _en_png(fig, dpi=110):
        """Figure -> image PNG à résolution fixée : avec des dizaines de milliers de sous-cellules et le mouchetis,
        l'affichage par défaut (haute résolution) dépasserait la taille maximale d'une sortie marimo."""
        _tampon = io.BytesIO()
        fig.savefig(_tampon, format="png", dpi=dpi)
        plt.close(fig)
        return mo.image(_tampon.getvalue(), width="100%")
    _kmax = float(np.mean(_sttg[_bord & (np.abs(np.cos(_tg)) < 0.1)] / _S))

    mo.vstack(
        [
            mo.hstack([contrainte_trou, bruit_trou], justify="start", gap=2),
            _en_png(_fig),
            mo.md(
                f"Identification par descente de gradient : **E = {E_trou:.1f} GPa, ν = {nu_trou:.3f}** "
                f"(valeurs vraies : {_E_vrai:g} GPa et {_nu_vrai} ; recalage de Kirsch sur le même champ : "
                f"E = {E_kirsch:.1f} GPa, ν = {nu_kirsch:.3f}). "
                f"Rapport des déformations moyennes : $-\\langle\\varepsilon_{{yy}}\\rangle / \\langle\\varepsilon_{{xx}}\\rangle = {_nu_app:.3f}$ "
                f"(« ν apparent »)."
            ),
            mo.md(r"""
            **Des déplacements aux contraintes.** Une fois $(E, \nu)$ identifiés, la loi de Hooke transforme le champ de déformation
            mesuré en **champ de contrainte**. Une fois la corrélation finie, on oublie les pixels : le résultat est un champ éléments finis,
            connu en tout point du maillage avec ses dérivées exactes, et toutes les cartes et courbes ci-dessus sont lues sur lui.
            Avec le maillage qui épouse le trou, ce champ est connu jusqu'au bord
            libre, là où la contrainte est maximale et où une rupture s'amorcerait : on lit directement le facteur de concentration de contrainte.
            """),
            _en_png(_fig2),
            mo.md(f"Au bord du trou, perpendiculairement à la traction ($\\theta = \\pm 90°$) : "
                  f"$\\sigma_{{\\theta\\theta}} / S \\approx$ **{_kmax:.2f}** (Kirsch : 3 au bord, "
                  f"{(1 + _a**2 / _rm**2) / 2 + (1 + 3 * _a**4 / _rm**4) / 2:.2f} à cette distance du centre)."),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    13. Pourquoi le « ν apparent » $-\langle\varepsilon_{yy}\rangle/\langle\varepsilon_{xx}\rangle$ n'est-il pas une mesure fiable de $\nu$
        sur la plaque trouée, même s'il tombe parfois près de la bonne valeur ? Pourquoi l'identification sur le champ est-elle plus sûre ?
    14. Observez le chemin de la descente de gradient. Augmentez le bruit, diminuez la contrainte, puis changez la taille des éléments $h$ (partie 6) :
        que deviennent $E$ et $\nu$ identifiés ? Comment lire l'incertitude sur $\nu$ dans $J$ ? Comparez avec la partie 12 (éprouvette lisse).
    15. **Maillage.** Comparez le profil de $\varepsilon_{xx}$ le long de l'axe vertical du trou à la solution de Kirsch. Jusqu'où
        la mesure va-t-elle ? Que deviendrait-elle avec un maillage carré régulier, dont il faudrait retirer les éléments qui touchent le trou ?
        Pourquoi l'écart à l'équilibre peut-il être pris très fort sans biaiser $(E, \nu)$, alors qu'une énergie élastique aussi forte le ferait ?
    16. **Contraintes.** Avec $(E, \nu)$ identifiés, retrouvez-vous la concentration de contrainte au bord du trou ? Pourquoi faut-il comparer
        à rayon fixé ? Qu'est-ce qui, dans la formulation par éléments finis, permet de lire les contraintes en n'importe quel point,
        indépendamment des pixels ?
    17. Quelles hypothèses du modèle de Kirsch pourraient être fausses sur une vraie plaque trouée (largeur finie, plasticité près du trou,
        trou mal centré) ? Lesquelles touchent le recalage de Kirsch, et lesquelles l'identification par descente de gradient ?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # >>> ETUDIANT
    # mo.md(r"""
    # **Vos réponses** (cellule à modifier) :
    #
    # 13. ...
    # """)
    # <<< ETUDIANT
    # >>> SOLUTION
    mo.callout(
        mo.md(r"""
        **Éléments de réponse.**

        13. Le champ n'est pas uniforme : autour du trou, les déformations ne suivent pas $\varepsilon_{yy} = -\nu\,\varepsilon_{xx}$
            (concentration de contrainte, état de contrainte biaxial). Leur rapport moyen dépend de la géométrie et de la zone d'intérêt,
            pas seulement du matériau : avec le champ exact de Kirsch, il vaut 0,31 sur la zone d'intérêt de ce notebook, 0,33 sur une
            zone deux fois plus petite et 0,30 sur une zone deux fois plus grande, pour $\nu = 0{,}3$. Sur les images, le bruit et la
            régularisation près des bords le déplacent encore (on mesure 0,30 à 0,33 selon les réglages) : une valeur proche de 0,3 peut aussi
            sortir par hasard, sans que la méthode soit juste.
            L'identification, elle, exploite le champ complet avec un modèle qui contient la géométrie (le bord libre du trou).
        14. La descente converge en quelques itérations : le premier pas corrige surtout $\nu$, les suivants ajustent $E$, qui suit $\nu$
            (à effort donné, $E$ identifié baisse quand $\nu$ augmente). Le terme image de $J$ est un $\chi^2$ : sa courbure autour du minimum
            donne l'incertitude, $u(\nu) \approx \delta\nu / \sqrt{\partial^2 J/\partial s^2}$. Le bruit aplatit $J$ et fait bouger le minimum ;
            une contrainte plus faible réduit le signal. Avec la condition de bord libre, $\nu$ est déterminé à quelques centièmes près,
            bien mieux que par le rapport de deux petites déformations moyennes sur l'éprouvette lisse.
        15. La mesure va jusqu'au bord du trou (à 0,5 px près) : $\varepsilon_{xx}$ y monte vers $3S/E$
            (taches claires au-dessus et au-dessous du trou) et suit la courbe de Kirsch. Un maillage carré régulier devrait retirer tous
            les éléments qui touchent le trou : il laisserait une couronne non mesurée d'environ un élément de large, précisément là où
            la déformation est maximale ; réduire $h$ la rétrécirait sans l'annuler, au prix de beaucoup plus de bruit partout.
            L'énergie élastique $\tfrac12\{U\}^T\mathbb K\{U\}$ est nulle seulement pour un mouvement de corps rigide : forte,
            elle écrase toutes les déformations, donc fait monter $E$ (avec $\alpha = 300$ seul, on trouve $E \approx 234$ GPa et
            $\nu \approx 0{,}33$). L'écart à l'équilibre, lui, est nul pour **tout** champ élastique équilibré sans effort intérieur,
            donc pour le champ de Kirsch quel que soit $E$ : il ne filtre que ce qui n'est pas équilibré, c'est-à-dire le bruit.
            C'est une régularisation qui suppose seulement l'élasticité, pas la valeur des modules. La descente de gradient donne
            $E \approx 207$ GPa et $\nu \approx 0{,}30$, le recalage de Kirsch $E \approx 207$ GPa et $\nu \approx 0{,}29$.
        16. Oui : au plus près du bord (r ≈ 1,02 a), $\sigma_{\theta\theta}/S$ vaut environ 2,9 à $\theta = \pm 90°$, pour 2,85 selon Kirsch
            à cette distance (3 au bord exact), et environ $-0{,}9$ dans la direction de traction. L'écart à Kirsch est d'environ 0,06 $S$
            (écart-type) : grâce à l'écart à l'équilibre, le bruit des images, amplifié par la dérivation (une contrainte est une dérivée
            du déplacement), reste faible. Il faut comparer à **rayon fixé** : $\sigma_{\theta\theta}$ passe de 3 à 2,1 entre $r = a$ et $1{,}2\,a$,
            si bien que des points pris à des distances différentes (des pixels entre $a$ et $a + 6$ px, par exemple) paraîtraient très dispersés.
            Le déplacement mesuré est un champ éléments finis **continu**, défini partout avec ses dérivées exactes (celles des fonctions de forme) :
            on l'évalue où l'on veut, ici sur un cercle, et la loi de Hooke s'y applique directement, comme dans un calcul de structure.
        17. Largeur finie (le champ de Kirsch suppose une plaque infinie), plasticité locale (contrainte triple de $S$ au bord du trou),
            position et rayon du trou, conditions aux limites. Le recalage de Kirsch les subit toutes : il compare le champ mesuré à la formule.
            L'identification par descente de gradient n'utilise que l'élasticité (dans l'écart à l'équilibre), la géométrie réelle (le maillage
            et son bord libre) et l'effort : la largeur finie et les conditions aux limites ne la gênent pas, à condition de connaître l'effort
            transmis à la zone d'intérêt (ici calculé avec $S$ ; sur un vrai essai, on prendrait l'éprouvette entière et la force des mors).
            La plasticité locale, elle, invaliderait les deux. C'est l'esprit de la DIC « intégrée », de la méthode des champs virtuels
            et du recalage de modèle éléments finis (FEMU).
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ### Pour aller plus loin

    * F. Hild, S. Roux, « Comparison of local and global approaches to digital image correlation », *Experimental Mechanics*, 52, 2012.
    * M. Genet, C. T. Stoeck, C. von Deuster, L. C. Lee, S. Kozerke, « Equilibrated warping: Finite element image registration
      with finite strain equilibrium gap regularization », *Medical Image Analysis*, 50, 2018 (et la bibliothèque `dolfin_warp`,
      dont ce notebook est une version très simplifiée).
    * M. Genet, « Finite strain formulation of the discrete equilibrium gap principle: application to mechanically
      consistent regularization for large motion tracking », *Comptes Rendus. Mécanique*, 351, p. 429-458, 2023,
      [doi:10.5802/crmeca.228](https://doi.org/10.5802/crmeca.228).
    * M. A. Sutton, J.-J. Orteu, H. Schreier, *Image Correlation for Shape, Motion and Deformation Measurements*, Springer, 2009.
    * JCGM 100:2008, *Évaluation des données de mesure : guide pour l'expression de l'incertitude de mesure* (GUM).
    """)
    return


if __name__ == "__main__":
    app.run()
