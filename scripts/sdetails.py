"""RÉALITÉ DÉCHIRÉE — Détails extérieurs: feux, grilles, aileron, diffuseur... (étape E)."""
import bpy, math, bmesh
from mathutils import Vector, Matrix
from scommon import (new_obj, mesh_from_bm, assign, smooth_angle, bevel_mod,
                     ensure_collections, log, make_box, make_cyl, bool_cut, box_boolean)

def _box(name, center, size, col, rot=(0, 0, 0)):
    return make_box(name, center, size, col_name=col, rot=rot)

def grille_bars(name, center, size, n, bar, col, axis='X'):
    """Grille réelle: n barreaux fins dans une boîte."""
    bm = bmesh.new()
    cx, cy, cz = center
    sx, sy, sz = size
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        if axis == 'X':       # barreaux verticaux vus de face X: variennent en Y
            c = (cx, cy + t * sy, cz)
            s = (bar, bar, sz)
        elif axis == 'Y':
            c = (cx + t * sx, cy, cz)
            s = (sx, bar, sz)
        else:                 # 'Z': barreaux horizontaux
            c = (cx, cy, cz + t * sz)
            s = (sx, sy, bar)
        tmp = make_box(f"_b{i}", c, s, col_name="11_MATERIALS_SUPPORT")
        bm.from_mesh(tmp.data)
        bpy.data.objects.remove(tmp, do_unlink=True)
    return mesh_from_bm(name, bm, col)

# ----------------------------------------------------------------------------
def build_details(mats):
    ensure_collections()
    front(mats)
    rear(mats)
    sides(mats)
    log("détails construits")

# ----------------------------------------------------------------------------
def front(mats):
    # --- feux avant: logement + signature LED --------------------------------
    body_f = bpy.data.objects["PANEL_Bumper_Front"]
    for sy in (1, -1):
        tag = 'L' if sy > 0 else 'R'
        # découpe du logement dans le pare-chocs
        box_boolean(body_f, (2.145, sy * 0.70, 0.47), (0.31, 0.36, 0.12),
                    name=f"CUT_headlight_{tag}")
        # boitier intérieur sombre
        hb = _box(f"LIGHT_HeadlightHousing_{tag}", (2.16, sy * 0.70, 0.47),
                  (0.26, 0.32, 0.09), "09_LIGHTS")
        assign(hb, mats["plastic_matte"])
        bevel_mod(hb, 0.008, 0.8, 2)
        # signature lumineuse: bandeau principal + élément vertical
        led1 = _box(f"LIGHT_DRL_Bar_{tag}", (2.245, sy * 0.70, 0.485),
                    (0.02, 0.30, 0.022), "09_LIGHTS")
        assign(led1, mats["led_white"])
        led2 = _box(f"LIGHT_DRL_Vert_{tag}", (2.245, sy * 0.845, 0.455),
                    (0.02, 0.02, 0.075), "09_LIGHTS", rot=(math.radians(sy * 18), 0, 0))
        assign(led2, mats["led_blue"])
        # projecteur principal (lentille)
        lens = _box(f"LIGHT_Projector_{tag}", (2.235, sy * 0.575, 0.465),
                    (0.03, 0.07, 0.05), "09_LIGHTS")
        assign(lens, mats["screen_off"])
        bevel_mod(lens, 0.01, 0.8, 3)

    # --- grille centrale (barreaux réels) -----------------------------------
    g = grille_bars("FRONT_GrilleMain", (2.11, 0, 0.315), (0.02, 1.0, 0.20), 22, 0.011,
                    "02_FRONT_DETAILS", axis='Z')
    assign(g, mats["grille"])
    # filet de contour (cadre)
    fr = _box("FRONT_GrilleFrame", (2.13, 0, 0.315), (0.015, 1.04, 0.235), "02_FRONT_DETAILS")
    assign(fr, mats["plastic_gloss"])
    # ouïes latérales du pare-chocs (coins de la face avant)
    for sy in (1, -1):
        gv = grille_bars(f"FRONT_SideVent_{'L' if sy>0 else 'R'}",
                         (2.26, sy * 0.60, 0.335), (0.02, 0.21, 0.13), 5, 0.011,
                         "02_FRONT_DETAILS", axis='Z')
        assign(gv, mats["grille"])

    # --- ouïes du capot (lattes) --------------------------------------------
    for sy in (1, -1):
        for i in range(3):
            sl = _box(f"FRONT_HoodVentSlat_{'L' if sy>0 else 'R'}_{i}",
                      (1.44 + i * 0.09, sy * 0.30, 0.545), (0.05, 0.24, 0.014),
                      "02_FRONT_DETAILS", rot=(0, math.radians(-14), 0))
            assign(sl, mats["carbon"])
            bevel_mod(sl, 0.004, 0.8, 2)
    # créneau de custode
    for i in range(6):
        sl = _box(f"FRONT_CowlSlat_{i}", (0.85, -0.25 + i * 0.10, 0.795),
                  (0.22, 0.055, 0.012), "02_FRONT_DETAILS", rot=(0, math.radians(-8), 0))
        assign(sl, mats["grille"])
        bevel_mod(sl, 0.003, 0.8, 2)

    # --- canards aérodynamiques --------------------------------------------
    for sy in (1, -1):
        for k in range(2):
            cn = _box(f"AERO_Canard_{'L' if sy>0 else 'R'}_{k}",
                      (2.06 - k * 0.10, sy * (0.99 + k * 0.015), 0.30 - k * 0.075),
                      (0.16, 0.11, 0.012), "02_FRONT_DETAILS",
                      rot=(math.radians(sy * -14), math.radians(6), math.radians(sy * 8)))
            assign(cn, mats["carbon"])
            bevel_mod(cn, 0.003, 0.8, 2)
            smooth_angle(cn, 50)

    # --- séparateur: ailettes latérales -------------------------------------
    for sy in (1, -1):
        fl = _box(f"AERO_SplitterFence_{'L' if sy>0 else 'R'}",
                  (2.18, sy * 0.96, 0.115), (0.42, 0.015, 0.10), "02_FRONT_DETAILS",
                  rot=(0, math.radians(-10), 0))
        assign(fl, mats["carbon"])
        bevel_mod(fl, 0.003, 0.8, 2)
        smooth_angle(fl, 50)

# ----------------------------------------------------------------------------
def rear(mats):
    body_r = bpy.data.objects["PANEL_Bumper_Rear"]

    # --- bandeau de feux arrière (LED bleu électrique) -----------------------
    hb = _box("LIGHT_TailHousing", (-2.32, 0, 0.665), (0.16, 1.58, 0.115), "09_LIGHTS")
    assign(hb, mats["plastic_matte"])
    bevel_mod(hb, 0.01, 0.8, 2)
    bar = _box("LIGHT_TailBar", (-2.395, 0, 0.665), (0.03, 1.54, 0.075), "09_LIGHTS")
    assign(bar, mats["led_blue"])  # force réglée dans smaterials
    # ségments (détail)
    for sy in (1, -1):
        seg = _box(f"LIGHT_TailSegment_{'L' if sy>0 else 'R'}",
                   (-2.40, sy * 0.60, 0.665), (0.032, 0.30, 0.10), "09_LIGHTS")
        assign(seg, mats["led_white"])

    # --- grille moteur arrière ----------------------------------------------
    g = grille_bars("REAR_EngineGrille", (-2.36, 0, 0.485), (0.02, 1.24, 0.14), 18, 0.011,
                    "03_REAR_DETAILS", axis='Z')
    assign(g, mats["grille"])
    # ouïes supérieures du capot moteur
    for sy in (1, -1):
        box_boolean(bpy.data.objects["BODY_MainShell"],
                    (-1.42, sy * 0.42, 0.87), (0.55, 0.30, 0.20), name="CUT_enginevent")
    for sy in (1, -1):
        g2 = grille_bars(f"REAR_DeckVent_{'L' if sy>0 else 'R'}",
                         (-1.42, sy * 0.42, 0.815), (0.50, 0.26, 0.02), 7, 0.022,
                         "03_REAR_DETAILS", axis='X')
        assign(g2, mats["grille"])

    # --- échappements --------------------------------------------------------
    for sy in (1, -1):
        tip = make_cyl(f"REAR_ExhaustTip_{'L' if sy>0 else 'R'}", 0.056, 0.12,
                       (-2.40, sy * 0.23, 0.335), axis='X', col_name="03_REAR_DETAILS",
                       verts=32)
        assign(tip, mats["exhaust"])
        smooth_angle(tip, 60)
        bore = make_cyl(f"REAR_ExhaustBore_{'L' if sy>0 else 'R'}", 0.043, 0.15,
                        (-2.42, sy * 0.23, 0.335), axis='X', col_name="03_REAR_DETAILS",
                        verts=32)
        assign(bore, mats["plastic_matte"])

    # --- diffuseur aérodynamique (profondeur + ailettes) --------------------
    bm = bmesh.new()
    # rampe principale: plan incliné sous la queue
    prof = [(-1.86, 0.105), (-2.44, 0.245)]   # (x, z) haut du plan
    w = 0.86
    top = []
    bot = []
    for (px, pz) in prof:
        top.append([bm.verts.new((px, -w, pz)), bm.verts.new((px, w, pz))])
        bot.append([bm.verts.new((px, -w, pz - 0.02)), bm.verts.new((px, w, pz - 0.02))])
    try:
        bm.faces.new((top[0][0], top[0][1], top[1][1], top[1][0]))
        bm.faces.new((bot[1][0], bot[1][1], bot[0][1], bot[0][0]))
        bm.faces.new((top[0][0], top[1][0], bot[1][0], bot[0][0]))
        bm.faces.new((top[0][1], bot[0][1], bot[1][1], top[1][1]))
        bm.faces.new((top[1][0], top[1][1], bot[1][1], bot[1][0]))
        bm.faces.new((top[0][0], bot[0][0], bot[0][1], top[0][1]))
    except ValueError:
        pass
    bm.normal_update()
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    diff = mesh_from_bm("REAR_Diffuser", bm, "03_REAR_DETAILS")
    assign(diff, mats["carbon"])
    smooth_angle(diff, 45)
    bevel_mod(diff, 0.004, 0.8, 2)

    # ailettes verticales (5)
    for i, yy in enumerate((-0.70, -0.35, 0.0, 0.35, 0.70)):
        fin = _box(f"REAR_DiffuserFin_{i}", (-2.15, yy, 0.185), (0.56, 0.016, 0.115),
                   "03_REAR_DETAILS", rot=(0, math.radians(-13), 0))
        assign(fin, mats["carbon"])
        bevel_mod(fin, 0.004, 0.8, 2)
        smooth_angle(fin, 45)
    # ailettes latérales
    for sy in (1, -1):
        fin = _box(f"REAR_DiffuserSide_{'L' if sy>0 else 'R'}",
                   (-2.15, sy * 0.87, 0.19), (0.56, 0.016, 0.14), "03_REAR_DETAILS",
                   rot=(0, math.radians(-13), 0))
        assign(fin, mats["carbon"])
        bevel_mod(fin, 0.004, 0.8, 2)

    # --- aileron arrière (profil aérodynamique + montants + plaques) --------
    build_wing(mats)

def build_wing(mats):
    # profil aérodynamique (cambré), extrudé en Y
    chord = 0.30
    camber = 0.035
    thk = 0.050
    pts = []
    n = 14
    # dessus
    for i in range(n + 1):
        t = i / n
        x = t * chord
        z = camber * math.sin(math.pi * min(t * 1.15, 1.0)) + thk * math.sin(math.pi * t) * 0.5 + 0.012
        pts.append((x, z))
    # dessous
    for i in range(n - 1, 0, -1):
        t = i / n
        x = t * chord
        z = camber * math.sin(math.pi * min(t * 1.15, 1.0)) - thk * math.sin(math.pi * t) * 0.5 - 0.008
        pts.append((x, z))
    bm = bmesh.new()
    hw = 0.92
    rows = []
    for (px, pz) in pts:
        rows.append((bm.verts.new((px, -hw, pz)), bm.verts.new((px, hw, pz))))
    m = len(rows)
    for i in range(m):
        j = (i + 1) % m
        try:
            bm.faces.new((rows[i][0], rows[i][1], rows[j][1], rows[j][0]))
        except ValueError:
            pass
    try:
        bm.faces.new([r[0] for r in rows])
        bm.faces.new(list(reversed([r[1] for r in rows])))
    except ValueError:
        pass
    bm.normal_update()
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    wing = mesh_from_bm("REAR_WingBlade", bm, "03_REAR_DETAILS")
    wing.location = (-2.00, 0, 0.975)
    wing.rotation_euler = (0, math.radians(-9), 0)
    assign(wing, mats["carbon"])
    smooth_angle(wing, 45)
    bevel_mod(wing, 0.004, 0.8, 2)

    # montants (swan-neck)
    for sy in (1, -1):
        up = _box(f"REAR_WingUpright_{'L' if sy>0 else 'R'}",
                  (-1.975, sy * 0.52, 0.875), (0.05, 0.035, 0.24), "03_REAR_DETAILS",
                  rot=(0, math.radians(14), 0))
        assign(up, mats["carbon"])
        bevel_mod(up, 0.005, 0.8, 2)
        smooth_angle(up, 45)
        # pied de montage sur le capot
        ft = _box(f"REAR_WingFoot_{'L' if sy>0 else 'R'}",
                  (-1.94, sy * 0.52, 0.80), (0.12, 0.07, 0.03), "03_REAR_DETAILS")
        assign(ft, mats["carbon"])
        bevel_mod(ft, 0.005, 0.8, 2)
    # plaques d'extrémité
    for sy in (1, -1):
        ep = _box(f"REAR_WingEndplate_{'L' if sy>0 else 'R'}",
                  (-2.00, sy * 0.93, 0.965), (0.40, 0.016, 0.20), "03_REAR_DETAILS",
                  rot=(0, math.radians(-9), 0))
        assign(ep, mats["carbon"])
        bevel_mod(ep, 0.004, 0.8, 2)
        smooth_angle(ep, 45)

# ----------------------------------------------------------------------------
def sides(mats):
    # --- grilles des entrées d'air latérales --------------------------------
    for sy in (1, -1):
        tag = 'L' if sy > 0 else 'R'
        # conduit sombre (fond)
        duct = _box(f"SIDE_IntakeDuct_{tag}", (-0.90, sy * 0.80, 0.63),
                    (0.26, 0.12, 0.26), "04_SIDE_DETAILS")
        assign(duct, mats["plastic_matte"])
        # barreaux verticaux
        g = grille_bars(f"SIDE_IntakeGrille_{tag}", (-0.90, sy * 0.955, 0.63),
                        (0.26, 0.02, 0.27), 7, 0.014, "04_SIDE_DETAILS", axis='X')
        assign(g, mats["grille"])

    # --- poignées de porte encastrées ---------------------------------------
    for sy in (1, -1):
        tag = 'L' if sy > 0 else 'R'
        door = bpy.data.objects[f"PANEL_Door_{tag}"]
        box_boolean(door, (0.30, sy * 0.985, 0.66), (0.16, 0.09, 0.05),
                    name=f"CUT_handle_{tag}")
        h = _box(f"DOOR_Handle_{tag}", (0.30, sy * 0.952, 0.66), (0.13, 0.02, 0.032),
                 "04_SIDE_DETAILS")
        assign(h, mats["alu"])
        bevel_mod(h, 0.005, 0.8, 2)

    # --- rétroviseurs caméra aérodynamiques ---------------------------------
    for sy in (1, -1):
        tag = 'L' if sy > 0 else 'R'
        # pied sur la carrosserie (base du montant A)
        base = _box(f"MIRROR_Base_{tag}", (0.57, sy * 0.90, 0.845), (0.10, 0.05, 0.05),
                    "04_SIDE_DETAILS", rot=(math.radians(sy * -20), 0, 0))
        assign(base, mats["carbon"])
        bevel_mod(base, 0.008, 0.8, 2)
        smooth_angle(base, 50)
        # tige (géométrie locale, puis placement)
        stalk = make_cyl(f"MIRROR_Stalk_{tag}", 0.016, 0.13,
                         (0, 0, 0), axis='Y', col_name="04_SIDE_DETAILS", verts=16)
        stalk.rotation_euler = (math.radians(90 + sy * -15), 0, 0)
        stalk.location = (0.585, sy * 0.985, 0.875)
        assign(stalk, mats["carbon"])
        smooth_angle(stalk, 60)
        # pod caméra (forme profilée)
        pod = _box(f"MIRROR_Pod_{tag}", (0.575, sy * 1.06, 0.895), (0.16, 0.075, 0.055),
                   "04_SIDE_DETAILS", rot=(math.radians(sy * -8), math.radians(-6), 0))
        assign(pod, mats["carbon"])
        bevel_mod(pod, 0.014, 0.8, 3)
        smooth_angle(pod, 50)
        # objectif
        lens = make_cyl(f"MIRROR_Lens_{tag}", 0.017, 0.012,
                        (0.645, sy * 1.06, 0.895), axis='X',
                        col_name="04_SIDE_DETAILS", verts=24)
        assign(lens, mats["screen_off"])
        smooth_angle(lens, 70)

    # --- ligne de ceinture / moulure de portière ----------------------------
    for sy in (1, -1):
        seal = _box(f"DOOR_Seal_{'L' if sy>0 else 'R'}", (-0.05, sy * 0.965, 0.80),
                    (1.22, 0.015, 0.02), "04_SIDE_DETAILS")
        assign(seal, mats["plastic_matte"])
        bevel_mod(seal, 0.004, 0.8, 2)

    # --- rétro-éclairage de seuil (discrétion bleue) ------------------------
    for sy in (1, -1):
        s = _box(f"SIDE_SillLED_{'L' if sy>0 else 'R'}", (0.0, sy * 0.99, 0.16),
                 (1.4, 0.012, 0.012), "09_LIGHTS")
        assign(s, mats["led_blue"])
