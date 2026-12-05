"""Idée du résidu et de la tangente sur un exemple 1D, version interactive (Plotly), pour labs/lab02_dic/index.qmd.

Même exemple que fig_newton_1d.py : un signal 1D I_0 est translaté de u_vrai pour donner I_t, et on minimise
Pi(u) = 1/2 sum (I_0(X) - I_t(X + u))^2. Un curseur choisit l'itéré u_k ; on trace :
  - à gauche : l'énergie, sa droite tangente (pente R_k) et la parabole de Newton, dont le minimum donne u_{k+1} ;
  - à droite : le résidu R(u) = Pi'(u) et sa droite tangente (pente K_k), qui s'annule en u_{k+1}.
Le fichier produit est un fragment HTML (Plotly chargé depuis son CDN), inclus dans la page par {{< include >}}.
Usage : python3 fig_newton_1d_plotly.py newton_1d.html
"""
import sys

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLEU, ROUGE, GRIS, TXT = "#1f5fa8", "#c0392b", "#7f8c8d", "#2c3e50"

# --- exemple 1D (identique à fig_newton_1d.py) ---
rng = np.random.default_rng(3)
centres, amplitudes = rng.uniform(-5, 105, 40), rng.uniform(-1, 1, 40)


def I0(x):
    return np.sum(amplitudes[:, None] * np.exp(-((x[None, :] - centres[:, None]) / 3.0) ** 2), axis=0)


def dI0(x):
    g = np.exp(-((x[None, :] - centres[:, None]) / 3.0) ** 2)
    return np.sum(amplitudes[:, None] * g * (-2 * (x[None, :] - centres[:, None]) / 9.0), axis=0)


u_vrai = 1.5
X = np.arange(10.0, 90.0, 1.0)
It = lambda x: I0(x - u_vrai)
dIt = lambda x: dI0(x - u_vrai)
Pi = lambda u: 0.5 * np.sum((I0(X) - It(X + u)) ** 2)
R = lambda u: -np.sum((I0(X) - It(X + u)) * dIt(X + u))   # Pi'(u)
K = lambda u: np.sum(dIt(X + u) ** 2)                      # Pi''(u), Gauss-Newton

umin, umax = -0.5, 3.5
u = np.linspace(umin, umax, 161)
Pis, Rs = np.array([Pi(v) for v in u]), np.array([R(v) for v in u])
ymax1 = 1.15 * Pis.max()
ymax2 = 1.25 * np.abs(Rs).max()
valeurs_uk = np.round(np.arange(-0.4, 3.41, 0.1), 2)
uk0 = 0.3


def traces(uk):
    """Les traces qui dépendent de u_k (dans l'ordre où elles sont ajoutées à la figure)."""
    Pk, Rk, Kk = Pi(uk), R(uk), K(uk)
    uk1 = uk - Rk / Kk
    q = Pk + Rk * (u - uk) + 0.5 * Kk * (u - uk) ** 2
    q = np.where(q < ymax1, q, np.nan)
    d = np.array([-0.5, 0.5])
    t = Rk + Kk * (u - uk)
    t = np.where(np.abs(t) < ymax2, t, np.nan)
    return [
        # gauche
        dict(x=u, y=q),                                                     # parabole de Newton
        dict(x=uk + d, y=Pk + Rk * d),                                      # droite tangente (pente R_k)
        dict(x=[uk, uk + 0.4, uk + 0.4], y=[Pk, Pk, Pk + 0.4 * Rk]),        # triangle de pente
        dict(x=[uk], y=[Pk]),                                               # u_k
        dict(x=[uk1], y=[Pk + Rk * (uk1 - uk) + 0.5 * Kk * (uk1 - uk) ** 2]),  # minimum de la parabole
        # droite
        dict(x=u, y=t),                                                     # droite tangente (pente K_k)
        dict(x=[uk, uk + 0.4, uk + 0.4], y=[Rk, Rk, Rk + 0.4 * Kk]),        # triangle de pente
        dict(x=[uk], y=[Rk]),                                               # R_k
        dict(x=[uk1], y=[0.0]),                                             # u_{k+1}
    ], (Pk, Rk, Kk, uk1)


def titre(uk, Pk, Rk, Kk, uk1):
    return (f"uₖ = {uk:.2f}  →  Rₖ = Π′(uₖ) = {Rk:.2f},  Kₖ = Π″(uₖ) = {Kk:.2f},  "
            f"uₖ₊₁ = uₖ − Rₖ/Kₖ = {uk1:.2f}   (solution : {u_vrai})")


fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.1,
                    subplot_titles=("Énergie : sa pente en uₖ est le résidu Rₖ",
                                    "Résidu : sa pente en uₖ est la tangente Kₖ"))
fig.update_annotations(font=dict(size=13, color=TXT))
# traces fixes
fig.add_trace(go.Scatter(x=u, y=Pis, name="énergie Π(u)", line=dict(color=BLEU, width=3)), 1, 1)
fig.add_trace(go.Scatter(x=u, y=Rs, name="résidu R(u) = Π′(u)", line=dict(color=BLEU, width=3, dash="dot")), 1, 2)
# traces mobiles
dyn, valeurs = traces(uk0)
styles = [
    dict(name="parabole de Newton en uₖ", mode="lines", line=dict(color=ROUGE, width=2, dash="dash"), col=1),
    dict(name="droite tangente à Π (pente Rₖ)", mode="lines", line=dict(color=TXT, width=2), col=1),
    dict(name="triangle de pente", mode="lines", line=dict(color=TXT, width=1), showlegend=False, col=1),
    dict(name="uₖ", mode="markers", marker=dict(color=TXT, size=11), showlegend=False, col=1),
    dict(name="uₖ₊₁", mode="markers", marker=dict(color=ROUGE, size=11), showlegend=False, col=1),
    dict(name="droite tangente à R (pente Kₖ)", mode="lines", line=dict(color=ROUGE, width=2), col=2),
    dict(name="triangle de pente", mode="lines", line=dict(color=ROUGE, width=1), showlegend=False, col=2),
    dict(name="Rₖ", mode="markers", marker=dict(color=TXT, size=11), showlegend=False, col=2),
    dict(name="uₖ₊₁", mode="markers", marker=dict(color=ROUGE, size=11), showlegend=False, col=2),
]
indices_dyn = []
for tr, st in zip(dyn, styles):
    st = dict(st)
    col = st.pop("col")
    fig.add_trace(go.Scatter(**tr, **st), 1, col)
    indices_dyn.append(len(fig.data) - 1)

for col in (1, 2):
    fig.add_vline(x=u_vrai, line=dict(color=GRIS, width=1, dash="dot"), row=1, col=col)
fig.add_hline(y=0, line=dict(color=TXT, width=1), row=1, col=2)
fig.update_xaxes(range=[umin, umax], title_text="translation u (pixels)", zeroline=False)
fig.update_yaxes(range=[-0.05 * ymax1, ymax1], row=1, col=1, zeroline=False)
fig.update_yaxes(range=[-ymax2, ymax2], row=1, col=2, zeroline=False)

# curseur sur u_k : chaque position remplace les données des traces mobiles
etapes = []
for uk in valeurs_uk:
    dyn, (Pk, Rk, Kk, uk1) = traces(uk)
    etapes.append(dict(
        method="update",
        label=f"{uk + 0.0:.1f}".replace("-0.0", "0.0") if abs(uk * 2 - round(uk * 2)) < 1e-6 else "",
        args=[{"x": [np.round(tr["x"], 3).tolist() for tr in dyn], "y": [np.round(np.asarray(tr["y"], float), 3).tolist() for tr in dyn]},
              {"title.text": titre(uk, Pk, Rk, Kk, uk1)},
              indices_dyn],
    ))
actif = int(np.argmin(np.abs(valeurs_uk - uk0)))
fig.update_layout(
    sliders=[dict(active=actif, steps=etapes, currentvalue=dict(visible=False), pad=dict(t=45), len=1.0)],
    title=dict(text=titre(uk0, *valeurs), font=dict(size=13, color=TXT), x=0.5, y=0.985, yanchor="top"),
    template="plotly_white", height=540, margin=dict(l=40, r=20, t=105, b=10),
    font=dict(family="Helvetica, Arial, sans-serif", color=TXT),
    legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center", yanchor="bottom", font=dict(size=11)),
)

# fragment HTML : Plotly depuis le CDN, sans MathJax (la page charge déjà le sien)
fig.write_html(sys.argv[1] if len(sys.argv) > 1 else "newton_1d.html", full_html=False,
               include_plotlyjs="cdn", include_mathjax=False, div_id="newton-1d",
               config=dict(displayModeBar=False, responsive=True))
print("ok")
