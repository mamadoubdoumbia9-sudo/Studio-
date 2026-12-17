"""RÉALITÉ DÉCHIRÉE — Carrosserie principale, panneaux séparés, vitrage."""
import bpy, math, bmesh
from mathutils import Vector, Matrix
from scommon import (catmull, cr_spline, build_loft, bool_cut, box_boolean, make_box,
                     make_cyl, extract_panel, delete_faces_in, smooth_angle, bevel_mod,
                     assign, new_obj, mesh_from_bm, log, solidify)

# ----------------------------------------------------------------------------
# Profils clés (x croissant: de la queue -2.38 au nez +2.34)
# ----------------------------------------------------------------------------
K_ZT = [(-2.38, 0.735), (-2.25, 0.79), (-1.95, 0.83), (-1.55, 0.845), (-1.20, 0.855),
        (-0.90, 0.865), (-0.40, 0.878), (0.10, 0.885), (0.55, 0.885), (0.75, 0.865),
        (1.10, 0.71), (1.45, 0.605), (1.80, 0.565), (2.10, 0.52), (2.34, 0.47)]
K_ZB = [(-2.38, 0.235), (-2.20, 0.17), (-1.90, 0.14), (-1.45, 0.125), (-0.50, 0.125),
        (0.50, 0.125), (1.45, 0.125), (2.00, 0.115), (2.25, 0.14), (2.34, 0.17)]
K_WM = [(-2.38, 0.50), (-2.25, 0.85), (-2.00, 0.97), (-1.70, 1.02), (-1.45, 1.025),
        (-1.10, 1.00), (-0.70, 0.96), (-0.20, 0.945), (0.40, 0.95), (0.90, 0.975),
        (1.25, 1.00), (1.45, 1.005), (1.75, 0.99), (2.05, 0.93), (2.25, 0.80), (2.34, 0.55)]
K_WT = [(-2.38, 0.46), (-2.25, 0.80), (-1.95, 0.88), (-1.45, 0.90), (-1.00, 0.87),
        (-0.60, 0.84), (0.00, 0.83), (0.55, 0.83), (0.90, 0.85), (1.45, 0.87),
        (1.90, 0.83), (2.20, 0.70), (2.34, 0.46)]
K_WB = [(-2.38, 0.46), (-2.25, 0.78), (-1.90, 0.84), (-1.45, 0.86), (-0.50, 0.82),
        (0.50, 0.82), (1.45, 0.84), (2.00, 0.78), (2.30, 0.60), (2.34, 0.50)]

def _stations(step=0.045):
    xs = []
    x = 2.34
    while x > -2.379:
        xs.append(round(x, 4))
        x -= step
    if xs[-1] > -2.38:
        xs.append(-2.38)
    st = []
    for x in xs:
        st.append(dict(x=x,
                       zt=catmull(K_ZT, x), zb=catmull(K_ZB, x),
                       wm=catmull(K_WM, x), wt=catmull(K_WT, x),
                       wb=catmull(K_WB, x)))
    return st

def _section(s, n=19):
    zt, zb, H = s["zt"], s["zb"], max(s["zt"] - s["zb"], 0.02)
    wm, wt, wb = s["wm"], s["wt"], s["wb"]
    zm = zb + 0.46 * H
    P = [Vector((0.0, zt)),
         Vector((wt, zt - 0.02 * H)),
         Vector((max(wt - 0.012, 0.0), zt - 0.07 * H)),
         Vector((wm, zm)),
         Vector((min(wb + 0.012, wm), zb + 0.07 * H)),
         Vector((wb, zb + 0.02 * H)),
         Vector((0.0, zb))]
    pts = cr_spline(P, 0.5, n)   # échantillon central (les extrémités répétées)
    # cr_spline avec P étendu: utiliser t sur l'intervalle complet
    out = []
    for i in range(n):
        t = i / (n - 1)
        # spline ouverte sur P directement
        v = _cr_open(P, t)
        out.append((max(v[0], 0.0), v[1]))
    return out

def _tang(P, i):
    """Tangente de Catmull-Rom bornée (pas de boucle de débordement)."""
    n = len(P) - 1
    if i == 0:
        t = P[1] - P[0]
        L = t.length
        seg = L
        if L > seg and L > 1e-12:
            t = t * (seg / L)
        return t
    if i == n:
        t = P[n] - P[n - 1]
        return t
    t = (P[i + 1] - P[i - 1]) * 0.5
    L = t.length
    lim = 0.5 * min((P[i] - P[i - 1]).length, (P[i + 1] - P[i]).length)
    if L > lim and L > 1e-12:
        t = t * (lim / L)
    return t

def _cr_open(P, t):
    """Interpolation de Catmull-Rom bornée sur P (list de Vector), t in [0,1]."""
    n = len(P) - 1
    u = max(0.0, min(1.0, t)) * n
    i = min(int(u), n - 1)
    tt = u - i
    p0, p1 = P[i], P[i + 1]
    m0, m1 = _tang(P, i), _tang(P, i + 1)
    t2, t3 = tt * tt, tt * tt * tt
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + tt
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1

# ----------------------------------------------------------------------------
def build_body(mats):
    cols = ensure()
    # --- Étape B: coque principale -----------------------------------------
    st = _stations()
    body = build_loft("BODY_MainShell", st, _section, "01_CAR_BODY",
                      tip_front=(2.44, 0.0, 0.385), tip_rear=(-2.38, 0.0, 0.487), n_sec=19)
    assign(body, mats["paint"])
    smooth_angle(body, 40)
    log("corps lofté:", len(body.data.vertices), "verts,", len(body.data.polygons), "faces")

    # --- Coupes structurelles ----------------------------------------------
    # habitacle (bac de conduite)
    box_boolean(body, (-0.15, 0, 0.605), (1.54, 1.60, 0.89), name="CUT_cockpit")
    # passages de roues
    for x, r, z in ((1.45, 0.435, 0.355), (-1.45, 0.445, 0.365)):
        for sy in (1, -1):
            c = make_cyl(f"CUT_arch_{x}_{sy}", r, 0.95, (x, sy * 0.90, z), axis='Y', verts=64)
            bool_cut(body, c)
    # entrées d'air latérales (devant les roues arrière)
    for sy in (1, -1):
        box_boolean(body, (-0.90, sy * 0.97, 0.63), (0.30, 0.30, 0.30), name="CUT_sideintake")
    # entrée d'air centrale avant
    box_boolean(body, (2.26, 0, 0.315), (0.42, 1.06, 0.23), name="CUT_frontintake")
    # ouïes latérales du pare-chocs avant (face avant uniquement)
    for sy in (1, -1):
        box_boolean(body, (2.20, sy * 0.60, 0.335), (0.34, 0.24, 0.15), name="CUT_frontvent")
    # ouïes du capot
    for sy in (1, -1):
        box_boolean(body, (1.52, sy * 0.30, 0.60), (0.40, 0.26, 0.26), name="CUT_hoodvent")
    # créneau de la custode (bas de pare-brise)
    box_boolean(body, (0.85, 0, 0.83), (0.26, 0.62, 0.24), name="CUT_cowlvent")
    # bandeau feux arrière + grille moteur
    box_boolean(body, (-2.30, 0, 0.665), (0.30, 1.62, 0.135), name="CUT_taillight")
    box_boolean(body, (-2.32, 0, 0.485), (0.26, 1.30, 0.16), name="CUT_reargrille")
    # sorties d'échappement
    for sy in (1, -1):
        c = make_cyl(f"CUT_exhaust_{sy}", 0.058, 0.34, (-2.30, sy * 0.23, 0.335), axis='X', verts=32)
        bool_cut(body, c)
    # logement du diffuseur (dessous arrière)
    box_boolean(body, (-2.14, 0, 0.05), (0.58, 1.64, 0.42), name="CUT_diffuser")
    log("coupes structurelles OK:", len(body.data.polygons), "faces")

    # --- Étape G (partielle): panneaux séparés ------------------------------
    panels = []
    def panel(name, R, O, col):
        # extraction nette sur R, trou net (dégradé caché) sur O
        Rc = tuple((R[0][i] + R[1][i]) / 2 for i in range(3))
        Rs = tuple(R[1][i] - R[0][i] for i in range(3))
        Oc = tuple((O[0][i] + O[1][i]) / 2 for i in range(3))
        Os = tuple(O[1][i] - O[0][i] for i in range(3))
        # légère marge d'extraction pour couvrir
        Ec = Rc
        Es = tuple(Rs[i] + 0.06 for i in range(3))
        p = extract_panel(body, name, Ec, Es, thickness=0.024, col_name=col,
                          clean_center=Rc, clean_size=Rs, offset_out=0.004)
        delete_faces_in(body, Oc, Os)
        assign(p, mats["paint"])
        smooth_angle(p, 40)
        bevel_mod(p, 0.0035, 0.7, 2)
        panels.append(p)
        return p

    # capot (x1.06..1.93)
    panel("PANEL_Hood", ((1.06, -0.56, 0.40), (1.93, 0.56, 1.05)),
          ((1.11, -0.51, 0.40), (1.88, 0.51, 1.05)), "01_CAR_BODY")
    # portes
    panel("PANEL_Door_L", ((-0.68, 0.68, 0.30), (0.575, 1.30, 0.80)),
          ((-0.63, 0.73, 0.35), (0.525, 1.30, 0.75)), "04_SIDE_DETAILS")
    panel("PANEL_Door_R", ((-0.68, -1.30, 0.30), (0.575, -0.68, 0.80)),
          ((-0.63, -1.30, 0.35), (0.525, -0.73, 0.75)), "04_SIDE_DETAILS")
    # pare-chocs avant / arrière
    panel("PANEL_Bumper_Front", ((1.985, -1.35, -0.25), (2.50, 1.35, 0.95)),
          ((2.035, -1.30, -0.20), (2.50, 1.30, 0.90)), "02_FRONT_DETAILS")
    panel("PANEL_Bumper_Rear", ((-2.50, -1.35, -0.25), (-1.965, 1.35, 0.98)),
          ((-2.50, -1.30, -0.20), (-2.015, 1.30, 0.93)), "03_REAR_DETAILS")

    bevel_mod(body, 0.004, 0.7, 2)
    smooth_angle(body, 40)

    # --- Étape D: vitrage panoramique --------------------------------------
    glass = build_greenhouse(mats)
    # --- bas de caisse, séparateur, etc. -----------------------------------
    build_lower_aero(mats)
    log("carrosserie OK — panneaux:", [p.name for p in panels])
    return body, panels, glass

# ----------------------------------------------------------------------------
def ensure():
    from scommon import ensure_collections
    return ensure_collections()

K_G_TOP = [(-1.04, 0.875), (-0.85, 1.00), (-0.65, 1.11), (-0.45, 1.17), (-0.15, 1.20),
           (0.05, 1.20), (0.22, 1.17), (0.40, 1.09), (0.58, 0.97), (0.75, 0.855)]
K_G_HW = [(-1.04, 0.80), (-0.80, 0.765), (-0.55, 0.725), (-0.20, 0.715), (0.10, 0.715),
          (0.35, 0.735), (0.55, 0.755), (0.75, 0.78)]

def _arch_section(s, n=17):
    top, hw = s["top"], s["hw"]
    base = 0.855 + 0.01 * (s["x"] + 0.2) * 0.0  # ligne de ceinture quasi constante
    base = 0.858
    P = [Vector((0.0, top)),
         Vector((hw * 0.72, top - 0.015 * max(top - base, 0.05))),
         Vector((hw, base + 0.06 * max(top - base, 0.05))),
         Vector((hw, base))]
    out = []
    for i in range(n):
        t = i / (n - 1)
        v = _cr_open(P, t)
        out.append((max(v[0], 0.0), v[1]))
    return out

def _arch_loft(name, stations, fn, col_name, n_sec=17):
    """Loft en arche ouverte (bord à bord)."""
    rings = []
    for st in stations:
        half = fn(st, n_sec)
        ring = [Vector((st["x"], -y, z)) for (y, z) in reversed(half[1:])]  # bord -y -> haut
        ring += [Vector((st["x"], y, z)) for (y, z) in half]                # haut -> bord +y
        rings.append(ring)
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    nr = len(rings[0])
    for i in range(len(rings) - 1):
        a, b = vr[i], vr[i + 1]
        for j in range(nr - 1):
            try:
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
            except ValueError:
                pass
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_obj(name, me, col_name)

def build_greenhouse(mats):
    xs = []
    x = 0.75
    while x > -1.039:
        xs.append(round(x, 4))
        x -= 0.035
    if xs[-1] > -1.04:
        xs.append(-1.04)
    st = [dict(x=x, top=catmull(K_G_TOP, x), hw=catmull(K_G_HW, x)) for x in xs]
    glass = _arch_loft("GLASS_Greenhouse", st, _arch_section, "08_GLASS", n_sec=17)
    assign(glass, mats["glass"])

    # toit opaque (peinture) posé proud sur le verre — AVANT l'épaississement
    roof = extract_panel(glass, "PANEL_Roof", (-0.12, 0, 1.175), (0.78, 1.34, 0.16),
                         thickness=0.018, col_name="01_CAR_BODY",
                         clean_center=(-0.12, 0, 1.175), clean_size=(0.74, 1.26, 0.15),
                         offset_out=0.003)
    assign(roof, mats["paint"])
    smooth_angle(roof, 55)
    bevel_mod(roof, 0.003, 0.7, 2)

    # montants A (bande le long des bords du pare-brise)
    for sy in (1, -1):
        pil = extract_panel(glass, f"PANEL_APillar_{'L' if sy>0 else 'R'}",
                            (0.48, sy * 0.74, 1.01), (0.58, 0.48, 0.44),
                            thickness=0.018, col_name="01_CAR_BODY",
                            clean_center=(0.48, sy * 0.74, 1.01), clean_size=(0.55, 0.45, 0.42),
                            offset_out=0.004)
        assign(pil, mats["paint"])
        smooth_angle(pil, 55)
        bevel_mod(pil, 0.003, 0.7, 2)
    # montants C (arrière de la vitre latérale)
    for sy in (1, -1):
        pil = extract_panel(glass, f"PANEL_CPillar_{'L' if sy>0 else 'R'}",
                            (-0.86, sy * 0.70, 0.99), (0.36, 0.44, 0.34),
                            thickness=0.02, col_name="01_CAR_BODY",
                            clean_center=(-0.86, sy * 0.70, 0.99), clean_size=(0.34, 0.42, 0.32),
                            offset_out=0.005)
        assign(pil, mats["paint"])
        smooth_angle(pil, 55)
        bevel_mod(pil, 0.003, 0.7, 2)
    # épaississement final du verre (après extraction des éléments montés)
    solidify(glass, 0.011, offset=-1.0)
    smooth_angle(glass, 55)
    log("vitrage:", len(glass.data.vertices), "verts")
    return glass

# ----------------------------------------------------------------------------
def build_lower_aero(mats):
    """Bas de caisse (L), séparateur avant (C), et lignes de caisse."""
    # --- bas de caisse ---
    for sy in (1, -1):
        bm = bmesh.new()
        # profil extrudé: section trapézoïdale le long de X
        xs = [-1.02, -0.7, 0.0, 0.7, 1.04]
        prof = [(0.80, 0.255), (0.965, 0.235), (0.985, 0.10), (0.86, 0.075)]  # (y,z) extérieur
        verts_rows = []
        for x in xs:
            row = []
            # léger renflement au milieu
            bulge = 1.0 + 0.05 * math.cos((x / 1.05) * math.pi / 2)
            for (y, z) in prof:
                row.append(bm.verts.new((x, sy * y * bulge, z)))
            verts_rows.append(row)
        np_ = len(prof)
        for i in range(len(xs) - 1):
            a, b = verts_rows[i], verts_rows[i + 1]
            for j in range(np_):
                j2 = (j + 1) % np_
                try:
                    bm.faces.new((a[j], a[j2], b[j2], b[j]))
                except ValueError:
                    pass
        # caps
        try:
            bm.faces.new(list(reversed(verts_rows[0])))
        except ValueError:
            pass
        try:
            bm.faces.new(verts_rows[-1])
        except ValueError:
            pass
        bm.normal_update()
        vol = sum(f.calc_center_median().dot(f.normal) for f in bm.faces)
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        sk = mesh_from_bm(f"AERO_SideSkirt_{'L' if sy>0 else 'R'}", bm, "04_SIDE_DETAILS")
        assign(sk, mats["carbon"])
        smooth_angle(sk, 40)
        bevel_mod(sk, 0.004, 0.7, 2)

    # --- séparateur avant ---
    bm = bmesh.new()
    # plancher avant avec empattement vers l'arrière
    pts2d = [(2.46, 0.0), (2.46, 1.015), (1.80, 1.015), (1.72, 0.88), (2.10, 0.80)]
    # construire une lame plate: contour2D (x,y) extrudé en Z
    zb, zt2 = 0.055, 0.085
    top = [bm.verts.new((x, y, zt2)) for (x, y) in pts2d]
    bot = [bm.verts.new((x, y, zb)) for (x, y) in pts2d]
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new((top[i], top[j], bot[j], bot[i]))
        except ValueError:
            pass
    try:
        bm.faces.new(top)
    except ValueError:
        pass
    try:
        bm.faces.new(list(reversed(bot)))
    except ValueError:
        pass
    bm.normal_update()
    vol = sum(f.calc_center_median().dot(f.normal) for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    # extrusion des ailettes latérales (bec de canard bas)
    sp = mesh_from_bm("AERO_FrontSplitter", bm, "02_FRONT_DETAILS")
    # miroir y -> moitié négative: le contour couvre déjà y>0; doubler
    assign(sp, mats["carbon"])
    smooth_angle(sp, 40)
    bevel_mod(sp, 0.003, 0.7, 2)
    # duplication symétrique
    me2 = sp.data.copy()
    ob2 = bpy.data.objects.new("AERO_FrontSplitter_dup", me2)
    bpy.data.collections["02_FRONT_DETAILS"].objects.link(ob2)
    # symétrie via modifier mirror
    mm = sp.modifiers.new("MIRROR", 'MIRROR')
    mm.use_axis = (False, True, False)
    bpy.data.objects.remove(ob2, do_unlink=True)
    log("aérodynamique basse OK")
