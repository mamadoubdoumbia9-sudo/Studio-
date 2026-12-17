"""RÉALITÉ DÉCHIRÉE — Roues (pneus, jantes), freins, suspension (étapes C)."""
import bpy, math, bmesh
from mathutils import Vector, Matrix, Euler
from scommon import (new_obj, mesh_from_bm, assign, smooth_angle, bevel_mod,
                     ensure_collections, log, make_cyl, bool_cut)

SEG = 72  # segments de révolution

# ----------------------------------------------------------------------------
def revolve_y(name, profile, segs=SEG, close_loop=False, col="05_WHEELS",
              uv_repeat_u=1.0):
    """Révolution autour de Y. profile: liste de (y, r) ordonnée."""
    bm = bmesh.new()
    rows = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for (yy, r) in profile:
            # y = le long de l'axe, r = rayon dans le plan XZ
            row.append(bm.verts.new((r * ca, yy, r * sa)))
        rows.append(row)
    uv = bm.loops.layers.uv.new("UVMap")
    np_ = len(profile)
    n_links = np_ if close_loop else np_ - 1
    for i in range(segs):
        i2 = (i + 1) % segs
        a, b = rows[i], rows[i2]
        for j in range(n_links):
            j2 = (j + 1) % np_
            try:
                f = bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError:
                continue
            # UV: u = angle, v = profil
            u0 = i / segs * uv_repeat_u
            u1 = (i + 1) / segs * uv_repeat_u
            v0 = j / (np_ - 1)
            v1 = j2 / (np_ - 1)
            # ordre des loops correspond à (a[j], a[j2], b[j2], b[j])
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            for loop, uvco in zip(f.loops, uvs):
                loop[uv].uv = uvco
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return mesh_from_bm(name, bm, col)

def _spoke_tube(bm, ang, stations, half_thick=0.009):
    """stations: liste (r, y_depth, half_width) dans le plan de la roue."""
    tang = Vector((-math.sin(ang), 0, math.cos(ang)))   # direction tangentielle
    radial = Vector((math.cos(ang), 0, math.sin(ang)))
    rows = []
    for (r, yd, hw) in stations:
        base = radial * r + Vector((0, yd, 0))
        # rectangle: ±hw en tangential, ±half_thick en Y
        c = [base - tang * hw - Vector((0, half_thick, 0)),
             base + tang * hw - Vector((0, half_thick, 0)),
             base + tang * hw + Vector((0, half_thick, 0)),
             base - tang * hw + Vector((0, half_thick, 0))]
        rows.append([bm.verts.new(p) for p in c])
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            try:
                bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError:
                pass
    # caps
    try:
        bm.faces.new(list(reversed(rows[0])))
    except ValueError:
        pass
    try:
        bm.faces.new(rows[-1])
    except ValueError:
        pass

def build_one_wheel(tag, x, y_sign, axle_z, r_tire, r_rim, width, n_spokes, col_suffix):
    """Construit une roue complète en coordonnées locales (origine = centre d'axe)."""
    objs = {}
    half = width / 2.0

    # --- pneu: profil (y, r) de l'intérieur vers l'extérieur -----------------
    tread_r = r_tire
    rim_r = r_rim
    sw = (tread_r - rim_r)  # hauteur de flanc
    # rainures circonférencielles (géométrie réelle) dans la bande de roulement
    grooves = [(-0.34, 0.012), (-0.12, 0.014), (0.10, 0.014), (0.32, 0.012)]  # offsets normalisés
    prof = []
    # flanc intérieur
    prof.append((-half, rim_r + 0.002))
    prof.append((-half + width * 0.04, rim_r + sw * 0.35))
    prof.append((-half + width * 0.10, rim_r + sw * 0.66))
    prof.append((-half + width * 0.16, rim_r + sw * 0.88))
    prof.append((-half + width * 0.20, tread_r - 0.012))   # épaulement intérieur
    # bande de roulement avec rainures
    t0, t1 = 0.20, 0.80
    n_tr = 25
    for k in range(n_tr + 1):
        t = t0 + (t1 - t0) * k / n_tr
        yy = -half + width * t
        rr = tread_r
        for (gpos, gdepth) in grooves:
            gn = (t - 0.5) / 0.30 + gpos * 0  # position normalisée
            # rainures à des largeurs fixes
        # 4 rainures à t = 0.30, 0.44, 0.56, 0.70
        for gt in (0.30, 0.44, 0.56, 0.70):
            if abs(t - gt) < 0.028:
                rr = tread_r - 0.013
        prof.append((yy, rr))
    prof.append((half - width * 0.20, tread_r - 0.012))
    prof.append((half - width * 0.16, rim_r + sw * 0.88))
    prof.append((half - width * 0.10, rim_r + sw * 0.66))
    prof.append((half - width * 0.04, rim_r + sw * 0.35))
    prof.append((half, rim_r + 0.002))
    tire = revolve_y(f"WHEEL_{col_suffix}_Tire", prof, segs=SEG, col="05_WHEELS",
                     uv_repeat_u=4.0)
    objs["tire"] = tire

    # --- jante: baril + faces + rayons --------------------------------------
    lip_y = half - 0.005
    barrel_prof = [
        (lip_y, r_rim + 0.010),           # lèvre extérieure
        (lip_y - 0.012, r_rim + 0.004),
        (lip_y - 0.025, r_rim - 0.002),   # siège de flanc
        (lip_y - 0.06, r_rim - 0.010),
        (half - width + 0.06, r_rim - 0.012),  # fond de jante (intérieur)
        (half - width + 0.02, r_rim - 0.004),
        (half - width + 0.008, r_rim + 0.006),
        (half - width, r_rim + 0.010),    # lèvre intérieure
    ]
    barrel = revolve_y(f"WHEEL_{col_suffix}_RimBarrel", barrel_prof, segs=SEG,
                       col="05_WHEELS")
    objs["barrel"] = barrel

    # rayons (visage de jante)
    bm = bmesh.new()
    face_y = half - 0.052     # plan du visage (légèrement en retrait)
    stations_f = [
        (0.098, face_y - 0.004, 0.040),
        (0.145, face_y - 0.002, 0.034),
        (0.195, face_y + 0.006, 0.028),
        (r_rim - 0.030, face_y + 0.014, 0.024),
        (r_rim - 0.008, lip_y - 0.030, 0.026),
    ]
    for i in range(n_spokes):
        _spoke_tube(bm, 2 * math.pi * i / n_spokes, stations_f, half_thick=0.010)
    # moyeu
    hub_rows = []
    for (yy, r) in ((face_y - 0.040, 0.052), (face_y - 0.040, 0.100),
                    (face_y + 0.004, 0.100), (face_y + 0.004, 0.052)):
        hub_rows.append((yy, r))
    # (construit comme un tube ouvert refermé)
    spokes = mesh_from_bm(f"WHEEL_{col_suffix}_Spokes", bm, "05_WHEELS")

    # moyeu (cylindre + cache)
    hub = make_cyl(f"WHEEL_{col_suffix}_Hub", 0.055, 0.055, (0, face_y - 0.012, 0),
                   axis='Y', col_name="05_WHEELS", verts=32)
    objs["hub"] = hub
    cap = make_cyl(f"WHEEL_{col_suffix}_CenterCap", 0.036, 0.014,
                   (0, face_y + 0.016, 0), axis='Y', col_name="05_WHEELS", verts=32)
    objs["cap"] = cap
    # écrous (5)
    lugs = []
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        lug = make_cyl(f"WHEEL_{col_suffix}_Lug_{i}", 0.0145, 0.022,
                       (0.062 * math.cos(a), face_y + 0.006, 0.062 * math.sin(a)),
                       axis='Y', col_name="05_WHEELS", verts=6)
        lugs.append(lug)
    objs["spokes"] = spokes
    objs["lugs"] = lugs

    # --- disque de frein (percé) --------------------------------------------
    d_y = -0.010   # décalé vers l'intérieur
    disc_prof = [
        (d_y - 0.017, 0.070),   # chapeau (hat) intérieur
        (d_y - 0.017, 0.108),
        (d_y - 0.016, 0.112),
        (d_y + 0.014, 0.112),
        (d_y + 0.016, 0.190),
        (d_y - 0.016, 0.190),
        (d_y - 0.016, 0.112),
        (d_y - 0.017, 0.108),
    ]
    disc = revolve_y(f"WHEEL_{col_suffix}_BrakeDisc", disc_prof, segs=64,
                     close_loop=True, col="06_BRAKES")
    # percage: 24 trous sur un cercle
    cutters = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        c = make_cyl(f"_hd{i}", 0.008, 0.07, (0.148 * math.cos(a), d_y, 0.148 * math.sin(a)),
                     axis='Y', col_name="11_MATERIALS_SUPPORT", verts=10)
        cutters.append(c)
    # un seul cutter multi-composants
    bm = bmesh.new()
    for c in cutters:
        bm.from_mesh(c.data)
    cutter = mesh_from_bm("_disc_cut", bm, "11_MATERIALS_SUPPORT")
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    bool_cut(disc, cutter, 'DIFFERENCE')
    objs["disc"] = disc
    # ailettes de ventilation visibles sur le bord
    bm = bmesh.new()
    for i in range(16):
        a = 2 * math.pi * i / 16
        r0, r1 = 0.115, 0.184
        p = []
        for (rr, yy) in ((r0, d_y - 0.013), (r1, d_y - 0.013),
                         (r1, d_y + 0.013), (r0, d_y + 0.013)):
            p.append(Vector((rr * math.cos(a), yy, rr * math.sin(a))))
        # lamelle radiale (épaisseur angulaire)
        tang = Vector((-math.sin(a), 0, math.cos(a))) * 0.0035
        vs = [bm.verts.new(pt - tang) for pt in p] + [bm.verts.new(pt + tang) for pt in p]
        try:
            bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
            bm.faces.new((vs[2], vs[3], vs[7], vs[6]))
            bm.faces.new((vs[1], vs[2], vs[6], vs[5]))
            bm.faces.new((vs[3], vs[0], vs[4], vs[7]))
        except ValueError:
            pass
    vanes = mesh_from_bm(f"WHEEL_{col_suffix}_DiscVanes", bm, "06_BRAKES")
    objs["vanes"] = vanes

    # --- étrier (statique, côté carrosserie) --------------------------------
    cal = build_caliper(tag, r_tire)
    objs["caliper"] = cal
    return objs

def build_caliper(tag, r_tire):
    """Étrier monobloc: deux joues + pont, arc de ~72° face arrière du disque."""
    bm = bmesh.new()
    r_in, r_out = 0.132, 0.208
    a0, a1 = math.radians(148), math.radians(232)   # côté arrière (−X)
    segs = 14
    y_slots = [(-0.056, -0.031), (0.023, 0.056)]   # joues (hors du disque -0.026..+0.006)
    # joues
    for (ya, yb) in y_slots:
        rows = []
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            row = []
            for (rr, yy) in ((r_in, ya), (r_out, ya), (r_out, yb), (r_in, yb)):
                row.append(bm.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
            rows.append(row)
        for i in range(segs):
            A, B = rows[i], rows[i + 1]
            for j in range(4):
                j2 = (j + 1) % 4
                try:
                    bm.faces.new((A[j], A[j2], B[j2], B[j]))
                except ValueError:
                    pass
        try:
            bm.faces.new(list(reversed(rows[0])))
            bm.faces.new(rows[-1])
        except ValueError:
            pass
    # pont supérieur (traverse)
    a_c = (a0 + a1) / 2
    bridge_rows = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        row = []
        for (rr, yy) in ((r_out - 0.01, -0.052), (r_out + 0.012, -0.052),
                         (r_out + 0.012, 0.052), (r_out - 0.01, 0.052)):
            row.append(bm.verts.new((rr * math.cos(a), yy, rr * math.sin(a))))
        bridge_rows.append(row)
    for i in range(segs):
        A, B = bridge_rows[i], bridge_rows[i + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            try:
                bm.faces.new((A[j], A[j2], B[j2], B[j]))
            except ValueError:
                pass
    bm.normal_update()
    cal = mesh_from_bm(f"CALIPER_{tag}", bm, "06_BRAKES")
    # piston bumps
    for k, aa in enumerate((math.radians(165), math.radians(180), math.radians(195))):
        rr = 0.165
        pist = make_cyl(f"CALIPER_{tag}_Piston_{k}", 0.017, 0.008,
                        (rr * math.cos(aa), -0.022, rr * math.sin(aa)),
                        axis='Y', col_name="06_BRAKES", verts=16)
        # fusionner visuellement: objet séparé ok (même matériau)
        pist.parent = cal
    return cal

def rod(name, p1, p2, r, col="10_MECHANICAL_PARTS", verts=16):
    """Barre cylindrique entre deux points."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r, radius2=r, depth=L)
    M = Matrix.Translation((p1 + p2) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return mesh_from_bm(name, bm, col)

def build_suspension(tag, x, y_sign, axle_z, r_tire, wide=1.0):
    """Double triangulation + amortisseur, positions monde."""
    y_hub = y_sign * 0.82
    y_ch = y_sign * 0.40
    z_up, z_lo = axle_z + 0.165, axle_z - 0.165
    y_hub_in = y_sign * 0.74
    parts = []
    # bras supérieurs (deux triangles) — sous la carrosserie, dans le passage
    for k, dx in enumerate((0.26, -0.26)):
        parts.append(rod(f"SUSP_{tag}_UpperArm_{k}",
                         (x + dx, y_ch, z_up + 0.035),
                         (x, y_hub_in, z_up), 0.020 * wide))
    # bras inférieurs
    for k, dx in enumerate((0.30, -0.30)):
        parts.append(rod(f"SUSP_{tag}_LowerArm_{k}",
                         (x + dx, y_ch, z_lo),
                         (x, y_hub_in, z_lo), 0.024 * wide))
    # chasse (tie rod)
    parts.append(rod(f"SUSP_{tag}_ToeLink", (x - 0.34, y_ch, axle_z + 0.04),
                     (x, y_hub_in, axle_z + 0.02), 0.013))
    # amortisseur corps (oblique) — reste dans le volume du passage de roue
    p_lo = (x + 0.06, y_sign * 0.55, z_lo + 0.02)
    p_hi = (x - 0.03, y_sign * 0.52, axle_z + 0.185)
    parts.append(rod(f"SUSP_{tag}_DamperBody", p_lo, p_hi, 0.030))
    parts.append(rod(f"SUSP_{tag}_DamperRod", p_lo, p_hi, 0.014))
    # ressort hélicoïdal (courbe)
    curve = bpy.data.curves.new(f"SUSP_{tag}_SpringCurve", 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = 0.0085
    curve.bevel_resolution = 3
    sp = curve.splines.new('POLY')
    n = 96
    sp.points.add(n - 1)
    A, B = Vector(p_lo), Vector(p_hi)
    axis = B - A
    L = axis.length
    axis_n = axis.normalized()
    # base orthogonale
    up = Vector((0, 0, 1))
    if abs(axis_n.dot(up)) > 0.95:
        up = Vector((1, 0, 0))
    e1 = axis_n.cross(up).normalized()
    e2 = axis_n.cross(e1).normalized()
    turns = 7.0
    for i in range(n):
        t = i / (n - 1)
        rad = 0.044
        pt = A + axis * t + (e1 * math.cos(2 * math.pi * turns * t) +
                             e2 * math.sin(2 * math.pi * turns * t)) * rad
        sp.points[i].co = (pt.x, pt.y, pt.z, 1.0)
    spring = bpy.data.objects.new(f"SUSP_{tag}_Spring", curve)
    bpy.data.collections["10_MECHANICAL_PARTS"].objects.link(spring)
    parts.append(spring)
    # soufflet + fixations
    parts.append(rod(f"SUSP_{tag}_Upright", (x, y_hub_in, z_lo), (x, y_hub_in, z_up), 0.034))
    return [p for p in parts if p]

# ----------------------------------------------------------------------------
def build_wheels(mats):
    ensure_collections()
    corners = [
        ("FL", 1.45, +1, 0.355, 0.355, 0.254, 0.30, 10),
        ("FR", 1.45, -1, 0.355, 0.355, 0.254, 0.30, 10),
        ("RL", -1.45, +1, 0.365, 0.365, 0.267, 0.34, 10),
        ("RR", -1.45, -1, 0.365, 0.365, 0.267, 0.34, 10),
    ]
    all_objs = {}
    for (tag, x, ysign, az, r_t, r_r, w, nsp) in corners:
        objs = build_one_wheel(tag, x, ysign, az, r_t, r_r, w, nsp, tag)
        # groupe vide (origine au centre d'axe -> rotation future)
        grp = bpy.data.objects.new(f"WHEEL_{tag}_Group", None)
        grp.empty_display_size = 0.3
        grp.location = (x, ysign * 0.82, az)
        bpy.data.collections["05_WHEELS"].objects.link(grp)
        for key, o in objs.items():
            if o is None:
                continue
            if key in ("caliper",):
                # l'étrier ne tourne pas avec la roue: position monde directe
                o.location = (x, ysign * 0.82, az)
                continue
            if isinstance(o, list):
                for oo in o:
                    oo.parent = grp
                continue
            # géométrie bâtie autour de l'origine locale -> simple parenté
            o.parent = grp
        # matériaux
        assign(objs["tire"], mats["tire"])
        smooth_angle(objs["tire"], 60)
        for k in ("barrel", "spokes", "hub", "cap"):
            if objs.get(k):
                assign(objs[k], mats["rim"])
                smooth_angle(objs[k], 40)
                bevel_mod(objs[k], 0.002, 0.7, 2)
        for o in (objs.get("lugs") or []):
            assign(o, mats["alu"])
            o.parent = objs["spokes"].parent
        if objs.get("disc"):
            assign(objs["disc"], mats["steel"])
            smooth_angle(objs["disc"], 40)
        if objs.get("vanes"):
            assign(objs["vanes"], mats["steel"])
        if objs.get("caliper"):
            assign(objs["caliper"], mats["caliper"])
            smooth_angle(objs["caliper"], 40)
            bevel_mod(objs["caliper"], 0.003, 0.7, 2)
            # pistons
            for ch in objs["caliper"].children:
                assign(ch, mats["alu"])
        # suspension
        susp = build_suspension(tag, x, ysign, az, r_t)
        for s in susp:
            if s is None:
                continue
            if s.type == 'CURVE':
                assign(s, mats["spring"])
            else:
                assign(s, mats["susp"])
                smooth_angle(s, 40)
        all_objs[tag] = objs
    # passages de roues: ligners intérieurs
    build_arch_liners(mats)
    log("roues construites: 4")
    return all_objs

def build_arch_liners(mats):
    """Ligners de passage de roue (arc au-dessus de chaque roue)."""
    for (tag, x, ysign, az, r_t) in (("FL", 1.45, 1, 0.355, 0.355),
                                     ("FR", 1.45, -1, 0.355, 0.355),
                                     ("RL", -1.45, 1, 0.365, 0.365),
                                     ("RR", -1.45, -1, 0.365, 0.365)):
        r = r_t + 0.075
        y0 = ysign * 0.46
        y1 = ysign * 0.965
        bm = bmesh.new()
        a0, a1 = math.radians(8), math.radians(172)
        segs = 28
        rows = []
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            row = []
            for yy in (y0, y1):
                row.append(bm.verts.new((x + r * math.cos(a), yy, az + r * math.sin(a))))
            rows.append(row)
        for i in range(segs):
            A, B = rows[i], rows[i + 1]
            try:
                bm.faces.new((A[0], A[1], B[1], B[0]))
            except ValueError:
                pass
        bm.normal_update()
        liner = mesh_from_bm(f"LINER_Arch_{tag}", bm, "05_WHEELS")
        # épaisseur
        m = liner.modifiers.new("SOLID", 'SOLIDIFY')
        m.thickness = 0.012
        m.offset = 0
        deps = bpy.context.evaluated_depsgraph_get()
        ev = liner.evaluated_get(deps)
        me = bpy.data.meshes.new_from_object(ev)
        old = liner.data
        liner.data = me
        liner.modifiers.clear()
        if old.users == 0:
            bpy.data.meshes.remove(old)
        assign(liner, mats["plastic_matte"])
        smooth_angle(liner, 60)
