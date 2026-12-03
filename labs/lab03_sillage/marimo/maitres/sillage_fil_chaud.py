# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "matplotlib",
#     "numpy",
#     "scipy",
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
    import numpy as np
    import matplotlib.pyplot as plt
    from scipy import signal as scipy_signal
    from scipy.optimize import curve_fit

    return curve_fit, io, mo, np, plt, scipy_signal


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Sillage d'un cylindre et anémométrie à fil chaud

    Cette séance porte sur l'étude expérimentale de l'écoulement en aval d'un cylindre circulaire,
    mesuré avec un **anémomètre à fil chaud** (CTA, *Constant Temperature Anemometer*) étalonné à l'aide d'un **tube de Pitot**.
    Les données proviennent d'une campagne réelle en soufflerie.

    /// admonition | Comment travailler dans ce notebook
    * Ce notebook tourne **entièrement dans votre navigateur** : rien à installer.
    * Les cellules marquées **TODO** sont à compléter. Cliquez sur « 💡 Indice » pour obtenir de l'aide ;
      des vérifications automatiques valident vos résultats au fur et à mesure.
    * Le notebook est *réactif* : quand vous modifiez une cellule et l'exécutez (`Ctrl/Cmd + Entrée`),
      toutes les cellules qui en dépendent sont ré-exécutées automatiquement.
    * Votre code est conservé dans le navigateur, mais pensez à **télécharger votre notebook**
      (enregistrez avec `Ctrl/Cmd + S`, puis menu ☰ en haut à droite → *Export…* → *Python* → *Export notebook source*) pour le rendre.
    ///

    ## 1. Introduction et objectifs

    ### 1.1 Écoulement autour d'un cylindre
    Lorsqu'un fluide s'écoule à vitesse uniforme $U_\infty$ autour d'un cylindre de diamètre $D$,
    le comportement de l'écoulement dépend principalement du **nombre de Reynolds** :
    $$Re = \frac{U_\infty D}{\nu}$$
    où $\nu$ est la viscosité cinématique du fluide ($\nu \approx 1{,}5 \times 10^{-5}\text{ m}^2/\text{s}$ pour l'air à $20^\circ\text{C}$).

    Dans notre expérience, le cylindre a un diamètre $D = 12\text{ mm}$ et deux vitesses d'écoulement sont testées :

    * $U_\infty = 10\text{ m/s} \implies Re \approx 8\,000$ ;
    * $U_\infty = 15\text{ m/s} \implies Re \approx 12\,000$.

    Dans ce régime sous-critique ($300 < Re < 1{,}5 \times 10^5$), la couche limite laminaire se décolle des flancs du cylindre
    et forme deux couches de cisaillement libres instables. Celles-ci s'enroulent alternativement pour donner naissance à
    l'**allée tourbillonnaire de Bénard-von Kármán**. Ce lâcher périodique de tourbillons induit des fluctuations de vitesse
    à une fréquence $f_s$ reliée à la vitesse et au diamètre par le **nombre de Strouhal** :
    $$St = \frac{f_s D}{U_\infty} \approx 0{,}20 \text{ à } 0{,}21$$

    Plus en aval ($x/D > 10$), les tourbillons diffusent et se mélangent : le **sillage turbulent** devient auto-similaire et se caractérise par

    * un **déficit de vitesse moyen** $\Delta u(x, y) = U_\infty - \overline{u}(x, y)$ dont le maximum décroît en $x^{-1/2}$ ;
    * un **élargissement du sillage**, dont la demi-largeur $b(x)$ croît en $x^{1/2}$.

    ### 1.2 Principe de l'anémométrie à fil chaud
    La sonde est un fil métallique très fin (tungstène ou platine, diamètre $\approx 5\,\mu\text{m}$, longueur $\approx 1$ à $2\text{ mm}$)
    chauffé par effet Joule. Un pont de Wheatstone asservi maintient le fil à température constante $T_w$.

    La puissance évacuée par convection forcée dépend de la vitesse du fluide $U$. La tension de sortie du pont $E$
    est reliée à la vitesse par la **loi de King** :
    $$E^2 = A + B \, U^n \iff U = \left( \frac{E^2 - A}{B} \right)^{1/n}$$
    Grâce à la très faible inertie thermique du fil et à l'asservissement, ce capteur a une grande bande passante :
    les signaux ont été acquis à $f_e = 20\,000\text{ Hz}$, ce qui permet de résoudre les fluctuations turbulentes
    et la fréquence de lâcher tourbillonnaire.

    ### 1.3 Objectifs et déroulé (2 h)
    1. **Étalonnage du fil chaud au tube de Pitot** (~40 min) : convertir les mesures de pression différentielle $\Delta P$
       en vitesse (Bernoulli), ajuster les constantes $(A, B, n)$ de la loi de King et l'inverser (TODO 1 à 4).
    2. **Profils de déficit de vitesse** (~35 min) : tracer les profils transverses de vitesse moyenne $\overline{u}(y)$
       à trois distances en aval ($x = 130, 280, 520\text{ mm}$) et les comparer au modèle de **Blevins** (TODO 5).
    3. **Analyse spectrale et nombre de Strouhal** (~30 min) : identifier la fréquence dominante des fluctuations de vitesse
       par densité spectrale de puissance (méthode de Welch) et en déduire $St$ (TODO 6 et 7).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Chargement des données

    Toutes les données du TP sont regroupées dans une archive NumPy `wake_compact_data.npz` :

    * les points d'étalonnage (pression $\Delta P$, tension $E$) ;
    * pour chaque vitesse (10 et 15 m/s) et chaque position $x$ : la vitesse moyenne et l'écart-type en 51 points
      $y \in [0, 100]\text{ mm}$, et un extrait de $2{,}5\text{ s}$ du signal de vitesse $u(t)$ en chaque point.

    *(Cette cellule est fournie, il n'y a rien à modifier.)*
    """)
    return


@app.cell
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

    with np.load(io.BytesIO(await lire_octets(mo.notebook_location() / "public" / "wake_compact_data.npz"))) as _npz:
        wake_db = {_cle: _npz[_cle] for _cle in _npz.files}

    y_coords = wake_db["y_coords_mm"]  # 51 points de 0 à 100 mm, par pas de 2 mm
    d_cyl_mm = 12.0  # diamètre du cylindre (mm)
    fs = int(wake_db["fs"])  # fréquence d'échantillonnage des signaux u(t) fournis (Hz)

    mo.md(
        f"Données chargées : {len(wake_db['delta_p_measured'])} points d'étalonnage, "
        f"{len(y_coords)} positions $y$ par profil, signaux $u(t)$ de {wake_db['u_sample_10_130'].shape[0]} échantillons "
        f"à $f_e = {fs}$ Hz (décimés d'un facteur {int(wake_db['decimation_factor'])} depuis {int(wake_db['fs_orig'])} Hz)."
    )
    return d_cyl_mm, fs, wake_db, y_coords


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 2. Étalonnage du fil chaud au tube de Pitot

    Un tube de Pitot-Prandtl mesure la différence entre la **pression totale** $P_{\text{tot}}$ (au point d'arrêt)
    et la **pression statique** $P_{\text{stat}}$ (prises latérales). D'après le théorème de Bernoulli, pour un écoulement incompressible :
    $$\Delta P = P_{\text{tot}} - P_{\text{stat}} = \frac{1}{2} \rho U^2$$

    Le capteur de pression différentielle fournit donc directement $\Delta P$ (en pascals). Pour 12 vitesses de soufflerie,
    on a enregistré simultanément $\Delta P$ et la tension moyenne $E$ du fil chaud (ainsi que son écart-type).

    ### TODO 1 : de la pression à la vitesse

    1. Calculez la masse volumique de l'air `rho_air` (kg/m³) par la loi des gaz parfaits :
       $$\rho = \frac{P_{\text{atm}}}{R_{\text{spec}} \, (T + 273{,}15)} \quad \text{avec } R_{\text{spec}} = 287{,}058\text{ J/(kg·K)}$$
       à partir des curseurs ci-dessous (`t_ambient.value` en °C, `p_atm.value` en hPa).
    2. Inversez la loi de Bernoulli pour obtenir la vitesse de référence `u_pitot` (m/s) à partir de `delta_p_measured` :
       $$U_{\text{Pitot}} = \sqrt{\frac{2 \Delta P}{\rho}}$$
    """)
    return


@app.cell
def _(mo):
    t_ambient = mo.ui.slider(
        15.0, 30.0, value=20.0, step=0.5, label="Température ambiante T (°C)", show_value=True
    )
    p_atm = mo.ui.slider(
        950.0, 1050.0, value=1013.25, step=0.25, label="Pression atmosphérique Patm (hPa)", show_value=True
    )
    mo.hstack([t_ambient, p_atm], justify="start", gap=2)
    return p_atm, t_ambient


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice 1": mo.md(
                r"""
                Attention aux unités : $P_{\text{atm}}$ doit être en **pascals** ($1\text{ hPa} = 100\text{ Pa}$)
                et $T$ en **kelvins**. Vous devez trouver $\rho \approx 1{,}2\text{ kg/m}^3$.
                """
            ),
            "💡 Indice 2": mo.md(
                r"""
                `delta_p_measured` est un tableau NumPy : `np.sqrt(...)` s'applique élément par élément
                et renvoie un tableau de 12 vitesses.
                """
            ),
        }
    )
    return


@app.cell
def _(np, p_atm, t_ambient, wake_db):
    delta_p_measured = wake_db["delta_p_measured"]  # pression dynamique mesurée (Pa)
    e_mean_measured = wake_db["e_mean_measured"]  # tension moyenne du fil chaud (V)
    e_std_measured = wake_db["e_std_measured"]  # écart-type de la tension (V)
    r_spec = 287.058  # constante spécifique de l'air sec (J/(kg.K))

    # >>> ETUDIANT
    # # TODO 1 : remplacer None par les bonnes expressions
    # rho_air = None
    # u_pitot = None
    # <<< ETUDIANT
    # >>> SOLUTION
    rho_air = (p_atm.value * 100.0) / (r_spec * (t_ambient.value + 273.15))
    u_pitot = np.sqrt(2.0 * delta_p_measured / rho_air)
    # <<< SOLUTION
    return delta_p_measured, e_mean_measured, e_std_measured, rho_air, u_pitot


@app.cell(hide_code=True)
def _(mo, np, rho_air, u_pitot):
    def _verifier():
        if rho_air is None or u_pitot is None:
            return mo.callout(mo.md("**TODO 1** pas encore complété."), kind="warn")
        if not 1.05 < float(rho_air) < 1.35:
            return mo.callout(
                mo.md(f"❌ $\\rho = {float(rho_air):.4g}$ kg/m³ : vérifiez les unités (hPa → Pa, °C → K)."),
                kind="danger",
            )
        _u = np.asarray(u_pitot, dtype=float)
        if _u.shape != (12,) or not (4.5 < _u[0] < 5.6 and 23.0 < _u[-1] < 27.0):
            return mo.callout(
                mo.md("❌ `u_pitot` doit contenir 12 vitesses, d'environ 5 m/s à 25 m/s. Vérifiez la formule de Bernoulli."),
                kind="danger",
            )
        return mo.callout(
            mo.md(
                f"✅ $\\rho = {float(rho_air):.4f}$ kg/m³ ; vitesses Pitot de {_u[0]:.2f} à {_u[-1]:.2f} m/s."
            ),
            kind="success",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 2 : modèle de la loi de King

    Complétez la fonction `king_model(u, a, b, n)` qui renvoie la tension $E$ prédite par la loi de King :
    $$E = \sqrt{A + B \, U^n}$$
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice": mo.md(
                r"""
                Pendant l'ajustement, `curve_fit` essaie des valeurs de $(A, B, n)$ qui peuvent rendre $A + B U^n$ négatif :
                protégez la racine avec `np.maximum(..., 0.0)`.
                """
            )
        }
    )
    return


@app.cell
def _(np):
    def king_model(u, a, b, n):
        """Tension du fil chaud (V) en fonction de la vitesse u (m/s), loi de King."""
        # >>> ETUDIANT
        # # TODO 2 : remplacer None par la loi de King
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        return np.sqrt(np.maximum(a + b * u**n, 0.0))
        # <<< SOLUTION

    return (king_model,)


@app.cell(hide_code=True)
def _(king_model, mo, np):
    def _verifier():
        _u = np.array([5.0, 10.0, 20.0])
        try:
            _e = king_model(_u, 3.0, 4.0, 0.5)
        except Exception as _err:
            return mo.callout(mo.md(f"❌ `king_model` a levé une erreur : `{_err!r}`"), kind="danger")
        if _e is None:
            return mo.callout(mo.md("**TODO 2** pas encore complété."), kind="warn")
        _attendu = np.sqrt(3.0 + 4.0 * _u**0.5)
        if np.shape(_e) == _u.shape and np.allclose(_e, _attendu):
            return mo.callout(mo.md("✅ `king_model` est correct."), kind="success")
        return mo.callout(
            mo.md(f"❌ Pour $A=3$, $B=4$, $n=0{{,}}5$ et $U = 5, 10, 20$ m/s, attendu {np.round(_attendu, 3)}, obtenu {_e}."),
            kind="danger",
        )

    _verifier()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 3 : ajustement des constantes $(A, B, n)$

    Ajustez la loi de King sur les points `(u_pitot, e_mean_measured)` avec
    [`curve_fit`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.curve_fit.html)
    en laissant les trois paramètres libres. Le menu permet ensuite de comparer avec un exposant $n$ imposé.
    """)
    return


@app.cell
def _(mo):
    fit_exponent = mo.ui.dropdown(
        options={
            "Libre (A, B et n ajustés)": "libre",
            "n = 0,45 imposé (valeur empirique usuelle)": 0.45,
            "n = 0,5737 imposé (étalonnage du constructeur)": 0.5737,
        },
        value="Libre (A, B et n ajustés)",
        label="Exposant n de la loi de King",
    )
    fit_exponent
    return (fit_exponent,)


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice": mo.md(
                r"""
                `popt, pcov = curve_fit(f, x, y, p0=[...])` ajuste les paramètres de `f(x, *params)` sur les points `(x, y)`.
                `popt` contient les paramètres optimaux, dans l'ordre des arguments de `f`.
                Une estimation initiale raisonnable est `p0=[3.2, 3.8, 0.57]`.
                """
            )
        }
    )
    return


@app.cell
def _(curve_fit, e_mean_measured, fit_exponent, king_model, mo, np, u_pitot):
    mo.stop(
        u_pitot is None or king_model(np.array([10.0]), 3.2, 3.8, 0.57) is None,
        mo.callout(mo.md("Complétez d'abord les **TODO 1** et **2**."), kind="warn"),
    )

    if fit_exponent.value == "libre":
        # >>> ETUDIANT
        # # TODO 3 : ajuster A, B et n (remplacer None)
        # popt_king = None
        # <<< ETUDIANT
        # >>> SOLUTION
        popt_king, _pcov = curve_fit(king_model, u_pitot, e_mean_measured, p0=[3.2, 3.8, 0.57])
        # <<< SOLUTION
    else:
        # Exposant imposé : on n'ajuste que A et B
        _n = fit_exponent.value
        _popt, _pcov = curve_fit(lambda u, a, b: king_model(u, a, b, _n), u_pitot, e_mean_measured, p0=[3.2, 3.8])
        popt_king = (_popt[0], _popt[1], _n)

    mo.stop(popt_king is None, mo.callout(mo.md("Complétez le **TODO 3**."), kind="warn"))
    a_king, b_king, n_king = (float(_v) for _v in popt_king)
    mo.md(f"Constantes ajustées : $A = {a_king:.4f}$, $B = {b_king:.4f}$, $n = {n_king:.4f}$.")
    return a_king, b_king, n_king


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 4 : inversion de la loi de King

    Lors des mesures dans le sillage, on mesure $E$ et on cherche $U$. Complétez la fonction `voltage_to_velocity(e, a, b, n)` :
    $$U(E) = \left( \frac{E^2 - A}{B} \right)^{1/n}$$
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice": mo.md(
                r"""
                Si $E^2 < A$ (bruit, vitesse quasi nulle), la puissance $1/n$ d'un nombre négatif donne `nan` :
                utilisez `np.maximum((e**2 - a) / b, 0.0)` avant d'élever à la puissance `1.0 / n`.
                """
            )
        }
    )
    return


@app.cell
def _(np):
    def voltage_to_velocity(e, a, b, n):
        """Vitesse (m/s) à partir de la tension e (V) du fil chaud, loi de King inversée."""
        # >>> ETUDIANT
        # # TODO 4 : remplacer None par la loi de King inversée
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        return np.maximum((e**2 - a) / b, 0.0) ** (1.0 / n)
        # <<< SOLUTION

    return (voltage_to_velocity,)


@app.cell(hide_code=True)
def _(mo, np, voltage_to_velocity):
    def _verifier():
        _u = np.array([5.0, 10.0, 20.0])
        _e = np.sqrt(3.17 + 3.83 * _u**0.57)
        try:
            _res = voltage_to_velocity(_e, 3.17, 3.83, 0.57)
        except Exception as _err:
            return mo.callout(mo.md(f"❌ `voltage_to_velocity` a levé une erreur : `{_err!r}`"), kind="danger")
        if _res is None:
            return mo.callout(mo.md("**TODO 4** pas encore complété."), kind="warn")
        if np.shape(_res) == _u.shape and np.allclose(_res, _u):
            return mo.callout(mo.md("✅ `voltage_to_velocity` inverse bien la loi de King."), kind="success")
        return mo.callout(
            mo.md(f"❌ Les tensions correspondant à $U = 5, 10, 20$ m/s redonnent {np.round(_res, 3)} m/s."),
            kind="danger",
        )

    _verifier()
    return


@app.cell
def _(
    a_king,
    b_king,
    delta_p_measured,
    e_mean_measured,
    e_std_measured,
    king_model,
    mo,
    n_king,
    np,
    plt,
    rho_air,
    u_pitot,
    voltage_to_velocity,
):
    _u_fil = voltage_to_velocity(e_mean_measured, a_king, b_king, n_king)
    mo.stop(_u_fil is None, mo.callout(mo.md("Complétez le **TODO 4** pour afficher la courbe d'étalonnage."), kind="warn"))
    _residus = _u_fil - u_pitot

    _u_dense = np.linspace(3.0, 27.0, 200)
    fig_calib, (_ax_p, _ax_cal, _ax_res) = plt.subplots(1, 3, figsize=(15, 4.5))

    # 1. Pression dynamique mesurée en fonction de la vitesse déduite (Bernoulli)
    _ax_p.plot(u_pitot, delta_p_measured, "s-", color="#1f77b4", label=r"$\Delta P = \frac{1}{2}\rho U^2$")
    _ax_p.set_title("1. Pression Pitot (Bernoulli)", fontsize=11, fontweight="bold")
    _ax_p.set_xlabel(r"Vitesse déduite $U_{\mathrm{Pitot}}$ (m/s)")
    _ax_p.set_ylabel(r"Pression dynamique $\Delta P$ (Pa)")
    _ax_p.grid(True, alpha=0.3)
    _ax_p.legend()

    # 2. Étalonnage E = f(U) et loi de King ajustée
    _ax_cal.errorbar(
        u_pitot, e_mean_measured, yerr=3.0 * e_std_measured,
        fmt="o", color="#d62728", ecolor="gray", capsize=3, label=r"Mesures ($E \pm 3\sigma$)",
    )
    _ax_cal.plot(
        _u_dense, king_model(_u_dense, a_king, b_king, n_king), "-", color="#2ca02c", linewidth=2,
        label=f"Loi de King :\n$E = \\sqrt{{{a_king:.3f} + {b_king:.3f}\\,U^{{{n_king:.3f}}}}}$",
    )
    _ax_cal.set_title("2. Étalonnage du fil chaud (loi de King)", fontsize=11, fontweight="bold")
    _ax_cal.set_xlabel(r"Vitesse $U_{\mathrm{Pitot}}$ (m/s)")
    _ax_cal.set_ylabel("Tension du fil chaud $E$ (V)")
    _ax_cal.grid(True, alpha=0.3)
    _ax_cal.legend(loc="lower right", fontsize=9)

    # 3. Résidus sur la vitesse
    _ax_res.axhline(0, color="black", linestyle="--", alpha=0.5)
    _ax_res.stem(u_pitot, _residus, linefmt="k-", markerfmt="bo", basefmt="k-")
    _ax_res.set_title("3. Résidus sur la vitesse", fontsize=11, fontweight="bold")
    _ax_res.set_xlabel(r"Vitesse $U_{\mathrm{Pitot}}$ (m/s)")
    _ax_res.set_ylabel(r"$U_{\mathrm{fil}} - U_{\mathrm{Pitot}}$ (m/s)")
    _ax_res.grid(True, alpha=0.3)
    fig_calib.tight_layout()

    mo.vstack(
        [
            fig_calib,
            mo.md(
                f"""
                **Bilan de l'étalonnage :**

                * masse volumique de l'air : $\\rho = {rho_air:.4f}$ kg/m³ ;
                * loi de King : $A = {a_king:.4f}$, $B = {b_king:.4f}$, $n = {n_king:.4f}$
                  (étalonnage du constructeur : $A = 3{{,}}1727$, $B = 3{{,}}8305$, $n = 0{{,}}5737$) ;
                * loi inverse : $U(E) = \\left( \\dfrac{{E^2 - {a_king:.4f}}}{{{b_king:.4f}}} \\right)^{{1/{n_king:.4f}}}$ ;
                * écart moyen absolu sur la vitesse : $\\langle |U_{{\\mathrm{{fil}}}} - U_{{\\mathrm{{Pitot}}}}| \\rangle = {np.mean(np.abs(_residus)):.3f}$ m/s.
                """
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    1. Comparez les trois choix d'exposant $n$ : lequel donne les plus petits résidus ? Pourquoi un exposant libre est-il préférable ici ?
    2. Les barres d'erreur ($\pm 3\sigma$) sont plus grandes vers 9–11 m/s. Est-ce une erreur de mesure du capteur ?
    3. Comment évolue la sensibilité $\mathrm{d}E/\mathrm{d}U$ avec la vitesse ? Quelle conséquence sur la précision aux grandes vitesses ?
    4. Faites varier la température et la pression : quel est l'effet d'une erreur de $5^\circ\text{C}$ sur $U_{\text{Pitot}}$ ?
    """)
    return


@app.cell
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

        1. L'exposant libre minimise les résidus : la loi de King n'est qu'un modèle approché de la convection autour du fil
           et l'exposant réel dépend de la sonde et de la gamme de vitesses (comparer la valeur obtenue à celle du constructeur, $n = 0{,}5737$).
        2. Pas seulement : l'écart-type de $E$ traduit surtout les **fluctuations de vitesse** de l'écoulement
           (turbulence résiduelle, instationnarité de la soufflerie), que le fil chaud résout, plus que le bruit propre du capteur.
        3. $E(U)$ est concave : la sensibilité $\mathrm{d}E/\mathrm{d}U$ diminue quand $U$ augmente. Une même incertitude sur $E$
           donne donc une incertitude plus grande sur $U$ aux grandes vitesses.
        4. $U_{\text{Pitot}} \propto \rho^{-1/2} \propto \sqrt{T}$ : $5\text{ K}$ sur $293\text{ K}$ font environ $1{,}7\,\%$ sur $\rho$,
           soit environ $0{,}85\,\%$ sur $U$.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 3. Profils de déficit de vitesse et modèle de Blevins

    Le fil chaud a été déplacé le long d'une ligne verticale de 51 points espacés de $2\text{ mm}$ ($y$ de $0$ à $100\text{ mm}$,
    le cylindre étant à mi-hauteur), pour deux vitesses de veine (10 et 15 m/s) et trois distances en aval du cylindre :

    * $x_1 = 130\text{ mm} \implies x/D \approx 10{,}8$ ;
    * $x_2 = 280\text{ mm} \implies x/D \approx 23{,}3$ ;
    * $x_3 = 520\text{ mm} \implies x/D \approx 43{,}3$.

    *Les vitesses fournies ont été converties à partir de la tension du fil avec l'étalonnage du constructeur.*

    ### Modèle de sillage de Blevins
    D'après R. D. Blevins (*Applied Fluid Dynamics Handbook*), le profil auto-similaire du sillage turbulent derrière un cylindre
    de diamètre $D$ et de coefficient de traînée $C_D$ s'écrit :
    $$\frac{u(x, y)}{U_\infty} = 1 - 1{,}02 \left( \frac{C_D D}{6D + x} \right)^{1/2} \exp\left[ - \frac{(y - y_0)^2}{0{,}0767 \, C_D D \, (6D + x)} \right]$$

    soit pour le **déficit de vitesse normalisé** :
    $$\frac{\Delta u}{U_\infty} = \frac{U_\infty - u(x, y)}{U_\infty} = 1{,}02 \left( \frac{C_D D}{6D + x} \right)^{1/2} \exp\left[ - \frac{(y - y_0)^2}{0{,}0767 \, C_D D \, (6D + x)} \right]$$

    Le déficit maximal décroît comme $(6D + x)^{-1/2}$ et la largeur du sillage croît comme $(6D + x)^{1/2}$.

    ### TODO 5 : déficits expérimental et théorique

    1. `deficit_experimental(u_moy, u_inf)` : déficit normalisé $(U_\infty - \overline{u}) / U_\infty$ à partir du profil mesuré.
    2. `deficit_blevins(y, x, cd, y0, d)` : déficit normalisé de Blevins (toutes les longueurs en mm).

    Ajustez ensuite les curseurs $C_D$ et $y_0$ pour faire coïncider théorie et expérience.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice": mo.md(
                r"""
                Écrivez le modèle en deux morceaux : une **amplitude** `1.02 * np.sqrt(cd * d / (6 * d + x))`
                et une **gaussienne** `np.exp(-(y - y0)**2 / (0.0767 * cd * d * (6 * d + x)))`.
                """
            )
        }
    )
    return


@app.cell
def _(np):
    def deficit_experimental(u_moy, u_inf):
        """Déficit de vitesse normalisé (U_inf - u) / U_inf."""
        # >>> ETUDIANT
        # # TODO 5.1 : remplacer None
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        return (u_inf - u_moy) / u_inf
        # <<< SOLUTION

    def deficit_blevins(y, x, cd, y0, d):
        """Déficit de vitesse normalisé du modèle de Blevins (y, x, y0, d en mm)."""
        # >>> ETUDIANT
        # # TODO 5.2 : remplacer None
        # return None
        # <<< ETUDIANT
        # >>> SOLUTION
        _amplitude = 1.02 * np.sqrt(cd * d / (6.0 * d + x))
        _largeur = 0.0767 * cd * d * (6.0 * d + x)
        return _amplitude * np.exp(-((y - y0) ** 2) / _largeur)
        # <<< SOLUTION

    return deficit_blevins, deficit_experimental


@app.cell(hide_code=True)
def _(deficit_blevins, deficit_experimental, mo, np):
    def _verifier():
        _messages = []
        try:
            _exp = deficit_experimental(np.array([8.0, 10.0]), 10.0)
            _bl = deficit_blevins(np.array([52.0, 60.0, 40.0]), np.array([130.0, 130.0, 520.0]),
                                  np.array([1.0, 1.0, 1.2]), np.array([52.0, 52.0, 50.0]), 12.0)
        except Exception as _err:
            return mo.callout(mo.md(f"❌ Erreur dans le TODO 5 : `{_err!r}`"), kind="danger")
        if _exp is None or _bl is None:
            return mo.callout(mo.md("**TODO 5** pas encore complété."), kind="warn")
        if not np.allclose(_exp, [0.2, 0.0]):
            _messages.append(f"❌ `deficit_experimental([8, 10], 10)` devrait valoir [0.2, 0], obtenu {_exp}.")
        _attendu = np.array([0.248608, 0.176204, 0.136521])
        if not np.allclose(_bl, _attendu, rtol=1e-4):
            _messages.append(f"❌ `deficit_blevins` : attendu {_attendu} sur les cas tests, obtenu {np.round(_bl, 6)}.")
        if _messages:
            return mo.callout(mo.md("\n\n".join(_messages)), kind="danger")
        return mo.callout(mo.md("✅ Les deux fonctions de déficit sont correctes."), kind="success")

    _verifier()
    return


@app.cell
def _(mo):
    vel_choice = mo.ui.radio(options=["10", "15"], value="10", label="Vitesse nominale (m/s)")
    cd_slider = mo.ui.slider(0.8, 1.4, value=1.05, step=0.05, label="Coefficient de traînée C_D", show_value=True)
    y0_slider = mo.ui.slider(45.0, 58.0, value=52.0, step=0.5, label="Centre du sillage y0 (mm)", show_value=True)
    view_mode = mo.ui.radio(
        options={"Superposition des 3 positions x": "toutes", "Une seule position x": "une"},
        value="Superposition des 3 positions x",
        label="Affichage",
    )
    pos_choice = mo.ui.dropdown(options=["130", "280", "520"], value="130", label="Position x (mm) si une seule")
    mo.vstack(
        [
            mo.hstack([vel_choice, cd_slider, y0_slider], justify="start", gap=2),
            mo.hstack([view_mode, pos_choice], justify="start", gap=2),
        ]
    )
    return cd_slider, pos_choice, vel_choice, view_mode, y0_slider


@app.cell
def _(
    cd_slider,
    d_cyl_mm,
    deficit_blevins,
    deficit_experimental,
    mo,
    np,
    plt,
    pos_choice,
    vel_choice,
    view_mode,
    wake_db,
    y0_slider,
    y_coords,
):
    mo.stop(
        deficit_experimental(np.ones(2), 1.0) is None or deficit_blevins(y_coords, 130.0, 1.0, 52.0, d_cyl_mm) is None,
        mo.callout(mo.md("Complétez le **TODO 5** pour afficher les profils."), kind="warn"),
    )
    _v = vel_choice.value
    _positions = [130, 280, 520] if view_mode.value == "toutes" else [int(pos_choice.value)]
    _couleurs = {130: "#1f77b4", 280: "#ff7f0e", 520: "#2ca02c"}

    fig_wake, (_ax_u, _ax_def, _ax_turb) = plt.subplots(1, 3, figsize=(16, 5))
    for _x in _positions:
        _c = _couleurs[_x]
        _u_moy = wake_db[f"mean_u_{_v}_{_x}"]
        _u_std = wake_db[f"std_u_{_v}_{_x}"]
        # Vitesse non perturbée estimée sur les bords du profil (hors sillage)
        _u_inf = np.mean(np.concatenate([_u_moy[:4], _u_moy[-4:]]))
        _def_exp = deficit_experimental(_u_moy, _u_inf)
        _def_bl = deficit_blevins(y_coords, _x, cd_slider.value, y0_slider.value, d_cyl_mm)

        _ax_u.plot(_u_moy, y_coords, "o-", color=_c, markersize=3, label=f"Exp. x={_x} mm (x/D={_x / d_cyl_mm:.1f})")
        _ax_u.plot(_u_inf * (1.0 - _def_bl), y_coords, "--", color=_c, linewidth=1.8, label=f"Blevins x={_x} mm")
        _ax_def.plot(_def_exp, y_coords, "o-", color=_c, markersize=3, label=f"Exp. x={_x} mm")
        _ax_def.plot(_def_bl, y_coords, "--", color=_c, linewidth=1.8, label=f"Blevins x={_x} mm")
        _ax_turb.plot(100.0 * _u_std / _u_inf, y_coords, "o-", color=_c, markersize=3, label=f"x={_x} mm")

    _ax_u.set_title(r"Vitesse moyenne $\overline{u}(y)$", fontsize=11, fontweight="bold")
    _ax_u.set_xlabel("Vitesse (m/s)")
    _ax_def.set_title(r"Déficit normalisé $\Delta u / U_\infty$", fontsize=11, fontweight="bold")
    _ax_def.set_xlabel(r"$(U_\infty - \overline{u}) / U_\infty$")
    _ax_turb.set_title(r"Intensité de turbulence $u'_{\mathrm{rms}} / U_\infty$", fontsize=11, fontweight="bold")
    _ax_turb.set_xlabel("Intensité de turbulence (%)")
    for _ax, _loc in ((_ax_u, "lower left"), (_ax_def, "upper right"), (_ax_turb, "lower right")):
        _ax.set_ylabel("Position verticale $y$ (mm)")
        _ax.grid(True, alpha=0.3)
        _ax.legend(fontsize=8, loc=_loc)
    fig_wake.tight_layout()
    fig_wake
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    1. Comment évoluent l'amplitude et la largeur du déficit de vitesse entre $x = 130$ et $x = 520\text{ mm}$ ? Le modèle de Blevins le reproduit-il ?
    2. Quelle valeur de $C_D$ donne le meilleur accord ? Est-elle cohérente avec la valeur attendue pour un cylindre à ces nombres de Reynolds ?
    3. Pourquoi l'intensité de turbulence présente-t-elle deux maxima de part et d'autre de l'axe, très nets à $x = 130\text{ mm}$ ?
    """)
    return


@app.cell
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

        1. En s'éloignant du cylindre, le mélange turbulent transfère de la quantité de mouvement vers l'axe et comble le déficit :
           à 10 m/s, le maximum passe d'environ 25 % à 15 %, tandis que la largeur du profil augmente en $\sqrt{x}$.
           Le modèle de Blevins reproduit ces deux tendances, l'accord étant meilleur loin du cylindre (sillage auto-similaire).
        2. La valeur ajustée est à comparer au $C_D \approx 1{,}0$ à $1{,}2$ attendu en régime sous-critique ($10^4 < Re < 10^5$) ;
           l'ajustement est plus fiable loin du cylindre, là où le modèle auto-similaire s'applique.
        3. Les maxima se trouvent dans les deux couches de cisaillement, où le gradient $\partial \overline{u} / \partial y$ est maximal :
           c'est là que la production d'énergie cinétique turbulente $-\overline{u'v'}\,\partial \overline{u}/\partial y$ est la plus forte.
           Plus en aval, le mélange homogénéise le sillage et les deux pics fusionnent.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


@app.cell(hide_code=True)
def _(mo, fs):
    mo.md(rf"""
    ---
    ## 4. Analyse spectrale et nombre de Strouhal

    Les signaux de vitesse fournis ont été décimés à $f_e = {fs}\text{{ Hz}}$ (avec filtrage anti-repliement) :
    la fréquence de Nyquist ($f_e/2 = {fs // 2}\text{{ Hz}}$) reste bien au-dessus de la fréquence de lâcher attendue,
    de l'ordre de $St \, U_\infty / D \approx 180\text{{ Hz}}$ à 10 m/s.

    Pour un cylindre circulaire, la corrélation empirique de Fey *et al.* (1998) donne, dans ce domaine de Reynolds :
    $$St \approx 0{{,}}212 \left( 1 - \frac{{21{{,}}2}}{{Re}} \right) \approx 0{{,}}21$$

    ### TODO 6 : densité spectrale et fréquence dominante

    Complétez la fonction `frequence_dominante(u, fs, nperseg)` :

    1. calculer la fluctuation $u'(t) = u(t) - \overline{{u}}$ ;
    2. calculer sa densité spectrale de puissance (DSP) par la méthode de Welch :
       `scipy_signal.welch(u_prime, fs=fs, window="hann", nperseg=nperseg)` ;
    3. trouver la fréquence `f_pic` du maximum de la DSP dans la bande $[40, 450]\text{{ Hz}}$.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            "💡 Indice 1": mo.md(
                r"""
                `freqs, psd = scipy_signal.welch(...)` renvoie les fréquences et la DSP correspondante.
                La résolution en fréquence vaut $f_e / N_{\text{perseg}}$ : plus `nperseg` est grand, plus la résolution est fine,
                mais moins on moyenne de segments (DSP plus bruitée).
                """
            ),
            "💡 Indice 2": mo.md(
                r"""
                Construisez un masque booléen `bande = (freqs >= f_min) & (freqs <= f_max)`,
                puis `freqs[bande][np.argmax(psd[bande])]`.
                """
            ),
        }
    )
    return


@app.cell
def _(np, scipy_signal):
    def frequence_dominante(u, fs, nperseg, f_min=40.0, f_max=450.0):
        """DSP de Welch des fluctuations de u et fréquence de son maximum dans [f_min, f_max].
        Renvoie (freqs, psd, f_pic)."""
        # >>> ETUDIANT
        # # TODO 6 : remplacer None
        # freqs, psd, f_pic = None, None, None
        # <<< ETUDIANT
        # >>> SOLUTION
        _u_prime = u - np.mean(u)
        freqs, psd = scipy_signal.welch(_u_prime, fs=fs, window="hann", nperseg=nperseg)
        _bande = (freqs >= f_min) & (freqs <= f_max)
        f_pic = freqs[_bande][np.argmax(psd[_bande])]
        # <<< SOLUTION
        return freqs, psd, f_pic

    return (frequence_dominante,)


@app.cell(hide_code=True)
def _(frequence_dominante, mo, np):
    def _verifier():
        # Signal test : 3 m/s + sinusoïde à 123 Hz + bruit
        _fs = 2500
        _t = np.arange(6250) / _fs
        _u = 3.0 + 0.5 * np.sin(2 * np.pi * 123.0 * _t) + 0.2 * np.random.default_rng(0).standard_normal(_t.size)
        try:
            _f, _p, _fpic = frequence_dominante(_u, _fs, 512)
        except Exception as _err:
            return mo.callout(mo.md(f"❌ `frequence_dominante` a levé une erreur : `{_err!r}`"), kind="danger")
        if _fpic is None or _f is None or _p is None:
            return mo.callout(mo.md("**TODO 6** pas encore complété."), kind="warn")
        if abs(float(_fpic) - 123.0) <= _fs / 512:
            return mo.callout(
                mo.md(f"✅ Sur un signal test sinusoïdal à 123 Hz, le pic est trouvé à {float(_fpic):.1f} Hz."), kind="success"
            )
        return mo.callout(
            mo.md(f"❌ Sur un signal test sinusoïdal à 123 Hz, le pic est trouvé à {float(_fpic):.1f} Hz."), kind="danger"
        )

    _verifier()
    return


@app.cell
def _(mo):
    spec_vel = mo.ui.radio(options=["10", "15"], value="10", label="Vitesse nominale (m/s)")
    spec_pos = mo.ui.radio(options=["130", "280", "520"], value="130", label="Distance aval x (mm)")
    nperseg_choice = mo.ui.dropdown(
        options={
            "256 (résolution 9,8 Hz)": 256,
            "512 (résolution 4,9 Hz)": 512,
            "1024 (résolution 2,4 Hz)": 1024,
            "2048 (résolution 1,2 Hz)": 2048,
        },
        value="512 (résolution 4,9 Hz)",
        label="Longueur des segments de Welch (nperseg)",
    )
    y_sensor_slider = mo.ui.slider(0, 100, value=44, step=2, label="Position verticale de la sonde y (mm)", show_value=True)
    mo.vstack([mo.hstack([spec_vel, spec_pos, nperseg_choice], justify="start", gap=2), y_sensor_slider])
    return nperseg_choice, spec_pos, spec_vel, y_sensor_slider


@app.cell
def _(
    frequence_dominante,
    fs,
    mo,
    np,
    nperseg_choice,
    plt,
    spec_pos,
    spec_vel,
    wake_db,
    y_sensor_slider,
):
    _y = y_sensor_slider.value
    _u = wake_db[f"u_sample_{spec_vel.value}_{spec_pos.value}"][:, _y // 2].astype(np.float64)
    freqs, psd, f_pic = frequence_dominante(_u, fs, nperseg_choice.value)
    mo.stop(f_pic is None, mo.callout(mo.md("Complétez le **TODO 6** pour afficher le spectre."), kind="warn"))
    f_pic = float(f_pic)

    fig_spec, (_ax_t, _ax_psd) = plt.subplots(1, 2, figsize=(15, 4.5))
    _n_zoom = int(0.06 * fs)  # zoom sur 60 ms
    _ax_t.plot(np.arange(_n_zoom) / fs * 1000.0, _u[:_n_zoom], color="#1f77b4", linewidth=1.2)
    _ax_t.axhline(np.mean(_u), color="red", linestyle="--", alpha=0.7, label=f"Moyenne = {np.mean(_u):.2f} m/s")
    _ax_t.set_title(f"Signal $u(t)$ à $y = {_y}$ mm (zoom sur 60 ms)", fontsize=11, fontweight="bold")
    _ax_t.set_xlabel("Temps (ms)")
    _ax_t.set_ylabel("Vitesse instantanée (m/s)")
    _ax_t.grid(True, alpha=0.3)
    _ax_t.legend(loc="upper right")

    _ax_psd.semilogy(freqs, psd, color="#2ca02c", linewidth=1.5, label="DSP (Welch)")
    _ax_psd.axvline(f_pic, color="red", linestyle="--", linewidth=1.5, label=f"Pic mesuré : {f_pic:.1f} Hz")
    _ax_psd.set_xlim(0, 600)
    _ax_psd.set_title(f"Densité spectrale de puissance à $y = {_y}$ mm", fontsize=11, fontweight="bold")
    _ax_psd.set_xlabel("Fréquence (Hz)")
    _ax_psd.set_ylabel(r"DSP (m$^2$/s$^2$/Hz)")
    _ax_psd.grid(True, alpha=0.3, which="both")
    _ax_psd.legend(loc="upper right")
    fig_spec.tight_layout()
    fig_spec
    return (f_pic,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TODO 7 : nombres de Reynolds et de Strouhal

    Avec la vitesse nominale `u_ref` (m/s), le diamètre `d_m` (m) et la viscosité `nu_air`, calculez
    $$Re = \frac{U_\infty D}{\nu} \qquad \text{et} \qquad St_{\text{exp}} = \frac{f_{\text{pic}} \, D}{U_\infty}$$
    """)
    return


@app.cell
def _(d_cyl_mm, f_pic, spec_vel):
    u_ref = float(spec_vel.value)  # vitesse nominale (m/s)
    d_m = d_cyl_mm / 1000.0  # diamètre (m)
    nu_air = 1.51e-5  # viscosité cinématique de l'air à 20 °C (m²/s)

    # >>> ETUDIANT
    # # TODO 7 : remplacer None
    # reynolds = None
    # strouhal_exp = None
    # <<< ETUDIANT
    # >>> SOLUTION
    reynolds = u_ref * d_m / nu_air
    strouhal_exp = f_pic * d_m / u_ref
    # <<< SOLUTION
    return d_m, reynolds, strouhal_exp, u_ref


@app.cell(hide_code=True)
def _(d_m, f_pic, mo, reynolds, strouhal_exp, u_ref):
    def _bilan():
        if reynolds is None or strouhal_exp is None:
            return mo.callout(mo.md("**TODO 7** pas encore complété."), kind="warn")
        _re_attendu = u_ref * d_m / 1.51e-5
        if abs(reynolds - _re_attendu) > 0.01 * _re_attendu:
            return mo.callout(mo.md(f"❌ $Re = {reynolds:.4g}$ : vérifiez les unités (D en mètres)."), kind="danger")
        if abs(strouhal_exp - f_pic * d_m / u_ref) > 1e-6:
            return mo.callout(mo.md(f"❌ $St = {strouhal_exp:.4g}$ : vérifiez la formule et les unités."), kind="danger")
        _st_th = 0.212 * (1.0 - 21.2 / reynolds)
        _f_th = _st_th * u_ref / d_m
        _ecart = abs(strouhal_exp - _st_th) / _st_th * 100.0
        return mo.callout(
            mo.md(
                f"""
                ✅ **Résultats de l'analyse spectrale :**

                * fréquence du pic : $f_{{\\mathrm{{pic}}}} = {f_pic:.1f}$ Hz ;
                * nombre de Reynolds : $Re = {reynolds:.0f}$ ;
                * nombre de Strouhal mesuré : $St_{{\\mathrm{{exp}}}} = {strouhal_exp:.3f}$ ;
                * nombre de Strouhal attendu (Fey *et al.*) : $St_{{\\mathrm{{th}}}} = {_st_th:.3f}$ (soit $f \\approx {_f_th:.1f}$ Hz) ;
                * écart relatif : ${_ecart:.1f}\\,\\%$.
                """
            ),
            kind="success",
        )

    _bilan()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Questions.**

    1. Déplacez la sonde de $y = 44\text{ mm}$ (couche de cisaillement) vers $y = 52\text{ mm}$ (axe du sillage), puis vers $y = 10\text{ mm}$ (hors du sillage). Comment évolue le pic ? Que voit-on sur l'axe ?
    2. Comparez les résultats à 10 et 15 m/s : le nombre de Strouhal dépend-il de la vitesse ?
    3. Que devient le pic à $x = 520\text{ mm}$ ? Pourquoi ?
    4. Quel est l'effet de `nperseg` sur la précision de $f_{\text{pic}}$ et sur l'allure du spectre ? Quelle est l'incertitude sur $St$ ?
    """)
    return


@app.cell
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

        1. Dans les couches de cisaillement ($y \approx 42$ à $46$ ou $56$ à $60\text{ mm}$), le pic à $f_s$ est intense et net.
           Sur l'axe, les tourbillons alternés du haut et du bas passent tour à tour : la composante à $f_s$ s'affaiblit
           au profit de l'harmonique $2 f_s$. Hors du sillage, les fluctuations sont faibles et le pic disparaît presque.
        2. La fréquence augmente proportionnellement à la vitesse, mais $St$ reste proche de 0,2 : c'est bien un nombre sans dimension
           caractéristique du lâcher tourbillonnaire, quasi indépendant de $Re$ dans ce régime.
        3. Loin en aval, les tourbillons se sont diffusés et mélangés : l'énergie est répartie sur une large bande de fréquences
           (turbulence développée) et le pic devient peu marqué.
        4. La résolution est $f_e/N_{\text{perseg}}$ : l'incertitude sur $f_{\text{pic}}$ est d'environ une demi-résolution
           (≈ 2,5 Hz pour 512 points, soit ≈ 1,5 % sur $St$). Un `nperseg` plus grand affine la résolution mais moyenne moins
           de segments : le spectre devient plus bruité. L'incertitude sur $U_\infty$ et $D$ s'ajoute à celle-ci.
        """),
        kind="success",
    )
    # <<< SOLUTION
    return


if __name__ == "__main__":
    app.run()
