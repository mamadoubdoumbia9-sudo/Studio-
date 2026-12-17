"""RÉALITÉ DÉCHIRÉE — Studio photo, éclairage, caméras (étapes H)."""
import bpy, math, bmesh
from mathutils import Vector
from scommon import (ensure_collections, add_camera, add_area_light, point_at,
                     assign, smooth_angle, new_obj, mesh_from_bm, log)

def build_studio(mats):
    ensure_collections()

    # --- cyclorama: sol + fond courbe --------------------------------------
    bm = bmesh.new()
    # profil (y, z) dans le plan transversal: sol venu jusqu'au fond, remonté en mur
    # on place le fond en -Y (le long de l'axe Y négatif? non: le fond derrière la voiture = -X)
    # disposition: sol XY, mur arrière à x = -9, courbure vers le haut
    xs = []
    x = 14.0
    while x > -9.0:
        xs.append(x)
        x -= 1.0
    # courbe de raccord entre x=-6.5 (début du rayon) et le mur vertical x=-9
    prof = []
    R = 4.0
    z_floor = 0.0
    # points du profil (x, z)
    prof.append((14.0, 0.0))
    prof.append((-5.0, 0.0))
    for i in range(1, 13):
        a = (i / 12.0) * math.pi / 2
        prof.append((-5.0 - R * math.sin(a), R * (1 - math.cos(a))))
    prof.append((-9.0, 14.0))
    # largeur: y -11 .. 11
    rows = []
    for (px, pz) in prof:
        v0 = bm.verts.new((px, -11.0, pz))
        v1 = bm.verts.new((px, 11.0, pz))
        rows.append((v0, v1))
    for i in range(len(rows) - 1):
        a0, a1 = rows[i]
        b0, b1 = rows[i + 1]
        try:
            bm.faces.new((a0, a1, b1, b0))
        except ValueError:
            pass
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    vol = sum(f.calc_center_median().dot(f.normal) for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    cyc = mesh_from_bm("STUDIO_Cyclorama", bm, "12_STUDIO")
    assign(cyc, mats["floor"])
    smooth_angle(cyc, 80)

    # mur du fond (le reste du fond, plan vertical sombre) — séparé
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-9.0, -11, 14), (-9.0, 11, 14), (-9.0, 11, 0), (-9.0, -11, 0))]
    bm.faces.new(v)
    bm.normal_update()
    wall = mesh_from_bm("STUDIO_BackWall", bm, "12_STUDIO")
    assign(wall, mats["backdrop"])
    smooth_angle(wall, 80)

    # murs latéraux sombres (contrôle des reflets)
    for sy in (1, -1):
        bm = bmesh.new()
        pts = [(-9.0, sy * 11, 14), (14.0, sy * 11, 14), (14.0, sy * 11, 0), (-9.0, sy * 11, 0)]
        v = [bm.verts.new(p) for p in (pts if sy > 0 else list(reversed(pts)))]
        bm.faces.new(v)
        bm.normal_update()
        w = mesh_from_bm(f"STUDIO_SideWall_{'L' if sy>0 else 'R'}", bm, "12_STUDIO")
        assign(w, mats["backdrop"])
        smooth_angle(w, 80)

    # --- éclairage studio ---------------------------------------------------
    # key: grande nappe overhead longue
    add_area_light("LIGHT_Key_Top", (0.5, 0, 6.2), (2.2, 0, 0.6), 6.4, 2.8, 1250, (1.0, 0.985, 0.97))
    # bandeau avant bas (signature sur la calandre)
    add_area_light("LIGHT_Front_Strip", (7.0, -1.5, 1.6), (1.5, 0, 0.55), 5.0, 1.1, 450, (0.95, 0.97, 1.0))
    # rim gauche / droit (séparer la carrosserie du fond)
    add_area_light("LIGHT_Rim_L", (0.0, 6.5, 3.0), (0.0, 0, 0.7), 5.5, 1.4, 450, (0.9, 0.94, 1.0))
    add_area_light("LIGHT_Rim_R", (-1.5, -6.5, 3.2), (-0.5, 0, 0.7), 5.5, 1.4, 450, (0.9, 0.94, 1.0))
    # remplissage plafond arrière (dévoiler l'arrière)
    add_area_light("LIGHT_Rear_Fill", (-5.5, 1.0, 3.6), (-1.8, 0, 0.7), 3.5, 2.0, 380, (0.95, 0.96, 1.0))
    # petit éclairage ciblé sur le studio (fond)
    add_area_light("LIGHT_Backdrop", (-6.5, 0, 7.5), (-9.0, 0, 6.0), 6.0, 4.0, 300, (0.85, 0.88, 0.95))

    # --- lumière intérieure (habitacle lisible) -----------------------------
    add_area_light("LIGHT_Interior", (0.0, 0, 1.12), (0.35, 0, 0.6), 0.8, 0.4, 6,
                   (1.0, 0.97, 0.92))

    # --- world très sombre --------------------------------------------------
    w = bpy.context.scene.world
    if w is None:
        w = bpy.data.worlds.new("World")
        bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.012, 0.013, 0.016, 1)
        bg.inputs[1].default_value = 1.0

    # --- caméras (étape H) --------------------------------------------------
    cams = {}
    cams["CAMERA_01_FRONT_3Q"] = add_camera("CAMERA_01_FRONT_3Q", (6.7, -5.4, 1.85), (0.25, 0, 0.5), lens=50)
    cams["CAMERA_02_REAR_3Q"] = add_camera("CAMERA_02_REAR_3Q", (-6.5, 5.4, 1.85), (-0.45, 0, 0.55), lens=50)
    cams["CAMERA_03_SIDE"] = add_camera("CAMERA_03_SIDE", (0.1, 9.2, 0.9), (0.1, 0, 0.62), lens=58)
    cams["CAMERA_04_FRONT"] = add_camera("CAMERA_04_FRONT", (7.9, 0.0, 1.0), (0.5, 0, 0.55), lens=65)
    cams["CAMERA_05_REAR"] = add_camera("CAMERA_05_REAR", (-7.7, 0.0, 1.1), (-0.9, 0, 0.6), lens=65)
    cams["CAMERA_06_TOP"] = add_camera("CAMERA_06_TOP", (2.3, -1.7, 8.6), (0.1, 0.0, 0.45), lens=52)
    cams["CAMERA_07_WHEEL_CLOSEUP"] = add_camera("CAMERA_07_WHEEL_CLOSEUP", (3.05, 3.15, 0.72), (1.45, 0.85, 0.36), lens=85)
    cams["CAMERA_08_BODY_CLOSEUP"] = add_camera("CAMERA_08_BODY_CLOSEUP", (1.1, 2.9, 1.45), (0.1, 0.85, 0.72), lens=95)
    cams["CAMERA_09_INTERIOR"] = add_camera("CAMERA_09_INTERIOR", (-0.35, -0.45, 1.06), (0.75, 0.25, 0.78), lens=21)

    log("studio + caméras OK:", len(cams))
    return cams
