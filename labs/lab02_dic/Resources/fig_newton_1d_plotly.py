"""Idée du résidu et de la tangente sur un exemple 1D analytique (Plotly), pour labs/lab02_dic/index.qmd.

Énergie de moindres carrés à une inconnue, de solution u* = 1,5 :
    r(u)   = 2 sinh((u - u*)/2)                                  (écart, comme l'écart de niveau de gris)
    Pi(u)  = 1/2 r^2 = cosh(u - u*) - 1                          (strictement convexe)
    R(u)   = Pi'(u) = r r' = sinh(u - u*)                        (résidu)
    Pi''(u)         = cosh(u - u*)                               (vraie dérivée du résidu : Newton-Raphson)
    K_GN            = (r')^2 = cosh^2((u - u*)/2)                (Gauss-Newton : on néglige r r'' = sinh^2((u - u*)/2))
Newton-Raphson : e -> e - tanh(e) ; Gauss-Newton : e -> e - 2 tanh(e/2), avec e = u - u*.
Un curseur choisit u_k. Le fichier produit est un fragment HTML (Plotly chargé depuis son CDN),
inclus dans la page par {{< include >}}.
Usage : python3 fig_newton_1d_plotly.py newton_1d.html
"""
import sys

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLEU, ROUGE, GRIS, TXT = "#1f5fa8", "#c0392b", "#7f8c8d", "#2c3e50"
SERIF = "'Latin Modern Math', 'STIX Two Math', 'Cambria Math', 'Times New Roman', serif"


def M(x):
    """Formule en police serif (comme les équations de la page)."""
    return f'<span style="font-family:{SERIF}">{x}</span>'


u_vrai = 1.5
Pi = lambda u: np.cosh(u - u_vrai) - 1
R = lambda u: np.sinh(u - u_vrai)
K = lambda u: np.cosh(u - u_vrai)                  # vraie dérivée du résidu (Newton-Raphson)
K_gn = lambda u: np.cosh((u - u_vrai) / 2) ** 2    # Gauss-Newton

umin, umax = u_vrai - 3.0, u_vrai + 3.0
u = np.linspace(umin, umax, 121)
ymax1 = 1.15 * Pi(umax)
ymax2 = 1.15 * R(umax)
valeurs_uk = np.round(np.arange(umin + 0.1, umax - 0.05, 0.1), 2)
uk0 = 4.0


def traces(uk):
    """Les traces qui dépendent de u_k (dans l'ordre où elles sont ajoutées à la figure)."""
    Pk, Rk, Kk, Kg = Pi(uk), R(uk), K(uk), K_gn(uk)
    uk1 = uk - Rk / Kg                                      # Gauss-Newton
    ue1 = uk - Rk / Kk if abs(Kk) > 1e-3 else np.nan        # Newton exact

    def parabole(k):
        q = Pk + Rk * (u - uk) + 0.5 * k * (u - uk) ** 2
        return np.where(np.abs(q) < ymax1, q, np.nan)

    def droite(k):
        t = Rk + k * (u - uk)
        return np.where(np.abs(t) < ymax2, t, np.nan)

    d = np.array([-0.6, 0.6])
    pe1 = Pk + Rk * (ue1 - uk) + 0.5 * Kk * (ue1 - uk) ** 2 if np.isfinite(ue1) else np.nan
    pg1 = Pk + Rk * (uk1 - uk) + 0.5 * Kg * (uk1 - uk) ** 2
    return [
        # --- Newton-Raphson exact (gris clair, en arrière-plan) ---
        dict(x=u, y=parabole(Kk)),                                          # parabole de Taylor exacte (gauche)
        dict(x=[ue1], y=[pe1]),                                             # son extremum (gauche)
        dict(x=u, y=droite(Kk)),                                            # vraie tangente à R (droite)
        dict(x=[uk, ue1], y=[0.0, 0.0]),                                    # pas de Newton-Raphson (droite)
        dict(x=[ue1], y=[0.0]),                                             # u_{k+1} de Newton-Raphson (droite)
        # --- Gauss-Newton (rouge) ---
        dict(x=u, y=parabole(Kg)),                                          # parabole de Gauss-Newton (gauche)
        dict(x=uk + d, y=Pk + Rk * d),                                      # droite tangente à Pi, pente R_k (gauche)
        dict(x=[uk, uk + 0.5, uk + 0.5], y=[Pk, Pk, Pk + 0.5 * Rk]),        # triangle de pente (gauche)
        dict(x=[uk], y=[Pk]),                                               # u_k (gauche)
        dict(x=[uk1], y=[pg1]),                                             # minimum de la parabole (gauche)
        dict(x=[uk1, uk1], y=[pg1, Pi(uk1)]),                               # report sur Pi (gauche)
        dict(x=[uk1], y=[Pi(uk1)]),                                         # nouvel itéré sur Pi (gauche)
        dict(x=u, y=droite(Kg)),                                            # droite de Gauss-Newton (droite)
        dict(x=[uk, uk + 0.5, uk + 0.5], y=[Rk, Rk, Rk + 0.5 * Kg]),        # triangle de pente (droite)
        dict(x=[uk, uk], y=[0.0, Rk]),                                      # lecture de R_k (droite)
        dict(x=[uk], y=[Rk]),                                               # R_k (droite)
        dict(x=[uk, uk1], y=[0.0, 0.0]),                                    # pas de Gauss-Newton (droite)
        dict(x=[uk1], y=[0.0]),                                             # u_{k+1} (droite)
        dict(x=[uk1, uk1], y=[0.0, R(uk1)]),                                # report sur R (droite)
        dict(x=[uk1], y=[R(uk1)]),                                          # nouvel itéré sur R (droite)
    ], (Rk, Kg, uk1, Kk, ue1)


def titre(uk, Rk, Kg, uk1, Kk, ue1):
    return (M(f"uₖ = {uk:.2f}") + "  →  résidu " + M(f"Rₖ = sinh(uₖ − u*) = {Rk:.2f}")
            + "   (solution " + M(f"u* = {u_vrai}") + ")<br>"
            + f"<span style='color:{ROUGE}'>Gauss-Newton : " + M(f"Kₖ = (r′)² = cosh²((uₖ − u*)/2) = {Kg:.2f},  uₖ₊₁ = {uk1:.2f}") + "</span><br>"
            + "<span style='color:#8a939c'>Newton-Raphson : " + M(f"Kₖ = Π″(uₖ) = cosh(uₖ − u*) = {Kk:.2f},  uₖ₊₁ = {ue1:.2f}") + "</span>")


fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.1,
                    subplot_titles=("Énergie " + M("Π(u) = ½ r² = cosh(u − u*) − 1") + " (exacte)",
                                    "Résidu " + M("R(u) = Π′(u) = sinh(u − u*)") + " (exact)"))
fig.update_annotations(font=dict(size=13, color=TXT))
# traces fixes
fig.add_trace(go.Scatter(x=u, y=Pi(u), name="énergie " + M("Π(u)") + ", exacte", line=dict(color=BLEU, width=3)), 1, 1)
fig.add_trace(go.Scatter(x=u, y=R(u), name="résidu " + M("R(u) = Π′(u)") + ", exact", line=dict(color=BLEU, width=3, dash="dot")), 1, 2)
# traces mobiles
dyn, valeurs = traces(uk0)
CLAIR = "#b4bcc4"
NR = dict(legendgroup="nr")
GN = dict(legendgroup="gn")
styles = [
    # Newton-Raphson exact, en gris clair
    dict(name="Newton-Raphson exact : parabole de Taylor (vraie " + M("Π″") + ")", mode="lines", line=dict(color=CLAIR, width=3), col=1, **NR),
    dict(name="extremum NR", mode="markers", marker=dict(color=CLAIR, size=12), showlegend=False, col=1, **NR),
    dict(name="Newton-Raphson exact : vraie tangente à " + M("R") + " (pente " + M("Π″") + ")", mode="lines", line=dict(color=CLAIR, width=3), col=2, **NR),
    dict(name="pas NR", mode="lines+markers", line=dict(color=CLAIR, width=5),
         marker=dict(symbol=["line-ns", "arrow"], angleref="previous", size=[10, 16], color=CLAIR), showlegend=False, col=2, **NR),
    dict(name="uₖ₊₁ NR", mode="markers", marker=dict(color=CLAIR, size=12), showlegend=False, col=2, **NR),
    # Gauss-Newton, en rouge
    dict(name="Gauss-Newton : parabole (" + M("K = (r′)²") + ")", mode="lines", line=dict(color=ROUGE, width=2, dash="dash"), col=1, **GN),
    dict(name="droite tangente à " + M("Π") + " (pente " + M("Rₖ") + ", exacte)", mode="lines", line=dict(color=TXT, width=2), col=1),
    dict(name="triangle", mode="lines", line=dict(color=TXT, width=1), showlegend=False, col=1),
    dict(name="uₖ", mode="markers", marker=dict(color=TXT, size=11), showlegend=False, col=1),
    dict(name="uₖ₊₁", mode="markers", marker=dict(color=ROUGE, size=11), showlegend=False, col=1, **GN),
    dict(name="report", mode="lines", line=dict(color=ROUGE, width=1, dash="dot"), showlegend=False, col=1, **GN),
    dict(name="nouvel itéré", mode="markers", marker=dict(color="white", size=11, line=dict(color=ROUGE, width=2.5)),
         showlegend=False, col=1, **GN),
    dict(name="Gauss-Newton : droite de pente " + M("K = (r′)²"), mode="lines", line=dict(color=ROUGE, width=2), col=2, **GN),
    dict(name="triangle", mode="lines", line=dict(color=ROUGE, width=1), showlegend=False, col=2, **GN),
    dict(name="lecture de Rₖ", mode="lines", line=dict(color=TXT, width=1, dash="dot"), showlegend=False, col=2),
    dict(name="Rₖ", mode="markers", marker=dict(color=TXT, size=11), showlegend=False, col=2),
    dict(name="pas " + M("Δu = −Rₖ/Kₖ") + " (Gauss-Newton)", mode="lines+markers", line=dict(color=ROUGE, width=3),
         marker=dict(symbol=["line-ns", "arrow"], angleref="previous", size=[10, 14], color=ROUGE), col=2, **GN),
    dict(name="uₖ₊₁", mode="markers", marker=dict(color=ROUGE, size=11), showlegend=False, col=2, **GN),
    dict(name="report", mode="lines", line=dict(color=ROUGE, width=1, dash="dot"), showlegend=False, col=2, **GN),
    dict(name="nouvel itéré " + M("uₖ₊₁") + " (point de départ suivant)", mode="markers",
         marker=dict(color="white", size=11, line=dict(color=ROUGE, width=2.5)), col=2, **GN),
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
fig.update_xaxes(range=[umin, umax], title_text="translation " + M("u") + " (pixels)", zeroline=False)
fig.update_yaxes(range=[-0.05 * ymax1, ymax1], row=1, col=1, zeroline=False)
fig.update_yaxes(range=[-ymax2, ymax2], row=1, col=2, zeroline=False)

# curseur sur u_k : chaque position remplace les données des traces mobiles
etapes = []
for uk in valeurs_uk:
    dyn, vals = traces(uk)
    etapes.append(dict(
        method="update",
        label=f"{uk + 0.0:.1f}".replace("-0.0", "0.0") if abs(uk * 2 - round(uk * 2)) < 1e-6 else "",
        args=[{"x": [np.round(tr["x"], 3).tolist() for tr in dyn],
               "y": [np.round(np.asarray(tr["y"], float), 3).tolist() for tr in dyn]},
              {"title.text": titre(uk, *vals)},
              indices_dyn],
    ))
actif = int(np.argmin(np.abs(valeurs_uk - uk0)))
fig.update_layout(
    sliders=[dict(active=actif, steps=etapes, currentvalue=dict(visible=False), pad=dict(t=45), len=1.0)],
    title=dict(text=titre(valeurs_uk[actif], *traces(valeurs_uk[actif])[1]), font=dict(size=13, color=TXT),
               x=0.5, y=0.985, yanchor="top"),
    template="plotly_white", height=680, margin=dict(l=40, r=20, t=110, b=10),
    font=dict(family="Helvetica, Arial, sans-serif", color=TXT),
    legend=dict(orientation="h", y=-0.33, x=0.5, xanchor="center", yanchor="top", font=dict(size=11)),
)

# fragment HTML : Plotly depuis le CDN, sans MathJax (la page charge déjà le sien)
fig.write_html(sys.argv[1] if len(sys.argv) > 1 else "newton_1d.html", full_html=False,
               include_plotlyjs="cdn", include_mathjax=False, div_id="newton-1d",
               config=dict(displayModeBar=False, responsive=True))
print("ok")
