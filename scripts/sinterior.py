"""RÉALITÉ DÉCHIRÉE — Habitacle: sièges, bord, volant, console, écrans (étape D)."""
import bpy, math, bmesh
from mathutils import Vector, Matrix
from scommon import (new_obj, mesh_from_bm, assign, smooth_angle, bevel_mod,
                     ensure_collections, log, make_box, make_cyl)

def _box(name, center, size, col="07_INTERIOR", rot=(0, 0, 0)):
    from scommon import make_box
    return make_box(name, center, size, col_name=col, rot=rot)

def _quad(name, pts, col="07_INTERIOR"):
    """Quad (4 points, sens horaire vu de l'extérieur) -> objet."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new(vs)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    # orienter la normale vers l'extérieur approx: (pt0->pt1) x (pt1->pt2)
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[1]))
    f = bm.faces[0]
    if f.normal.dot(n) < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    return mesh_from_bm(name, bm, col)

def _rounded_box(name, center, size, col, bevel=0.012):
    ob = _box(name, center, size, col)
    bevel_mod(ob, bevel, 0.8, 2)
    return ob

# ----------------------------------------------------------------------------
def _lbox(name, size, loc, col="07_INTERIOR", rot=(0, 0, 0), bevel=0.0):
    """Boîte dont la géométrie est locale (origine au centre) -> rotation sûre."""
    ob = make_box(name, (0, 0, 0), size, col_name=col, rot=rot)
    ob.location = loc
    if bevel:
        bevel_mod(ob, bevel, 0.8, 2)
    return ob

def build_seat(tag, y_center, mats):
    """Siège-baquet avec appuie-tête, bolsters, fentes de harnais."""
    # coussin (avec bolsters)
    cushion = _lbox(f"SEAT_{tag}_Cushion", (0.56, 0.42, 0.13), (0.13, y_center, 0.315),
                    bevel=0.02)
    assign(cushion, mats["alcantara"])
    smooth_angle(cushion, 50)
    for sy in (1, -1):
        b = _lbox(f"SEAT_{tag}_CushionBolster_{'L' if sy>0 else 'R'}",
                  (0.56, 0.09, 0.15), (0.13, y_center + sy * 0.20, 0.355), bevel=0.02)
        assign(b, mats["leather"])
        smooth_angle(b, 50)

    # dossier incliné (~24°) — pivot au bas du dossier
    ang = math.radians(24)
    R = Matrix.Rotation(ang, 4, 'Y')
    pivot = Vector((-0.16, y_center, 0.34))
    c0 = Vector((-0.14, y_center, 0.575))
    back = _lbox(f"SEAT_{tag}_Backrest", (0.14, 0.42, 0.56),
                 tuple(pivot + R @ (c0 - pivot)), rot=(0, ang, 0), bevel=0.02)
    assign(back, mats["alcantara"])
    smooth_angle(back, 50)
    for sy in (1, -1):
        c1 = Vector((-0.14, y_center + sy * 0.20, 0.575))
        b = _lbox(f"SEAT_{tag}_BackBolster_{'L' if sy>0 else 'R'}",
                  (0.16, 0.09, 0.56), tuple(pivot + R @ (c1 - pivot)),
                  rot=(0, ang, 0), bevel=0.02)
        assign(b, mats["leather"])
        smooth_angle(b, 50)

    # appuie-tête
    c2 = Vector((-0.30, y_center, 0.845))
    head = _lbox(f"SEAT_{tag}_Headrest", (0.13, 0.26, 0.15),
                 tuple(pivot + R @ (c2 - pivot)), rot=(0, ang, 0), bevel=0.025)
    assign(head, mats["leather"])
    smooth_angle(head, 50)

    # fentes de harnais (découpes dans le dossier)
    for sy in (1, -1):
        cut = make_box(f"_cut_{tag}_{sy}", (0, 0, 0), (0.30, 0.05, 0.045),
                       col_name="11_MATERIALS_SUPPORT", rot=(0, ang, 0))
        cut.location = tuple(pivot + R @ (Vector((-0.09, y_center + sy * 0.11, 0.70)) - pivot))
        from scommon import bool_cut
        bool_cut(back, cut)
    # ceintures-épaules
    for sy in (1, -1):
        strap = _lbox(f"SEAT_{tag}_Harness_{'L' if sy>0 else 'R'}",
                      (0.015, 0.05, 0.44), (0.0, y_center + sy * 0.11, 0.52),
                      rot=(0, math.radians(-18), 0))
        assign(strap, mats["belt"])
        smooth_angle(strap, 60)
    buckle = _lbox(f"SEAT_{tag}_Buckle", (0.07, 0.09, 0.05), (0.10, y_center, 0.38),
                   bevel=0.006)
    assign(buckle, mats["alu"])
    # pieds du siège
    for dx in (0.32, -0.10):
        leg = _lbox(f"SEAT_{tag}_Leg_{dx}", (0.05, 0.30, 0.10), (dx, y_center, 0.22))
        assign(leg, mats["plastic_matte"])
    return cushion

# ----------------------------------------------------------------------------
def build_interior(mats):
    ensure_collections()

    # --- tapis de sol / bac -------------------------------------------------
    floor = _box("INTERIOR_FloorMat", (-0.15, 0, 0.172), (1.44, 1.52, 0.018), "07_INTERIOR")
    assign(floor, mats["alcantara"])
    smooth_angle(floor, 60)

    # --- cloison arrière ----------------------------------------------------
    bulk = _box("INTERIOR_RearBulkhead", (-0.88, 0, 0.52), (0.05, 1.56, 0.70), "07_INTERIOR")
    assign(bulk, mats["carbon"])
    smooth_angle(bulk, 50)
    bevel_mod(bulk, 0.01, 0.8, 2)

    # --- sièges -------------------------------------------------------------
    build_seat("Driver", 0.375, mats)
    build_seat("Passenger", -0.375, mats)

    # --- tableau de bord ----------------------------------------------------
    # corps principal sous le pare-brise
    dash = _box("INTERIOR_Dashboard", (0.53, 0, 0.66), (0.24, 1.54, 0.30), "07_INTERIOR",
                rot=(0, math.radians(-8), 0))
    assign(dash, mats["alcantara"])
    smooth_angle(dash, 50)
    bevel_mod(dash, 0.02, 0.8, 3)
    # bande carbone
    trim = _box("INTERIOR_DashCarbonTrim", (0.475, 0, 0.615), (0.05, 1.50, 0.075),
                "07_INTERIOR", rot=(0, math.radians(-8), 0))
    assign(trim, mats["carbon"])
    smooth_angle(trim, 50)
    bevel_mod(trim, 0.008, 0.8, 2)
    # coiffe derrière volant (binnacle)
    binn = _lbox("INTERIOR_Binnacle", (0.22, 0.46, 0.10), (0.50, 0.375, 0.80),
                 rot=(0, math.radians(-22), 0), bevel=0.015)
    assign(binn, mats["alcantara"])
    smooth_angle(binn, 50)
    # écran cluster (vers le conducteur)
    scr_c = _quad("SCREEN_Cluster",
                  [(0.415, 0.375 - 0.185, 0.745), (0.415, 0.375 + 0.185, 0.745),
                   (0.415 + 0.055, 0.375 + 0.185, 0.825), (0.415 + 0.055, 0.375 - 0.185, 0.825)],
                  "07_INTERIOR")
    assign(scr_c, mats["screen_cluster"])
    # écran central tactile (face conducteur/passager)
    scr_z = _quad("SCREEN_Center",
                  [(0.40, 0.15, 0.36), (0.40, -0.15, 0.36),
                   (0.40, -0.15, 0.60), (0.40, 0.15, 0.60)], "07_INTERIOR")
    assign(scr_z, mats["screen_center"])
    # bords d'écrans (bezels)
    for nm, pts in ((("SCREEN_Center_Bezel",
                      [(0.405, 0.165, 0.345), (0.405, -0.165, 0.345),
                       (0.405, -0.165, 0.615), (0.405, 0.165, 0.615)])),):
        bz = _quad(nm, pts, "07_INTERIOR")
        assign(bz, mats["plastic_gloss"])
        smooth_angle(bz, 60)
    # aérations
    for i, yy in enumerate((0.60, 0.17, -0.17, -0.60)):
        v = _box(f"INTERIOR_Vent_{i}", (0.435, yy, 0.66), (0.05, 0.16, 0.05), "07_INTERIOR",
                 rot=(0, math.radians(-8), 0))
        assign(v, mats["grille"])
        bevel_mod(v, 0.005, 0.8, 2)

    # --- volant (objet3D réel) ---------------------------------------------
    build_steering(mats)

    # --- console centrale ---------------------------------------------------
    tun = _box("INTERIOR_CenterTunnel", (-0.10, 0, 0.30), (1.05, 0.28, 0.28), "07_INTERIOR")
    assign(tun, mats["alcantara"])
    bevel_mod(tun, 0.02, 0.8, 3)
    smooth_angle(tun, 50)
    ctop = _box("INTERIOR_TunnelCarbonTop", (-0.10, 0, 0.445), (1.02, 0.26, 0.03),
                "07_INTERIOR")
    assign(ctop, mats["carbon"])
    bevel_mod(ctop, 0.008, 0.8, 2)
    smooth_angle(ctop, 50)
    # sélecteur de vitesse + molette + boutons
    knob = _box("INTERIOR_GearSelector", (0.16, 0, 0.50), (0.12, 0.07, 0.10), "07_INTERIOR")
    assign(knob, mats["plastic_gloss"])
    bevel_mod(knob, 0.012, 0.8, 3)
    dial = _box("INTERIOR_RotaryDial", (0.02, 0, 0.47), (0.07, 0.07, 0.03), "07_INTERIOR")
    assign(dial, mats["alu"])
    bevel_mod(dial, 0.008, 0.8, 2)
    for i in range(4):
        bt = _box(f"INTERIOR_Button_{i}", (-0.14 - i * 0.10, 0, 0.468), (0.055, 0.055, 0.02),
                  "07_INTERIOR")
        assign(bt, mats["plastic_gloss"])
        bevel_mod(bt, 0.005, 0.8, 2)
    # accoudoir central
    arm = _rounded_box("INTERIOR_Armrest", (-0.42, 0, 0.50), (0.36, 0.24, 0.07),
                       "07_INTERIOR", 0.02)
    assign(arm, mats["leather"])
    smooth_angle(arm, 50)

    # --- pédales (côté conducteur) -----------------------------------------
    for i, (yy, zz, h) in enumerate(((0.44, 0.36, 0.16), (0.33, 0.40, 0.13))):
        pd = _box(f"INTERIOR_Pedal_{i}", (0.575, yy, zz), (0.02, 0.075, h),
                  "07_INTERIOR", rot=(0, math.radians(-18), 0))
        assign(pd, mats["alu"])
        bevel_mod(pd, 0.004, 0.8, 2)
    # marchepied
    fp = _box("INTERIOR_Footrest", (0.56, 0.56, 0.28), (0.02, 0.11, 0.14), "07_INTERIOR",
              rot=(0, math.radians(-25), 0))
    assign(fp, mats["alu"])

    # --- cartes de porte intérieures ---------------------------------------
    for sy in (1, -1):
        card = _box(f"INTERIOR_DoorCard_{'L' if sy>0 else 'R'}",
                    (-0.05, sy * 0.775, 0.56), (1.06, 0.03, 0.36), "07_INTERIOR")
        assign(card, mats["alcantara"])
        bevel_mod(card, 0.01, 0.8, 2)
        smooth_angle(card, 50)
        ins = _box(f"INTERIOR_DoorCardCarbon_{'L' if sy>0 else 'R'}",
                   (0.12, sy * 0.757, 0.66), (0.55, 0.012, 0.10), "07_INTERIOR")
        assign(ins, mats["carbon"])
        bevel_mod(ins, 0.005, 0.8, 2)
        arm2 = _box(f"INTERIOR_DoorArmrest_{'L' if sy>0 else 'R'}",
                    (-0.12, sy * 0.745, 0.50), (0.42, 0.06, 0.07), "07_INTERIOR")
        assign(arm2, mats["leather"])
        bevel_mod(arm2, 0.012, 0.8, 2)
        hnd = _box(f"INTERIOR_DoorHandle_{'L' if sy>0 else 'R'}",
                   (0.28, sy * 0.755, 0.60), (0.13, 0.02, 0.035), "07_INTERIOR")
        assign(hnd, mats["alu"])
        bevel_mod(hnd, 0.005, 0.8, 2)

    # --- rétroviseur intérieur ---------------------------------------------
    mnt = _box("INTERIOR_MirrorMount", (0.36, 0, 1.01), (0.06, 0.04, 0.05), "07_INTERIOR")
    assign(mnt, mats["plastic_matte"])
    mir = _box("INTERIOR_RearviewMirror", (0.315, 0, 0.99), (0.03, 0.24, 0.07), "07_INTERIOR",
               rot=(0, math.radians(8), 0))
    assign(mir, mats["plastic_gloss"])
    bevel_mod(mir, 0.01, 0.8, 2)
    face = _quad("INTERIOR_MirrorFace",
                 [(0.30, -0.11, 0.955), (0.30, 0.11, 0.955),
                  (0.30, 0.11, 1.025), (0.30, -0.11, 1.025)], "07_INTERIOR")
    assign(face, mats["screen_off"])

    # --- pédalier / structure visible sous le bord --------------------------
    # (colonne de direction)
    col = None
    try:
        from scommon import rod as _rod
        col = _rod("INTERIOR_SteeringColumn", (0.60, 0.375, 0.56), (0.455, 0.375, 0.645),
                   0.022, col="07_INTERIOR")
        if col:
            assign(col, mats["alu"])
    except Exception as e:
        print("colonne:", e)
    log("habitacle construit — objets:", sum(1 for o in bpy.data.objects
                                             if o.name.startswith(("SEAT", "INTERIOR", "SCREEN"))))

# ----------------------------------------------------------------------------
def build_steering(mats):
    """Volant: jante torique, rayons, moyeu, palettes de marche."""
    cx, cy, cz = 0.455, 0.375, 0.645        # centre du volant
    tilt = math.radians(66)                 # inclinaison (colonne vers le bas)
    # jante: torus dans le plan local XY (axe Z), aplatie en bas (D-shape)
    R, r = 0.165, 0.020
    bm = bmesh.new()
    seg_u, seg_v = 40, 16
    grid = []
    for i in range(seg_u):
        u = 2 * math.pi * i / seg_u
        row = []
        for j in range(seg_v):
            v = 2 * math.pi * j / seg_v
            x = (R + r * math.cos(v)) * math.cos(u)
            y = (R + r * math.cos(v)) * math.sin(u)
            z = r * math.sin(v)
            # aplatissement du bas (D)
            if y < -R + 0.045:
                y = -R + 0.045 + (y - (-R + 0.045)) * 0.25
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(seg_u):
        i2 = (i + 1) % seg_u
        for j in range(seg_v):
            j2 = (j + 1) % seg_v
            try:
                bm.faces.new((grid[i][j], grid[i][j2], grid[i2][j2], grid[i2][j]))
            except ValueError:
                pass
    bm.normal_update()
    rim = mesh_from_bm("STEERING_Rim", bm, "07_INTERIOR")
    assign(rim, mats["leather"])
    smooth_angle(rim, 70)

    # rayons (3: gauche, droite, bas)
    for (ang, w, l) in ((0, 0.05, 0.13), (math.pi, 0.05, 0.13), (-math.pi / 2, 0.06, 0.13)):
        sp = None
        bx = math.cos(ang) * (R - l / 2)
        by = math.sin(ang) * (R - l / 2)
        from scommon import make_box as _mb
        sp = _mb(f"STEERING_Spoke_{int(math.degrees(ang))}", (bx, by, 0),
                 (l if abs(math.cos(ang)) > 0.5 else w,
                  w if abs(math.cos(ang)) > 0.5 else l, 0.035),
                 col_name="07_INTERIOR", rot=(0, 0, ang))
        assign(sp, mats["carbon"])
        bevel_mod(sp, 0.006, 0.8, 2)
        smooth_angle(sp, 50)
        sp.parent = rim

    # moyeu
    hub = None
    from scommon import make_cyl as _mc
    hub = _mc("STEERING_Hub", 0.058, 0.045, (0, 0, 0.01), axis='Z', col_name="07_INTERIOR",
              verts=32)
    assign(hub, mats["plastic_gloss"])
    smooth_angle(hub, 60)
    hub.parent = rim
    emb = _mc("STEERING_Emblem", 0.026, 0.012, (0, 0, 0.035), axis='Z',
              col_name="07_INTERIOR", verts=32)
    assign(emb, mats["led_blue"])
    smooth_angle(emb, 60)
    emb.parent = rim
    # boutons de volant
    from scommon import make_box as _mb
    for (bx2, by2) in ((0.09, 0.02), (-0.09, 0.02), (0.07, -0.05), (-0.07, -0.05)):
        bt = _mb(f"STEERING_Button_{bx2}_{by2}", (bx2, by2, 0.022), (0.035, 0.028, 0.014),
                 col_name="07_INTERIOR")
        assign(bt, mats["plastic_gloss"])
        bevel_mod(bt, 0.004, 0.8, 2)
        bt.parent = rim
    # palettes de marche (derrière)
    for sy in (1, -1):
        pd = _mb(f"STEERING_Paddle_{'L' if sy>0 else 'R'}",
                 (0.02, sy * 0.13, -0.045), (0.10, 0.03, 0.015),
                 col_name="07_INTERIOR", rot=(0, 0, math.radians(sy * 12)))
        assign(pd, mats["alu"])
        bevel_mod(pd, 0.004, 0.8, 2)
        pd.parent = rim

    # placement final: le volant regarde le conducteur
    rim.location = (cx, cy, cz)
    rim.rotation_euler = (tilt, 0, math.radians(90))
    # (le torus local XY -> après rot: face du volant vers le conducteur)
    return rim
