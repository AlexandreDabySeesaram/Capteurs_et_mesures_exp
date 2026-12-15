"""Idée du résidu et de la tangente sur un exemple 1D (SVG), pour labs/lab02_dic/index.qmd.

Un signal 1D I_0 est translaté de u_vrai pour donner I_t. On cherche la translation u qui minimise
Pi(u) = 1/2 sum (I_0(X) - I_t(X + u))^2. On trace, en un itéré u_k :
  - à gauche : l'énergie Pi(u) et le modèle quadratique de Newton (parabole tangente), dont le minimum donne u_{k+1} ;
  - à droite : le résidu R(u) = Pi'(u), sa tangente de pente K, qui coupe l'axe en u_{k+1}.
Usage : python3 fig_newton_1d.py newton_1d.svg
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLEU, ROUGE, GRIS, TXT = "#1f5fa8", "#c0392b", "#7f8c8d", "#2c3e50"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 12, "mathtext.fontset": "cm",
                     "axes.edgecolor": TXT, "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT})

# signal 1D lisse (somme de gaussiennes) et image translatée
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

u = np.linspace(-0.5, 3.5, 300)
Pis, Rs = np.array([Pi(v) for v in u]), np.array([R(v) for v in u])
uk = 0.3
Rk, Kk, Pik = R(uk), K(uk), Pi(uk)
uk1 = uk - Rk / Kk

fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
    a.set_xlabel("translation $u$ (pixels)")
    a.set_xlim(u[0], u[-1])
    a.axvline(u_vrai, color=GRIS, lw=1, ls=":")


def triangle(a, x0, y0, pente, dx, couleur, texte):
    """Triangle de pente : on avance de dx, on monte de pente * dx."""
    a.plot([x0, x0 + dx, x0 + dx], [y0, y0, y0 + pente * dx], color=couleur, lw=1.2)
    a.text(x0 + dx / 2, y0, "$1$", color=couleur, ha="center", va="top", fontsize=11)
    a.text(x0 + dx + 0.05, y0 + pente * dx / 2, texte, color=couleur, va="center", fontsize=11)


# énergie : la pente en u_k est le résidu, la courbure est la tangente
a1.plot(u, Pis, color=BLEU, lw=2.2, label=r"énergie $\Pi(u)$")
q = Pik + Rk * (u - uk) + 0.5 * Kk * (u - uk) ** 2
m = q < Pis.max() * 1.05
a1.plot(u[m], q[m], color=ROUGE, lw=1.6, ls="--", label=r"parabole de Newton en $u_k$")
d = np.linspace(-0.45, 0.45, 2)
a1.plot(uk + d, Pik + Rk * d, color=TXT, lw=1.4, label=r"droite tangente, de pente $R_k$")
triangle(a1, uk, Pik, Rk, 0.35, TXT, r"$R_k = \Pi'(u_k)$")
a1.plot([uk], [Pik], "o", color=TXT, zorder=5)
a1.plot([uk1], [Pik + Rk * (uk1 - uk) + 0.5 * Kk * (uk1 - uk) ** 2], "o", color=ROUGE, zorder=5)
a1.annotate("$u_k$", (uk, Pik), xytext=(-24, 6), textcoords="offset points", color=TXT)
a1.annotate("$u_{k+1}$", (uk1, 0.2), xytext=(-10, 10), textcoords="offset points", color=ROUGE)
a1.set_title(r"Énergie : la pente en $u_k$ est le résidu", color=TXT, fontsize=12)
a1.legend(frameon=False, fontsize=10, loc="upper right")

# résidu : sa pente est la tangente K, on annule la droite tangente
a2.plot(u, Rs, color=BLEU, lw=2.2, label=r"résidu $R(u) = \Pi'(u)$")
a2.axhline(0, color=TXT, lw=0.8)
t = Rk + Kk * (u - uk)
mt = np.abs(t) < np.abs(Rs).max() * 1.2
a2.plot(u[mt], t[mt], color=ROUGE, lw=1.6, ls="--", label=r"droite tangente, de pente $K_k$")
triangle(a2, uk, Rk, Kk, 0.4, ROUGE, r"$K_k = \Pi''(u_k)$")
a2.plot([uk], [Rk], "o", color=TXT, zorder=5)
a2.plot([uk1], [0], "o", color=ROUGE, zorder=5)
a2.annotate("$R_k$", (uk, Rk), xytext=(-26, -4), textcoords="offset points", color=TXT)
a2.annotate(r"$u_{k+1} = u_k - R_k / K_k$", (uk1, 0), xytext=(-150, 14), textcoords="offset points", color=ROUGE)
a2.set_title(r"Résidu : sa pente est la tangente", color=TXT, fontsize=12)
a2.legend(frameon=False, fontsize=10, loc="lower right")

fig.tight_layout()
fig.savefig(sys.argv[1] if len(sys.argv) > 1 else "newton_1d.svg", facecolor="white")
print(f"u_k = {uk}, u_k+1 = {uk1:.3f}, solution = {u_vrai}")
