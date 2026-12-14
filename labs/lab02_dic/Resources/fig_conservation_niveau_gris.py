"""Génère conservation_niveau_gris.svg : idée de la corrélation d'images.
Le mouchetis de l'image de référence I_0 est transporté par la transformation phi dans l'image courante I_t."""
import math
import random
import base64
import subprocess
import tempfile
from pathlib import Path

TEXMF = Path("/usr/local/texlive/2026/texmf-dist/fonts/opentype/public")
PYFTSUBSET = "/opt/homebrew/Caskroom/miniconda/base/bin/pyftsubset"
# lettres mathématiques italiques Unicode : le rendu est celui de LaTeX ($I_0$, $\\varphi$, $X$...)
MI, MT, MX, Mx, MPHI = "\U0001D43C", "\U0001D461", "\U0001D44B", "\U0001D465", "\U0001D711"


def police_embarquee(nom, fichier, texte):
    """Sous-ensemble WOFF de la police, limité aux caractères utilisés, encodé en base64."""
    with tempfile.TemporaryDirectory() as d:
        sortie = Path(d) / "f.woff"
        subprocess.run([PYFTSUBSET, str(fichier), f"--text={texte}", "--flavor=woff", "--with-zopfli" if False else "--no-hinting",
                        f"--output-file={sortie}"], check=True)
        donnees = base64.b64encode(sortie.read_bytes()).decode()
    return f"@font-face{{font-family:'{nom}';src:url(data:font/woff;base64,{donnees}) format('woff');}}"

HALO, ENCRE, ROSE, ROSE_F, LAV, BLEU = "#ffffff", "#1a1040", "#e8858c", "#f8dfe0", "#e4e2f6", "#4f46e5"
POLICE = "font-family=\"LMMath, 'Latin Modern Math', serif\""
TEXTE = "font-family=\"LMRoman, 'Latin Modern Roman', serif\""

# --- forme de l'éprouvette (configuration de référence), centrée en C0 ---
C0 = (210.0, 230.0)


def rayon(t):
    """Rayon relatif d'une forme organique (« patate ») : quelques harmoniques autour d'une ellipse."""
    return (1.0 + 0.10 * math.cos(2 * t + 0.6) + 0.07 * math.sin(3 * t + 1.1)
            + 0.05 * math.cos(4 * t - 0.4) + 0.03 * math.sin(5 * t + 2.0))


def bord(t):
    """Contour de l'éprouvette, t dans [0, 2pi)."""
    r = rayon(t)
    return C0[0] + 118.0 * r * math.cos(t), C0[1] + 88.0 * r * math.sin(t)


def phi(x, y):
    """Transformation : étirement 1,22 en x, contraction 0,9 en y, léger cisaillement, translation."""
    dx, dy = x - C0[0], y - C0[1]
    return 610.0 + 1.22 * dx + 0.10 * dy, 235.0 + 0.90 * dy + 0.04 * dx


def chemin(points):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points) + " Z"


def interieur(x, y):
    dx, dy = (x - C0[0]) / 118.0, (y - C0[1]) / 88.0
    return math.hypot(dx, dy) < 0.95 * rayon(math.atan2(dy, dx))


contour0 = [bord(2 * math.pi * k / 240) for k in range(240)]
contour1 = [phi(*p) for p in contour0]

# --- mouchetis : taches de tailles et de gris aléatoires ---
rng = random.Random(4)
taches = []
while len(taches) < 130:
    x, y = rng.uniform(60, 360), rng.uniform(120, 340)
    if interieur(x, y):
        taches.append((x, y, rng.uniform(2.5, 6.5), rng.choice(["#1a1040", "#3d3566", "#6b6491", "#9a95b8"])))


def ellipse_transportee(x, y, r, couleur):
    """Tache circulaire transportée : ellipse (petites déformations, gradient constant)."""
    X, Y = phi(x, y)
    return f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="{1.22 * r:.1f}" ry="{0.9 * r:.1f}" fill="{couleur}" transform="rotate(2 {X:.1f} {Y:.1f})"/>'


P = (245.0, 205.0)  # point matériel suivi
Pp = phi(*P)
R_LOUPE = 22.0

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 430" width="860" height="430">',
       '<defs>',
       '<style>' + police_embarquee("LMMath", TEXMF / "lm-math/latinmodern-math.otf", MI + MT + MX + Mx + MPHI + "0()=")
       + police_embarquee("LMRoman", TEXMF / "lm/lmroman10-regular.otf", "image de référence courante") + '</style>',
       f'<marker id="fleche" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{BLEU}"/></marker>',
       f'<clipPath id="c0"><path d="{chemin(contour0)}"/></clipPath>',
       f'<clipPath id="c1"><path d="{chemin(contour1)}"/></clipPath>',
       '</defs>']

# configuration de référence
svg.append(f'<path d="{chemin(contour0)}" fill="{LAV}" stroke="{ENCRE}" stroke-width="3.5" stroke-linejoin="round"/>')
svg.append('<g clip-path="url(#c0)">' + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}"/>' for x, y, r, c in taches) + "</g>")
# configuration actuelle
svg.append(f'<path d="{chemin(contour1)}" fill="{ROSE_F}" stroke="{ROSE}" stroke-width="3.5" stroke-linejoin="round"/>')
svg.append('<g clip-path="url(#c1)">' + "".join(ellipse_transportee(*t) for t in taches) + "</g>")

# loupes sur le point suivi
for (x, y), coul in ((P, ENCRE), (Pp, ROSE)):
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R_LOUPE}" fill="none" stroke="{HALO}" stroke-width="6"/>')
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R_LOUPE}" fill="none" stroke="{BLEU}" stroke-width="2.5" stroke-dasharray="5 3"/>')
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{BLEU}"/>')

# flèche phi
x0, y0 = P[0] + R_LOUPE + 4, P[1] - 12
x1, y1 = Pp[0] - R_LOUPE - 6, Pp[1] - 12
svg.append(f'<path d="M{x0:.1f},{y0:.1f} C{x0 + 90:.1f},{y0 - 120:.1f} {x1 - 90:.1f},{y1 - 120:.1f} {x1:.1f},{y1:.1f}" fill="none" stroke="{BLEU}" stroke-width="3" marker-end="url(#fleche)"/>')
xm, ym = (x0 + x1) / 2, min(y0, y1) - 98
svg.append(f'<text x="{xm:.1f}" y="{ym:.1f}" font-size="30" fill="{BLEU}" text-anchor="middle" {POLICE}>{MPHI}</text>')
svg.append(f'<line x1="{xm - 9:.1f}" y1="{ym + 7:.1f}" x2="{xm + 9:.1f}" y2="{ym + 7:.1f}" stroke="{BLEU}" stroke-width="1.6"/>')

# étiquettes des points
def vecteur(x, y, lettre, couleur, taille=26):
    return (f'<rect x="{x - 15:.1f}" y="{y - 22:.1f}" width="30" height="34" rx="6" fill="{HALO}" fill-opacity="0.9"/>'
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{taille}" fill="{couleur}" text-anchor="middle" {POLICE}>{lettre}</text>'
            f'<line x1="{x - 8:.1f}" y1="{y + 6:.1f}" x2="{x + 8:.1f}" y2="{y + 6:.1f}" stroke="{couleur}" stroke-width="1.5"/>')

svg.append(vecteur(P[0] - 4, P[1] + R_LOUPE + 30, MX, ENCRE))
svg.append(vecteur(Pp[0] + 4, Pp[1] + R_LOUPE + 30, Mx, ROSE))

# titres des images
svg.append(f'<text x="{C0[0]:.1f}" y="70" font-size="30" fill="{ENCRE}" text-anchor="middle" {POLICE}>{MI}<tspan font-size="19" dy="7">0</tspan></text>')
svg.append(f'<text x="{C0[0]:.1f}" y="98" font-size="16" fill="{ENCRE}" text-anchor="middle" {TEXTE}>image de référence</text>')
svg.append(f'<text x="610" y="70" font-size="30" fill="{ROSE}" text-anchor="middle" {POLICE}>{MI}<tspan font-size="19" dy="7">{MT}</tspan></text>')
svg.append(f'<text x="610" y="98" font-size="16" fill="{ROSE}" text-anchor="middle" {TEXTE}>image courante</text>')

# relation de conservation
svg.append(f'<text x="430" y="400" font-size="26" fill="{ENCRE}" text-anchor="middle" {POLICE}>'
           f'{MI}<tspan font-size="17" dy="6">{MT}</tspan><tspan dy="-6">(</tspan><tspan fill="{BLEU}">{MPHI}</tspan>({MX})) = {MI}<tspan font-size="17" dy="6">0</tspan><tspan dy="-6">({MX})</tspan></text>')
svg.append("</svg>")
Path(__file__).with_name("conservation_niveau_gris.svg").write_text("\n".join(svg), encoding="utf-8")
