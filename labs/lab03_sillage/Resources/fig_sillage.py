"""Schéma du sillage d'un cylindre (SVG), pour labs/lab03_sillage/index.qmd.
Usage : python3 fig_sillage.py sillage_cylindre.svg"""
import math, sys

W, H = 760, 320
YC = 160            # axe du sillage
XC, R = 175, 28     # cylindre
BLEU, ROUGE, GRIS, TXT = "#1f5fa8", "#c0392b", "#7f8c8d", "#2c3e50"
out = []
add = out.append

add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
    'font-family="Helvetica, Arial, sans-serif" font-size="14" fill="none">')
add('<title>Sillage d\'un cylindre : allée tourbillonnaire et profils de vitesse moyenne</title>')
add('<defs>'
    f'<marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    f'<path d="M0,0 L10,5 L0,10 z" fill="{TXT}"/></marker>'
    f'<marker id="flb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
    f'<path d="M0,0 L10,5 L0,10 z" fill="{BLEU}"/></marker>'
    f'<marker id="flr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
    f'<path d="M0,0 L10,5 L0,10 z" fill="{ROUGE}"/></marker>'
    '</defs>')
# fond blanc (lisible aussi avec le thème sombre du site)
add(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="white" stroke="#d0d7de"/>')

# écoulement amont
for y in range(100, 221, 30):
    add(f'<line x1="25" y1="{y}" x2="95" y2="{y}" stroke="{TXT}" stroke-width="1.6" marker-end="url(#fl)"/>')
add(f'<text x="45" y="88" fill="{TXT}" font-style="italic">U<tspan font-size="11" dy="4">∞</tspan></text>')

# couches de cisaillement
add(f'<path d="M{XC},{YC-R} C{XC+25},{YC-R-2} {XC+45},{YC-R+2} {XC+62},{YC-24}" stroke="{GRIS}" stroke-width="1.4"/>')
add(f'<path d="M{XC},{YC+R} C{XC+25},{YC+R+2} {XC+45},{YC+R-2} {XC+62},{YC+24}" stroke="{GRIS}" stroke-width="1.4"/>')

# allée de Bénard-von Kármán : tourbillons alternés qui grossissent et s'estompent vers l'aval
def tourbillon(cx, cy, r, horaire, opac):
    coul = ROUGE if horaire else BLEU
    add(f'<g opacity="{opac:.2f}">')
    add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{coul}" fill-opacity="0.10" stroke="{coul}" stroke-width="1.3"/>')
    # flèche de rotation (sens horaire à l'écran pour la rangée du haut)
    rr = 0.62 * r
    a0, a1 = (200, 330) if horaire else (160, 30)
    p0 = (cx + rr * math.cos(math.radians(a0)), cy + rr * math.sin(math.radians(a0)))
    p1 = (cx + rr * math.cos(math.radians(a1)), cy + rr * math.sin(math.radians(a1)))
    sweep = 1 if horaire else 0
    m = "flr" if horaire else "flb"
    add(f'<path d="M{p0[0]:.1f},{p0[1]:.1f} A{rr:.1f},{rr:.1f} 0 0 {sweep} {p1[0]:.1f},{p1[1]:.1f}" '
        f'stroke="{coul}" stroke-width="1.5" marker-end="url(#{m})"/>')
    add('</g>')

for k in range(7):
    cx = XC + 70 + k * 22
    haut = (k % 2 == 0)
    cy = YC - 20 if haut else YC + 20
    r = 10 + 1.3 * k
    opac = 1.0 - 0.12 * k
    tourbillon(round(cx), cy, round(r, 1), haut, opac)

# cylindre
add(f'<circle cx="{XC}" cy="{YC}" r="{R}" fill="#95a5a6" stroke="{TXT}" stroke-width="1.5"/>')
# cote D
xd = XC - R - 14
add(f'<line x1="{xd}" y1="{YC-R}" x2="{xd}" y2="{YC+R}" stroke="{TXT}" stroke-width="1" '
    'marker-start="url(#fl)" marker-end="url(#fl)"/>')
add(f'<text x="{xd-16}" y="{YC+5}" fill="{TXT}" font-style="italic">D</text>')

# profils de vitesse moyenne : déficit gaussien qui se comble et s'élargit vers l'aval
LARG = 58  # largeur (px) correspondant à U∞
for x0, amp, w, nom in ((440, 0.45, 26, "x₁"), (550, 0.32, 38, "x₂"), (660, 0.22, 54, "x₃")):
    add(f'<line x1="{x0}" y1="58" x2="{x0}" y2="262" stroke="{GRIS}" stroke-width="1" stroke-dasharray="4 3"/>')
    pts = []
    for i in range(101):
        y = 62 + i * 196 / 100
        u = 1 - amp * math.exp(-((y - YC) / w) ** 2)
        pts.append(f"{x0 + LARG * u:.1f},{y:.1f}")
    add(f'<polyline points="{" ".join(pts)}" stroke="{TXT}" stroke-width="2"/>')
    for y in (78, 118, 202, 242) if x0 == 440 else (78, 118, YC, 202, 242):
        u = 1 - amp * math.exp(-((y - YC) / w) ** 2)
        add(f'<line x1="{x0}" y1="{y}" x2="{x0 + LARG * u - 3:.1f}" y2="{y}" stroke="{TXT}" stroke-width="1" '
            'marker-end="url(#fl)" opacity="0.55"/>')
    add(f'<text x="{x0-6}" y="282" fill="{TXT}" font-style="italic">{nom}</text>')

# déficit Δu sur le premier profil
x0, amp = 440, 0.45
add(f'<line x1="{x0 + LARG*(1-amp):.1f}" y1="{YC}" x2="{x0 + LARG}" y2="{YC}" stroke="{ROUGE}" stroke-width="1.6" '
    'marker-start="url(#flr)" marker-end="url(#flr)"/>')
add(f'<line x1="{x0 + LARG}" y1="{YC-34}" x2="{x0 + LARG}" y2="{YC+34}" stroke="{ROUGE}" stroke-width="1" stroke-dasharray="3 3"/>')
add(f'<text x="{x0 + LARG + 6}" y="{YC+5}" fill="{ROUGE}" font-size="13" font-style="italic">Δu</text>')

# légendes
add(f'<text x="235" y="40" fill="{TXT}" font-size="13">allée tourbillonnaire</text>')
add(f'<text x="235" y="56" fill="{TXT}" font-size="13">(fluctuations u′, fréquence f<tspan font-size="10" dy="3">s</tspan><tspan dy="-3">)</tspan></text>')
add(f'<text x="440" y="40" fill="{TXT}" font-size="13">sillage moyen : profils ū(y)</text>')
add(f'<text x="440" y="304" fill="{TXT}" font-size="12">mesurés au fil chaud, traverse verticale en y</text>')

# repère
ox, oy = 30, 300
add(f'<line x1="{ox}" y1="{oy}" x2="{ox+45}" y2="{oy}" stroke="{TXT}" stroke-width="1.2" marker-end="url(#fl)"/>')
add(f'<line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy-45}" stroke="{TXT}" stroke-width="1.2" marker-end="url(#fl)"/>')
add(f'<text x="{ox+50}" y="{oy+5}" fill="{TXT}" font-style="italic">x</text>')
add(f'<text x="{ox-4}" y="{oy-52}" fill="{TXT}" font-style="italic">y</text>')
add('</svg>')
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out) + "\n")
