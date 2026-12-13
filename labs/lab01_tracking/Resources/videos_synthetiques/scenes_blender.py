"""Rendus Blender des vidéos synthétiques du lab 1.

Usage (depuis la racine du dépôt, voir generer.sh) :
    blender -b -P scenes_blender.py -- --scene poutre   --sortie rendus/poutre
    blender -b -P scenes_blender.py -- --scene pendule  --sortie rendus/pendule
    blender -b -P scenes_blender.py -- --scene cycloide --sortie rendus/cycloide
Option --images N : ne rendre que les N premières images (essai rapide).
Option --amplitude X (cycloide) : amplitude initiale, en fraction de l'amplitude maximale (défaut 0.8).
Option --angle D (pendule) : amplitude initiale en degrés (défaut 15) ; au-delà de 20°, cadrage plus large.
Option --sans-rendu : seulement enregistrer la scène dans blend/<scene>.blend.

La scène animée est toujours enregistrée dans blend/<scene>.blend (à côté de ce script) avant le rendu :
on peut l'ouvrir dans Blender pour la regarder ou la modifier (dossier ignoré par git).

Scènes :
    poutre    (TP 1, partie A) lame encastrée qui vibre en flexion (modes 1 et 2, amortis),
              vue de côté sur fond blanc, niveaux de gris.
    pendule   (TP 1, partie B) pendule pesant à boule rouge devant un mur clair, en couleur
              (suivi par la couleur).
    cycloide  (TP 2) pendule de Huygens : le fil s'enroule sur deux joues en forme de
              cycloïde, la masse décrit elle-même une cycloïde et les oscillations sont
              isochrones (période indépendante de l'amplitude), en couleur.

Chaque rendu écrit les images PNG dans --sortie et un parametres.json (fps, mètres par
pixel dans le plan du mouvement, paramètres physiques), repris dans l'archive des notebooks.
"""

import json
import math
import sys
from pathlib import Path

import bpy

G = 9.81
AMPLITUDE = 0.8  # amplitude du pendule cycloïdal (fraction du maximum), fixée par --amplitude
ANGLE = 15.0  # amplitude initiale du pendule pesant (degrés), fixée par --angle


# --------------------------------------------------------------------------
# Outils communs
# --------------------------------------------------------------------------
def lire_arguments():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = {"scene": "poutre", "sortie": None, "images": None, "amplitude": "0.8", "angle": "15"}
    sans_rendu = "--sans-rendu" in argv
    for i, a in enumerate(argv):
        if a in ("--scene", "--sortie", "--images", "--amplitude", "--angle"):
            args[a[2:]] = argv[i + 1]
    sortie = Path(args["sortie"]) if args["sortie"] else Path(__file__).resolve().parent / "rendus" / args["scene"]
    global AMPLITUDE, ANGLE
    AMPLITUDE = float(args["amplitude"])
    ANGLE = float(args["angle"])
    return args["scene"], sortie.resolve(), int(args["images"]) if args["images"] else None, sans_rendu


def materiau(nom, couleur, rugosite=0.5, metal=0.0, texture_bruit=None):
    mat = bpy.data.materials.new(nom)
    if not mat.use_nodes:  # toujours vrai à partir de Blender 5
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*couleur, 1.0)
    bsdf.inputs["Roughness"].default_value = rugosite
    bsdf.inputs["Metallic"].default_value = metal
    if texture_bruit is not None:
        c1, c2, echelle = texture_bruit
        bruit = nt.nodes.new("ShaderNodeTexNoise")
        bruit.inputs["Scale"].default_value = echelle
        bruit.inputs["Detail"].default_value = 8.0
        rampe = nt.nodes.new("ShaderNodeValToRGB")
        rampe.color_ramp.elements[0].color = (*c1, 1.0)
        rampe.color_ramp.elements[1].color = (*c2, 1.0)
        nt.links.new(bruit.outputs["Fac"], rampe.inputs["Fac"])
        nt.links.new(rampe.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def lisser(obj, angle=40):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))


def cylindre(nom, rayon, longueur, position, axe, mat, parent=None, sommets=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon, depth=longueur, location=position)
    obj = bpy.context.active_object
    obj.name = nom
    if axe == "Y":
        obj.rotation_euler = (math.pi / 2, 0, 0)
    elif axe == "X":
        obj.rotation_euler = (0, math.pi / 2, 0)
    lisser(obj)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def sphere(nom, rayon, position, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=rayon, location=position)
    obj = bpy.context.active_object
    obj.name = nom
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def boite(nom, dims, position, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=position)
    obj = bpy.context.active_object
    obj.name = nom
    obj.scale = dims
    obj.data.materials.append(mat)
    return obj


def plaque(nom, contour_xz, epaisseur, y, mat):
    """Plaque d'épaisseur donnée dont le contour est un polygone du plan (X, Z)."""
    mesh = bpy.data.meshes.new(nom)
    verts = [(x, y, z) for x, z in contour_xz]
    mesh.from_pydata(verts, [], [list(range(len(verts)))])
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    bpy.context.collection.objects.link(obj)
    mod = obj.modifiers.new("Epaisseur", "SOLIDIFY")
    mod.thickness = epaisseur
    obj.data.materials.append(mat)
    return obj


def fond(position_y, centre_z, mat, taille=4.0):
    bpy.ops.mesh.primitive_plane_add(size=taille, location=(0, position_y, centre_z), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(mat)


def camera(largeur_champ, focale_mm, centre_xz, y_plan=0.0):
    """Caméra perspective d'axe optique perpendiculaire au plan (X, Z) ; renvoie sa distance au plan."""
    capteur = 36.0
    distance = largeur_champ * focale_mm / capteur
    bpy.ops.object.camera_add(location=(centre_xz[0], y_plan - distance, centre_xz[1]), rotation=(math.pi / 2, 0, 0))
    cam = bpy.context.active_object
    cam.data.lens = focale_mm
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = capteur
    bpy.context.scene.camera = cam
    return distance


def lumiere_surface(position, rotation_deg, taille, energie):
    bpy.ops.object.light_add(type="AREA", location=position)
    lum = bpy.context.active_object
    lum.data.size = taille
    lum.data.energy = energie
    lum.rotation_euler = tuple(math.radians(a) for a in rotation_deg)


def monde(couleur, force):
    w = bpy.data.worlds.new("Monde")
    if not w.use_nodes:
        w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*couleur, 1.0)
    bg.inputs["Strength"].default_value = force
    bpy.context.scene.world = w


def reglages_rendu(resolution, fps, couleur, flou, echantillons=24):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = echantillons
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.use_motion_blur = flou > 0
    scene.render.motion_blur_shutter = max(flou, 0.01)  # fraction de la période d'image
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB" if couleur else "BW"


def rk4_pendule(theta0, omega0, zeta, fps, n, sous_pas=20):
    """theta(t) aux instants des images pour theta'' = -omega0^2 sin(theta) - 2 zeta omega0 theta'."""
    h = 1.0 / (fps * sous_pas)
    c = 2 * zeta * omega0

    def f(th, om):
        return om, -(omega0**2) * math.sin(th) - c * om

    th, om, sortie = theta0, 0.0, []
    for _ in range(n):
        sortie.append(th)
        for _ in range(sous_pas):
            k1 = f(th, om)
            k2 = f(th + h / 2 * k1[0], om + h / 2 * k1[1])
            k3 = f(th + h / 2 * k2[0], om + h / 2 * k2[1])
            k4 = f(th + h * k3[0], om + h * k3[1])
            th += h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            om += h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    return sortie


# --------------------------------------------------------------------------
# Scène 1 : poutre encastrée en vibration de flexion
# --------------------------------------------------------------------------
def scene_poutre(n_max):
    resolution, fps, duree = (640, 360), 60, 6.0
    L, b, e = 0.30, 0.020, 0.004  # longueur, largeur (vers la caméra), épaisseur (visible) en m
    f1, f2 = 4.0, 4.0 * (4.6941 / 1.8751) ** 2  # rapport des fréquences des modes 1 et 2 d'une poutre encastrée-libre
    zeta1, zeta2 = 0.004, 0.002
    a1, a2 = 0.015, 0.0015  # flèches initiales en bout (m) des modes 1 et 2
    n = int(round(duree * fps))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_fond = materiau("Fond", (0.9, 0.9, 0.9), rugosite=0.9)
    m_lame = materiau("Lame", (0.03, 0.03, 0.035), rugosite=0.5, metal=0.3)
    m_etau = materiau("Etau", (0.55, 0.57, 0.6), rugosite=0.4, metal=0.6)

    # Lame : maillage subdivisé selon X (encastrement en x = 0), flexion selon Z
    nx = 150
    verts, faces = [], []
    for i in range(nx + 1):
        x = L * i / nx
        for (y, z) in ((-b / 2, -e / 2), (b / 2, -e / 2), (b / 2, e / 2), (-b / 2, e / 2)):
            verts.append((x, y, z))
    for i in range(nx):
        for k in range(4):
            a, bb = 4 * i + k, 4 * i + (k + 1) % 4
            faces.append((a, bb, bb + 4, a + 4))
    faces.append((3, 2, 1, 0))
    faces.append(tuple(4 * nx + k for k in range(4)))
    mesh = bpy.data.meshes.new("Lame")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    lame = bpy.data.objects.new("Lame", mesh)
    bpy.context.collection.objects.link(lame)
    lame.data.materials.append(m_lame)

    # Déformées modales (encastrée-libre), normalisées à 1 en bout
    def mode(bl, sigma):
        def phi(xi):
            return math.cosh(bl * xi) - math.cos(bl * xi) - sigma * (math.sinh(bl * xi) - math.sin(bl * xi))
        bout = phi(1.0)
        return lambda xi: phi(xi) / bout

    modes = {"Mode1": mode(1.8751, 0.7341), "Mode2": mode(4.6941, 1.0185)}
    unite = 0.01  # une clé de forme = 1 cm de flèche en bout
    lame.shape_key_add(name="Repos")
    for nom, phi in modes.items():
        cle = lame.shape_key_add(name=nom)
        cle.slider_min, cle.slider_max = -10.0, 10.0
        for v, pt in zip(mesh.vertices, cle.data):
            pt.co = (v.co.x, v.co.y, v.co.z + unite * phi(v.co.x / L))

    # Étau à gauche (cache l'encastrement), fond, caméra, lumière
    boite("Etau", (0.06, 0.05, 0.08), (-0.028, 0, 0), m_etau)
    fond(0.08, 0.0, m_fond)
    distance = camera(0.38, 50.0, (L / 2 + 0.005, 0.0))
    lumiere_surface((0.15, -0.6, 0.3), (60, 0, 0), 1.5, 5.0)
    monde((1, 1, 1), 0.5)
    reglages_rendu(resolution, fps, couleur=False, flou=0.2, echantillons=16)

    # Mouvement : superposition des deux modes amortis
    cles = lame.data.shape_keys.key_blocks
    for k in range(n):
        t = k / fps
        for nom, f, z, a in (("Mode1", f1, zeta1, a1), ("Mode2", f2, zeta2, a2)):
            w = 2 * math.pi * f
            cles[nom].value = a * math.exp(-z * w * t) * math.cos(w * math.sqrt(1 - z * z) * t) / unite
            cles[nom].keyframe_insert("value", frame=k + 1)

    mpp = (distance - b / 2) * 36.0 / 50.0 / resolution[0]
    infos = {
        "fps": fps,
        "metres_par_pixel": mpp,
        "source": "Vidéo synthétique (Blender) : lame encastrée en vibration de flexion",
        "physique": {
            "longueur_m": L, "epaisseur_m": e,
            "frequence_mode1_Hz": f1, "frequence_mode2_Hz": f2,
            "amortissement_mode1": zeta1, "amortissement_mode2": zeta2,
            "fleche_initiale_mode1_m": a1, "fleche_initiale_mode2_m": a2,
        },
    }
    return n, infos


# --------------------------------------------------------------------------
# Scène 2 : pendule à boule rouge devant un mur clair
# --------------------------------------------------------------------------
def scene_pendule(n_max):
    resolution, fps, duree = (640, 360), 60, 8.0
    L, R = 0.25, 0.018  # longueur pivot-centre de la boule, rayon de la boule
    m_tige, m_boule = 0.010, 0.200
    theta0, zeta = math.radians(ANGLE), 0.002
    n = int(round(duree * fps))

    I = m_tige * L**2 / 3 + m_boule * (2 / 5 * R**2 + L**2)
    m = m_tige + m_boule
    d = (m_tige * L / 2 + m_boule * L) / m
    omega0 = math.sqrt(m * G * d / I)
    thetas = rk4_pendule(theta0, omega0, zeta, fps, n)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pivot_z = 1.0
    m_fond = materiau("Fond", (0.85, 0.84, 0.80), rugosite=0.9,
                      texture_bruit=((0.80, 0.79, 0.75), (0.90, 0.89, 0.86), 5.0))
    m_tige_ = materiau("Tige", (0.7, 0.7, 0.72), rugosite=0.3, metal=1.0)
    m_rouge = materiau("Rouge", (0.75, 0.02, 0.02), rugosite=0.35)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, pivot_z))
    pivot = bpy.context.active_object
    cylindre("Tige", 0.002, L - R, (0, 0, pivot_z - (L - R) / 2), "Z", m_tige_, parent=pivot, sommets=24)
    sphere("Boule", R, (0, 0, pivot_z - L), m_rouge, parent=pivot)

    recul = 0.06
    fond(recul, pivot_z - L, m_fond)

    if ANGLE <= 20:
        distance = camera(0.32, 50.0, (0.0, pivot_z - L + 0.015))
    else:  # grande amplitude : cadrage plus large pour garder la boule dans le champ
        distance = camera(0.62, 50.0, (0.0, pivot_z - 0.15))
    lumiere_surface((-0.2, -0.6, pivot_z - L + 0.4), (55, 0, -15), 1.2, 6.0)
    monde((1, 1, 1), 0.45)
    reglages_rendu(resolution, fps, couleur=True, flou=0.3)

    for k, th in enumerate(thetas, start=1):
        pivot.rotation_euler = (0.0, th, 0.0)
        pivot.keyframe_insert("rotation_euler", index=1, frame=k)

    mpp = distance * 36.0 / 50.0 / resolution[0]
    f0 = omega0 / (2 * math.pi)
    # Période exacte sans amortissement : T = 4 K(k) / omega0, k = sin(theta0 / 2), K par moyenne arithmético-géométrique
    a_, b_ = 1.0, math.cos(theta0 / 2)
    for _ in range(30):
        a_, b_ = (a_ + b_) / 2, math.sqrt(a_ * b_)
    periode = 4 * (math.pi / (2 * a_)) / omega0
    infos = {
        "fps": fps,
        "metres_par_pixel": mpp,
        "source": f"Vidéo synthétique (Blender) : pendule à boule rouge, amplitude {ANGLE:g}°",
        "physique": {
            "longueur_m": L, "theta0_deg": math.degrees(theta0), "taux_amortissement": zeta,
            "frequence_petites_oscillations_Hz": f0,
            "periode_amplitude_theta0_s": periode,
        },
    }
    return n, infos


# --------------------------------------------------------------------------
# Scène 3 : pendule cycloïdal de Huygens
# --------------------------------------------------------------------------
def scene_cycloide(n_max):
    """Joues : cycloïdes C(u) = (a(u - sin u), -a(1 - cos u)), u dans [-pi, pi], de point de rebroussement
    au pivot. Fil de longueur 4a : enroulé sur la joue de 0 à u, puis tendu selon la tangente
    T(u) = (sin(u/2), -cos(u/2)) sur une longueur 4a cos(u/2). La masse décrit la cycloïde
    B(u) = (a(u + sin u), -a(3 + cos u)) et son abscisse curviligne depuis le point bas vaut
    s = 4a sin(u/2). L'équation du mouvement s'écrit exactement s'' = -(g / 4a) s : oscillations
    harmoniques, de période 2 pi sqrt(4a / g) quelle que soit l'amplitude (isochronisme)."""
    resolution, fps, duree = (854, 480), 60, 4.0
    a = 0.10  # paramètre de la cycloïde (m) : fil de longueur 4a = 0.40 m
    R = 0.022  # rayon de la masse
    s0_relatif, zeta = AMPLITUDE, 0.004  # amplitude initiale (fraction de 4a), amortissement
    n = int(round(duree * fps))
    omega = math.sqrt(G / (4 * a))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pivot_z = 1.0
    m_fond = materiau("Fond", (0.55, 0.6, 0.66), rugosite=0.9,
                      texture_bruit=((0.42, 0.47, 0.53), (0.62, 0.66, 0.70), 6.0))
    m_joue = materiau("Joue", (0.30, 0.19, 0.07), rugosite=0.6)  # bois clair, de teinte voisine du laiton
    m_support = materiau("Support", (0.05, 0.05, 0.06), rugosite=0.4)
    m_fil = materiau("Fil", (0.95, 0.95, 0.92), rugosite=0.8)
    m_masse = materiau("Masse", (0.62, 0.42, 0.16), rugosite=0.45, metal=0.5)  # laiton

    def C(u):
        return a * (u - math.sin(u)), -a * (1 - math.cos(u))

    # Joues : plaques au-dessus de chaque arc de cycloïde, juste derrière le fil
    u_max, haut = 0.97 * math.pi, 0.03
    for signe, nom in ((1, "JoueDroite"), (-1, "JoueGauche")):
        arc = [C(signe * u_max * i / 80) for i in range(81)]
        x_fin = arc[-1][0]
        contour = [(x, pivot_z + z) for x, z in arc] + [(x_fin, pivot_z + haut), (0.0, pivot_z + haut)]
        if signe < 0:
            contour = contour[::-1]
        plaque(nom, contour, 0.012, 0.004, m_joue)
    boite("Support", (0.9, 0.03, 0.03), (0, 0.01, pivot_z + haut + 0.015), m_support)

    # Fil : courbe poly dont les points sont animés (partie enroulée + partie tendue)
    n_pts = 60
    courbe = bpy.data.curves.new("Fil", "CURVE")
    courbe.dimensions = "3D"
    courbe.bevel_depth = 0.0012
    courbe.bevel_resolution = 3
    spline = courbe.splines.new("POLY")
    spline.points.add(n_pts - 1)
    fil = bpy.data.objects.new("Fil", courbe)
    bpy.context.collection.objects.link(fil)
    fil.data.materials.append(m_fil)

    masse = sphere("Masse", R, (0, 0, pivot_z - 4 * a), m_masse)

    recul = 0.12
    fond(recul, pivot_z - 2 * a, m_fond)
    largeur = 0.95
    distance = camera(largeur, 35.0, (0.0, pivot_z - 0.22))
    lumiere_surface((-0.6, -1.2, pivot_z + 0.6), (55, 0, -25), 0.8, 40.0)
    monde((0.9, 0.93, 1.0), 0.2)
    reglages_rendu(resolution, fps, couleur=True, flou=0.5)

    positions = []
    for k in range(n):
        t = k / fps
        s = s0_relatif * 4 * a * math.exp(-zeta * omega * t) * math.cos(omega * math.sqrt(1 - zeta**2) * t)
        u = 2 * math.asin(s / (4 * a))
        cx, cz = C(u)
        libre = 4 * a * math.cos(u / 2)
        bx, bz = cx + libre * math.sin(u / 2), cz - libre * math.cos(u / 2)
        positions.append((bx, bz))
        # Points du fil : n_pts - 1 sur la joue (de 0 à u), le dernier au centre de la masse
        for i in range(n_pts - 1):
            px, pz = C(u * i / (n_pts - 2))
            spline.points[i].co = (px, 0.0, pivot_z + pz, 1.0)
            spline.points[i].keyframe_insert("co", frame=k + 1)
        spline.points[n_pts - 1].co = (bx, 0.0, pivot_z + bz, 1.0)
        spline.points[n_pts - 1].keyframe_insert("co", frame=k + 1)
        masse.location = (bx, 0.0, pivot_z + bz)
        masse.keyframe_insert("location", frame=k + 1)

    mpp = (distance - R) * 36.0 / 35.0 / resolution[0]
    infos = {
        "fps": fps,
        "metres_par_pixel": mpp,
        "source": f"Vidéo synthétique (Blender) : pendule cycloïdal de Huygens, amplitude {round(100 * s0_relatif)} % du maximum",
        "physique": {
            "parametre_cycloide_a_m": a, "longueur_fil_m": 4 * a,
            "amplitude_initiale_abscisse_curviligne_m": s0_relatif * 4 * a,
            "taux_amortissement": zeta,
            "frequence_Hz": omega / (2 * math.pi),
            "periode_s": 2 * math.pi / omega,
        },
    }
    return n, infos


SCENES = {"poutre": scene_poutre, "pendule": scene_pendule, "cycloide": scene_cycloide}


def main():
    nom, sortie, n_max, sans_rendu = lire_arguments()
    n, infos = SCENES[nom](n_max)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, n_max or n

    # Enregistrement de la scène animée (ouvrable dans Blender)
    blend = Path(__file__).resolve().parent / "blend" / f"{sortie.name}.blend"
    blend.parent.mkdir(exist_ok=True)
    scene.render.filepath = "//rendus/frame_"  # chemin relatif au .blend, pour un rendu depuis l'interface
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    print(f"Scène enregistrée : {blend}")
    if sans_rendu:
        return
    sortie.mkdir(parents=True, exist_ok=True)
    for vieille in sortie.glob("frame_*.png"):
        vieille.unlink()
    scene.render.filepath = str(sortie / "frame_")
    bpy.ops.render.render(animation=True)
    (sortie / "parametres.json").write_text(json.dumps(infos, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(infos, indent=2, ensure_ascii=False))


main()
