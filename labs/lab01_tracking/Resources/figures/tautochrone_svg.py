"""Génère tautochrone.svg : quatre billes lâchées de hauteurs différentes sur une cycloïde
arrivent ensemble en bas (animation SMIL, lue par les navigateurs même dans une balise <img>)."""
import math
from pathlib import Path

A = 1.0                      # paramètre de la cycloïde
SC, X0, Y0 = 70.0, 260.0, 40.0   # échelle (px par unité), centre horizontal, marge haute
PERIODE = 4.0                # durée d'une oscillation complète (s)
K = 96                       # nombre d'images clés
COULEURS = ["#e8553e", "#3a46f5", "#2a9d6b", "#d99a1e"]
S0 = [0.95, 0.70, 0.45, 0.22]   # amplitudes initiales (fraction de l'abscisse curviligne maximale 4a)


def point(phi):
    """Cycloïde à l'endroit (creux en bas) : x = a(φ + sin φ), y = a(1 - cos φ)."""
    x, y = A * (phi + math.sin(phi)), A * (1 - math.cos(phi))
    return X0 + SC * x, Y0 + SC * (2 * A - y)


def phi_de_s(s):
    return 2 * math.asin(max(-1.0, min(1.0, s / (4 * A))))


courbe = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}"
                  for i in range(201) for x, y in [point(-math.pi + 2 * math.pi * i / 200)])
billes = []
for c, s0 in zip(COULEURS, S0):
    xs, ys = [], []
    for k in range(K + 1):
        s = s0 * 4 * A * math.cos(2 * math.pi * k / K)
        phi = phi_de_s(s)
        x, y = point(phi)
        nx, ny = -math.sin(phi), 1 + math.cos(phi)       # normale vers l'intérieur (repère mathématique)
        n = math.hypot(nx, ny) or 1.0
        xs.append(f"{x + 9 * nx / n:.1f}"); ys.append(f"{y - 9 * ny / n:.1f}")
    billes.append(
        f'<circle r="9" fill="{c}" stroke="#222" stroke-width="1" cx="{xs[0]}" cy="{ys[0]}">'
        f'<animate attributeName="cx" dur="{PERIODE}s" repeatCount="indefinite" values="{";".join(xs)}"/>'
        f'<animate attributeName="cy" dur="{PERIODE}s" repeatCount="indefinite" values="{";".join(ys)}"/>'
        f'</circle>')
xb, yb = point(0)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 200" width="520" height="200">
<rect width="520" height="200" fill="white"/>
<path d="{courbe}" fill="none" stroke="#555" stroke-width="3"/>
<line x1="{xb:.1f}" y1="{yb - 30:.1f}" x2="{xb:.1f}" y2="{yb + 8:.1f}" stroke="#999" stroke-dasharray="4 3"/>
{chr(10).join(billes)}
</svg>
'''
Path(__file__).with_name("tautochrone.svg").write_text(svg, encoding="utf-8")
