"""Scène Blender d'un essai de traction sur platine, vue de dessus par la caméra de corrélation.

Lancé par generer_images.py :
    blender -b -P scene_essai.py -- <fichier_parametres.json>

Unités : 1 unité Blender = 1 mm. L'éprouvette est la face supérieure z = 0, dans le plan de mise au point.
Les champs de déplacement sont donnés en pixels de l'image finale (après réduction), dans le repère image
(x vers la droite, y vers le bas, centre des pixels aux coordonnées entières), comme dans le notebook.
"""
import json
import math
import sys

import bmesh
import bpy
import numpy as np

P = json.loads(open(sys.argv[sys.argv.index("--") + 1]).read())

# ---------------------------------------------------------------- caméra et repère image
W, H = P["largeur_px"], P["hauteur_px"]  # image finale
SUR = P["surechantillonnage"]  # rendu SUR fois plus grand, puis moyenne par blocs
PIX = P["mm_par_px"]  # taille d'un pixel final dans le plan de l'éprouvette
CX, CY = (W - 1) / 2, (H - 1) / 2  # pixel du centre optique


def vers_image(x, y):
    """mm (repère Blender) -> pixels (repère image)."""
    return x / PIX + CX, -y / PIX + CY


def deplacement_mm(x, y, champ):
    """Champ en pixels (repère image) -> déplacement en mm (repère Blender)."""
    X, Y = vers_image(x, y)
    ux, uy = champ(X, Y)
    return ux * PIX, -uy * PIX


def champ_traction(e):
    exx, t = e["exx"], e["translation_px"]
    nu = P["nu"]
    return lambda X, Y: (exx * (X - CX) + t[0] + 0 * Y, -nu * exx * (Y - CY) + t[1] + 0 * X)


def champ_kirsch(e):
    """Kirsch en contraintes planes (plaque infinie, trou de rayon a), plus un mouvement de corps rigide."""
    a, S, E, nu = P["rayon_px"], e["S"], P["E"], P["nu"]
    G, k = E / (2 * (1 + nu)), (3 - nu) / (1 + nu)
    t = e["translation_px"]

    def u(X, Y):
        dx, dy = X - CX, Y - CY
        r = np.maximum(np.hypot(dx, dy), a)
        th = np.arctan2(dy, dx)
        ur = S / (4 * G) * (r * ((k - 1) / 2 + np.cos(2 * th)) + a**2 / r * (1 + (1 + k) * np.cos(2 * th)) - a**4 / r**3 * np.cos(2 * th))
        ut = S / (4 * G) * ((1 - k) * a**2 / r - r - a**4 / r**3) * np.sin(2 * th)
        return ur * np.cos(th) - ut * np.sin(th) + t[0], ur * np.sin(th) + ut * np.cos(th) + t[1]

    return u


CHAMP = champ_traction if P["cas"] == "traction" else champ_kirsch

# ---------------------------------------------------------------- outils
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def materiau(nom, couleur, rugosite=0.5, metal=0.0, image=None, bruit=None):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*couleur, 1)
    b.inputs["Roughness"].default_value = rugosite
    b.inputs["Metallic"].default_value = metal
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image)
        tex.image.colorspace_settings.name = "Non-Color"
        tex.interpolation = "Cubic"
        tex.extension = "EXTEND"
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    if bruit is not None:  # légère variation procédurale (paillasse, métal brossé)
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bruit[0]
        n.inputs["Detail"].default_value = 8
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (*[c * bruit[1] for c in couleur], 1)
        r.color_ramp.elements[1].color = (*couleur, 1)
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    return m


def boite(nom, centre, taille, mat, biseau=0.4):
    bpy.ops.mesh.primitive_cube_add(location=centre)
    o = bpy.context.object
    o.name = nom
    o.scale = [s / 2 for s in taille]
    bpy.ops.object.transform_apply(scale=True)
    if biseau:
        mod = o.modifiers.new("biseau", "BEVEL")
        mod.width, mod.segments = biseau, 3
    o.data.materials.append(mat)
    return o


def cylindre(nom, centre, rayon, hauteur, mat, rotation=(0, 0, 0), sommets=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon, depth=hauteur, location=centre, rotation=rotation)
    o = bpy.context.object
    o.name = nom
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def vis(x, y, z, mat, mat_creux):
    """Vis CHC vue de dessus : tête cylindrique et empreinte hexagonale."""
    t = cylindre("tete", (x, y, z + 1.5), 2.6, 3.0, mat)
    m = t.modifiers.new("biseau", "BEVEL")
    m.width, m.segments = 0.3, 2
    cylindre("empreinte", (x, y, z + 2.9), 1.25, 0.4, mat_creux, sommets=6)


# ---------------------------------------------------------------- matériaux
acier = materiau("acier", (0.62, 0.63, 0.65), 0.32, 1.0, bruit=(40, 0.85))
alu = materiau("alu", (0.75, 0.76, 0.78), 0.45, 1.0, bruit=(25, 0.9))
alu_noir = materiau("alu anodisé", (0.03, 0.03, 0.035), 0.5, 0.3)
creux = materiau("creux", (0.01, 0.01, 0.01), 0.8)
paillasse = materiau("paillasse", (0.42, 0.45, 0.48), 0.65, bruit=(0.15, 0.7))
cable = materiau("câble", (0.02, 0.02, 0.02), 0.4)
gaine = materiau("gaine", (0.55, 0.08, 0.06), 0.5)
regle_mat = materiau("règle", (0.85, 0.85, 0.82), 0.4)
mouchetis = materiau("mouchetis", (1, 1, 1), 0.85, image=P["texture"])
bords = materiau("tranche", (0.35, 0.36, 0.38), 0.4, 1.0)

# ---------------------------------------------------------------- éprouvette : face supérieure maillée finement + épaisseur
L, larg, ep = P["longueur_mm"], P["largeur_mm"], P["epaisseur_mm"]


def maillage_rectangle(x0, x1, y0, y1, nx, ny):
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    XX, YY = np.meshgrid(xs, ys)
    v = np.column_stack([XX.ravel(), YY.ravel()])
    i, j = np.meshgrid(np.arange(nx), np.arange(ny))
    n0 = (j * (nx + 1) + i).ravel()
    f = np.column_stack([n0, n0 + 1, n0 + nx + 2, n0 + nx + 1])
    return v, f


def maillage_troue(a_mm, demi, L, nt, nr, nx_cote):
    """Grille en O autour du trou (carré [-demi, demi]²), prolongée par deux rectangles jusqu'aux extrémités."""
    vs, fs = [], []
    # contour du carré, parcouru avec le cercle : 4 côtés de nt segments
    s = np.linspace(0, 1, nt + 1)
    cotes = [
        (np.column_stack([demi + 0 * s, -demi + 2 * demi * s]), -math.pi / 4, math.pi / 4),
        (np.column_stack([demi - 2 * demi * s, demi + 0 * s]), math.pi / 4, 3 * math.pi / 4),
        (np.column_stack([-demi + 0 * s, demi - 2 * demi * s]), 3 * math.pi / 4, 5 * math.pi / 4),
        (np.column_stack([-demi + 2 * demi * s, -demi + 0 * s]), 5 * math.pi / 4, 7 * math.pi / 4),
    ]
    t = (np.linspace(0, 1, nr + 1)) ** 1.6  # resserré près du trou
    for carre, th0, th1 in cotes:
        th = th0 + (th1 - th0) * s
        cercle = a_mm * np.column_stack([np.cos(th), np.sin(th)])
        pts = (1 - t[:, None, None]) * cercle[None] + t[:, None, None] * carre[None]  # (nr+1, nt+1, 2)
        base = sum(len(v) for v in vs)
        vs.append(pts.reshape(-1, 2))
        i, j = np.meshgrid(np.arange(nt), np.arange(nr))
        n0 = base + (j * (nt + 1) + i).ravel()
        fs.append(np.column_stack([n0, n0 + 1, n0 + nt + 2, n0 + nt + 1]))
    for signe in (1, -1):
        x0, x1 = sorted((signe * demi, signe * L / 2))
        v, f = maillage_rectangle(x0, x1, -demi, demi, nx_cote, nt)
        base = sum(len(v_) for v_ in vs)
        vs.append(v)
        fs.append(f + base)
    return np.vstack(vs), np.vstack(fs)


if P["cas"] == "traction":
    v2, faces = maillage_rectangle(-L / 2, L / 2, -larg / 2, larg / 2, 160, 20)
else:
    v2, faces = maillage_troue(P["rayon_px"] * PIX, larg / 2, L, 240, 120, 80)

me = bpy.data.meshes.new("eprouvette")
me.from_pydata([(x, y, 0.0) for x, y in v2], [], [tuple(int(i) for i in f) for f in faces])
me.update()
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me)
bm.free()
# UV = position de référence (le mouchetis est peint sur la configuration initiale)
uv = me.uv_layers.new(name="UV")
co_ref = np.array([v.co[:2] for v in me.vertices])
for poly in me.polygons:
    for li in poly.loop_indices:
        x, y = co_ref[me.loops[li].vertex_index]
        uv.data[li].uv = ((x + L / 2) / L, (y + larg / 2) / larg)
epr = bpy.data.objects.new("eprouvette", me)
sc.collection.objects.link(epr)
epr.data.materials.append(mouchetis)
epr.data.materials.append(bords)
sol = epr.modifiers.new("epaisseur", "SOLIDIFY")
sol.thickness, sol.offset = ep, -1
sol.material_offset_rim = 1
sol.material_offset = 1
for poly in me.polygons:
    poly.material_index = 0

# ---------------------------------------------------------------- platine de traction, paillasse, accessoires
zp = -ep
x_mors = P["x_mors_mm"]  # début des mors (|x|)
mors = []
for signe in (-1, 1):
    xm = signe * (x_mors + 14)
    objets = [
        boite("mors inférieur", (xm, 0, zp - 5), (28, 34, 10), acier, 0.6),
        boite("mors supérieur", (xm, 0, 4), (28, 34, 8), acier, 0.6),
        boite("chariot", (xm + signe * 6, 0, zp - 16), (44, 60, 12), alu_noir, 0.8),
    ]
    vis(xm - 7, 10, 8, acier, creux)
    vis(xm + 7, 10, 8, acier, creux)
    vis(xm - 7, -10, 8, acier, creux)
    vis(xm + 7, -10, 8, acier, creux)
    objets += [o for o in bpy.data.objects if o.name.startswith(("tete", "empreinte")) and o.parent is None and o.location.x * signe > 0]
    mors.append(objets)
# rails de guidage et vis à billes
for y in (-36, 36):
    cylindre("rail", (0, y, zp - 18), 4, 260, alu, rotation=(0, math.pi / 2, 0))
cylindre("vis à billes", (0, 46, zp - 20), 3, 260, acier, rotation=(0, math.pi / 2, 0))
# paillasse, loin sous l'éprouvette (floue)
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -70))
bpy.context.object.data.materials.append(paillasse)
# câble du capteur d'effort et règle posée sur la paillasse
curve = bpy.data.curves.new("cable", "CURVE")
curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 2.2, 4
spl = curve.splines.new("BEZIER")
spl.bezier_points.add(3)
for bp, co in zip(spl.bezier_points, [(-130, 70, -40), (-40, 30, -66), (30, -20, -67), (140, -60, -66)]):
    bp.co = co
    bp.handle_left_type = bp.handle_right_type = "AUTO"
cab = bpy.data.objects.new("cable", curve)
sc.collection.objects.link(cab)
cab.data.materials.append(gaine)
boite("règle", (10, -48, -69), (180, 22, 1.2), regle_mat, 0.2)
for k in range(-80, 100, 5):  # graduations
    boite("graduation", (10 + k, -40 + (0 if k % 10 else -1.5), -68.35), (0.5, 5 if k % 10 else 8, 0.1), cable, 0)

feuille = materiau("feuille", (0.8, 0.8, 0.78), 0.9)
boite("feuille", (-60, 55, -69.6), (120, 85, 0.2), feuille, 0).rotation_euler = (0, 0, 0.25)
cle = boite("clé", (60, 62, -68.5), (55, 3, 3), cable, 0.4)
cle.rotation_euler = (0, 0, -0.5)
boite("clé coude", (83, 50, -68.5), (3, 14, 3), cable, 0.4).rotation_euler = (0, 0, -0.5)
for x, y in ((-90, -70), (-80, -75), (95, -10)):
    vis(x, y, -70, acier, creux)

# ---------------------------------------------------------------- éclairage : deux panneaux LED inclinés, comme sur un banc de DIC
for signe in (-1, 1):
    bpy.ops.object.light_add(type="AREA", location=(signe * 140, -60, 170))
    lum = bpy.context.object
    lum.data.size, lum.data.energy = 90, 2.2e6
    lum.rotation_euler = (math.radians(-18), math.radians(signe * 38), 0)
bpy.ops.object.light_add(type="AREA", location=(0, 200, 120))
lum = bpy.context.object
lum.data.size, lum.data.energy = 300, 1.2e6
lum.rotation_euler = (math.radians(-55), 0, 0)
monde = bpy.data.worlds.new("monde")
monde.use_nodes = True
monde.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.055, 1)
sc.world = monde

# ---------------------------------------------------------------- caméra
cam_data = bpy.data.cameras.new("camera")
cam_data.sensor_fit = "HORIZONTAL"
cam_data.sensor_width = 36
cam_data.lens = P["focale_mm"]
distance = cam_data.lens * W * PIX / cam_data.sensor_width
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = distance
cam_data.dof.aperture_fstop = 8
cam = bpy.data.objects.new("camera", cam_data)
cam.location = (0, 0, distance)
sc.collection.objects.link(cam)
sc.camera = cam

# ---------------------------------------------------------------- rendu
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = True
sc.cycles.device = "GPU"
sc.cycles.samples = P["echantillons"]
sc.cycles.use_denoising = False
sc.cycles.use_adaptive_sampling = False
sc.render.filter_size = 1.5
sc.render.resolution_x, sc.render.resolution_y = W * SUR, H * SUR
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = P.get("exposition", 0.0)
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "BW"
sc.render.image_settings.color_depth = "16"

mors_ref = [[o.location.copy() for o in groupe] for groupe in mors]
for k, etape in enumerate(P["etapes"]):
    champ = CHAMP(etape)
    ux, uy = deplacement_mm(co_ref[:, 0], co_ref[:, 1], champ)
    co = np.column_stack([co_ref[:, 0] + ux, co_ref[:, 1] + uy, np.zeros(len(co_ref))])
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    # les mors suivent les extrémités de l'éprouvette (déplacement au bord de la zone serrée)
    for signe, groupe, refs in zip((-1, 1), mors, mors_ref):
        dx, dy = deplacement_mm(np.array([signe * x_mors]), np.array([0.0]), champ)
        for o, r in zip(groupe, refs):
            o.location = (r.x + dx[0], r.y + dy[0], r.z)
    sc.cycles.seed = 17 + k  # bruit de capteur différent à chaque image
    sc.render.filepath = f"{P['dossier']}/rendu_{k:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDU", k, flush=True)
