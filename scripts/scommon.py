"""RÉALITÉ DÉCHIRÉE — Phase 1 — Utilitaires communs (Blender 5.0 / bpy headless)."""
import bpy, math, bmesh
from mathutils import Vector, Matrix

# ----------------------------------------------------------------------------
# Dimensions de réference (mètres)
# ----------------------------------------------------------------------------
L_HALF = 2.40           # demi-longueur (nez +2.40, queue -2.40) -> 4.80 m
W_HALF = 1.025          # demi-largeur max -> 2.05 m
H_MAX = 1.20            # hauteur
WHEELBASE_HALF = 1.45   # empattement 2.90 m
R_TIRE_F = 0.355        # rayon pneu avant (20")
R_TIRE_R = 0.365        # rayon pneu arrière (21")
R_RIM_F = 0.254
R_RIM_R = 0.267
TIRE_W_F = 0.30
TIRE_W_R = 0.34
HUB_Y = 0.82            # demi-voie (centre de roue)
AXLE_Z_F = R_TIRE_F
AXLE_Z_R = R_TIRE_R

COLLECTIONS = [
    "01_CAR_BODY", "02_FRONT_DETAILS", "03_REAR_DETAILS", "04_SIDE_DETAILS",
    "05_WHEELS", "06_BRAKES", "07_INTERIOR", "08_GLASS", "09_LIGHTS",
    "10_MECHANICAL_PARTS", "11_MATERIALS_SUPPORT", "12_STUDIO", "13_CAMERAS",
]

# ----------------------------------------------------------------------------
# Collections
# ----------------------------------------------------------------------------
def ensure_collections():
    root = bpy.context.scene.collection
    cols = {}
    for name in COLLECTIONS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            root.children.link(c)
        cols[name] = c
    return cols

def link_to(obj, col_name):
    """Déplace obj vers la collection nommée (une seule collection)."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    bpy.data.collections[col_name].objects.link(obj)

# ----------------------------------------------------------------------------
# Création de mesh / objets
# ----------------------------------------------------------------------------
def new_obj(name, mesh, col_name):
    mesh.name = name
    obj = bpy.data.objects.new(name, mesh)
    bpy.data.collections[col_name].objects.link(obj)
    return obj

def mesh_from_bm(name, bm, col_name):
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_obj(name, me, col_name)

# ----------------------------------------------------------------------------
# Interpolation Catmull-Rom sur clés (x croissant)
# ----------------------------------------------------------------------------
def catmull(keys, x):
    """Interpolation Catmull-Rom bornée sur clés (x, v) triées par x croissant."""
    if x <= keys[0][0]:
        return keys[0][1]
    if x >= keys[-1][0]:
        return keys[-1][1]
    i = 0
    while i < len(keys) - 2 and keys[i + 1][0] < x:
        i += 1
    x0, v0 = keys[i]
    x1, v1 = keys[i + 1]
    x_1, v_1 = keys[i - 1] if i > 0 else (2 * x0 - x1, 2 * v0 - v1)
    x2, v2 = keys[i + 2] if i + 2 < len(keys) else (2 * x1 - x0, 2 * v1 - v0)
    h = x1 - x0
    t = (x - x0) / h if h != 0 else 0.0
    # pentes (non uniformes) bornées pour éviter les boucles
    d0 = (v1 - v_1) / (x1 - x_1) if (x1 - x_1) != 0 else 0.0
    d1 = (v2 - v0) / (x2 - x0) if (x2 - x0) != 0 else 0.0
    m0 = d0 * h
    m1 = d1 * h
    lim = 2.0 * abs(v1 - v0) + 1e-9
    m0 = max(-lim, min(lim, m0))
    m1 = max(-lim, min(lim, m1))
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * v0 + (t3 - 2 * t2 + t) * m0 +
            (-2 * t3 + 3 * t2) * v1 + (t3 - t2) * m1)

def cr_spline(pts, t, n):
    """Spline Catmull-Rom ouverte sur pts (liste de Vector 2D/3D), échantillonnée n fois."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    segs = len(P) - 3
    out = []
    for k in range(n):
        u = t * segs
        i = min(int(u), segs - 1)
        tt = u - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        t2, t3 = tt * tt, tt * tt * tt
        pt = 0.5 * ((2 * p1) + (-p0 + p2) * tt + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                    (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        out.append(pt)
    return out

# ----------------------------------------------------------------------------
# Construction de loft (surface paramétrique ferme)
# ----------------------------------------------------------------------------
def build_loft(name, stations, section_fn, col_name, tip_front=None, tip_rear=None, n_sec=19):
    """
    stations: liste triée avant->arriere (x décroissant) de dicts de paramètres.
    section_fn(st, n) -> liste de n points (y,z) du demi-profil haut->bas (y>=0).
    Le ring complet = demi-profil + miroir (sans pôles dupliqués).
    """
    rings = []          # liste de liste de (x,y,z)
    for st in stations:
        half = section_fn(st, n_sec)          # n_sec pts: de (0,zt) a (0,zb)
        ring = []
        for (y, z) in half:
            ring.append((st["x"], y, z))
        for (y, z) in reversed(half[1:-1]):
            ring.append((st["x"], -y, z))
        rings.append(ring)

    bm = bmesh.new()
    vrings = []
    for ring in rings:
        vrings.append([bm.verts.new(p) for p in ring])
    n_r = len(rings[0])
    for i in range(len(rings) - 1):
        a, b = vrings[i], vrings[i + 1]
        for j in range(n_r):
            j2 = (j + 1) % n_r
            try:
                bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError:
                pass
    # caps en éventail (orientation cohérente avec les quads)
    if tip_front is not None:
        tip = bm.verts.new(tip_front)
        ring = vrings[0]
        for j in range(n_r):
            j2 = (j + 1) % n_r
            try:
                bm.faces.new((ring[j2], ring[j], tip))
            except ValueError:
                pass
    if tip_rear is not None:
        tip = bm.verts.new(tip_rear)
        ring = vrings[-1]
        for j in range(n_r):
            j2 = (j + 1) % n_r
            try:
                bm.faces.new((ring[j], ring[j2], tip))
            except ValueError:
                pass
    bm.normal_update()
    # orientation correcte (normales sortantes) — pondérée par les aires
    bm.faces.ensure_lookup_table()
    vol = 0.0
    for f in bm.faces:
        c = f.calc_center_median()
        vol += c.dot(f.normal) * f.calc_area()
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_obj(name, me, col_name)

# ----------------------------------------------------------------------------
# Modificateurs (application context-free)
# ----------------------------------------------------------------------------
def _apply_eval(obj, deps):
    ev = obj.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ev)
    old = obj.data
    obj.data = me
    obj.modifiers.clear()
    if old.users == 0:
        bpy.data.meshes.remove(old)

def bool_cut(target, cutter, op='DIFFERENCE', keep_cutter=False):
    m = target.modifiers.new("BOOL", 'BOOLEAN')
    m.operation = op
    if hasattr(m, "solver"):
        m.solver = 'EXACT'
    m.object = cutter
    deps = bpy.context.evaluated_depsgraph_get()
    _apply_eval(target, deps)
    if not keep_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return target

def solidify(obj, thickness, offset=-1.0):
    m = obj.modifiers.new("SOLID", 'SOLIDIFY')
    m.thickness = thickness
    m.offset = offset
    if hasattr(m, "use_even_offset"):
        m.use_even_offset = False
    deps = bpy.context.evaluated_depsgraph_get()
    _apply_eval(obj, deps)
    return obj

def bevel_mod(obj, width=0.004, angle=0.6, segments=2):
    m = obj.modifiers.new("BEVEL", 'BEVEL')
    m.width = width
    m.limit_method = 'ANGLE'
    m.angle_limit = angle
    m.segments = segments
    if hasattr(m, "harden_normals"):
        m.harden_normals = True
    return m

def subsurf_mod(obj, levels=1, render_levels=2):
    m = obj.modifiers.new("SUBSURF", 'SUBSURF')
    m.levels = levels
    m.render_levels = render_levels
    return m

# ----------------------------------------------------------------------------
# Boîtes / cylindres comme cutters (objets simples, nommés)
# ----------------------------------------------------------------------------
def make_box(name, center, size, col_name="11_MATERIALS_SUPPORT", rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    M = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return mesh_from_bm(name, bm, col_name)

def make_cyl(name, radius, depth, center, axis='Z', col_name="11_MATERIALS_SUPPORT", verts=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=radius, radius2=radius, depth=depth)
    if axis == 'Y':
        M = Matrix.Rotation(math.radians(90), 4, 'X')
    elif axis == 'X':
        M = Matrix.Rotation(math.radians(90), 4, 'Y')
    else:
        M = Matrix.Identity(4)
    M = Matrix.Translation(Vector(center)) @ M
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return mesh_from_bm(name, bm, col_name)

def box_boolean(target, center, size, op='DIFFERENCE', name="CUT", rot=(0, 0, 0)):
    cutter = make_box(name, center, size, rot=rot)
    return bool_cut(target, cutter, op)

# ----------------------------------------------------------------------------
# Extraction de panneaux (shell depuis les faces dans une boîte)
# ----------------------------------------------------------------------------
def faces_in_box(me, center, size, margin=0.0):
    """Indices des faces dont le centre est dans la boîte."""
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2 + margin, size[1] / 2 + margin, size[2] / 2 + margin
    idx = []
    for p in me.polygons:
        c = p.center
        if abs(c.x - cx) <= sx and abs(c.y - cy) <= sy and abs(c.z - cz) <= sz:
            idx.append(p.index)
    return idx

def verts_in_box(me, center, size, grow=0.03):
    """Indices des faces ayant au moins un vertex dans la boîte (grow inclus)."""
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2 + grow, size[1] / 2 + grow, size[2] / 2 + grow
    idx = set()
    for p in me.polygons:
        for vi in p.vertices:
            v = me.vertices[vi].co
            if abs(v.x - cx) <= sx and abs(v.y - cy) <= sy and abs(v.z - cz) <= sz:
                idx.add(p.index)
                break
    return idx

def clamp_to_box(obj, center, size):
    """Ressere tous les vertices sur la boîte (arêtes franches, pas de boolean)."""
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    me = obj.data
    for v in me.vertices:
        if v.co.x > cx + hx: v.co.x = cx + hx
        elif v.co.x < cx - hx: v.co.x = cx - hx
        if v.co.y > cy + hy: v.co.y = cy + hy
        elif v.co.y < cy - hy: v.co.y = cy - hy
        if v.co.z > cz + hz: v.co.z = cz + hz
        elif v.co.z < cz - hz: v.co.z = cz - hz
    me.update()
    # fusion des vertices proches + suppression des faces dégénérées
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if f.calc_area() < 1e-9]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me)
    bm.free()
    me.update()

def extract_panel(src, name, center, size, thickness=0.025, col_name=None,
                  clean_center=None, clean_size=None, offset_out=0.004):
    """Extrait les faces de src dans la boîte, épile au plan, solidifie, proud."""
    idx = verts_in_box(src.data, center, size)
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.faces.ensure_lookup_table()
    keep = [f for f in bm.faces if f.index in set(idx)]
    bm2 = bmesh.new()
    vmap = {}
    for f in keep:
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = bm2.verts.new(v.co)
        try:
            bm2.faces.new([vmap[v.index] for v in f.verts])
        except ValueError:
            pass
    bm.free()
    bm2.normal_update()
    me = bpy.data.meshes.new(name)
    bm2.to_mesh(me)
    bm2.free()
    obj = new_obj(name, me, col_name or src.users_collection[0].name)
    # découpe nette sur le plan de la boîte nette (avant épaisseur)
    if clean_center is not None:
        clamp_to_box(obj, clean_center, clean_size)
    solidify(obj, thickness, offset=-1.0)
    # décalage vers l'extérieur (proud)
    if offset_out:
        deps = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(deps)
        me2 = bpy.data.meshes.new_from_object(ev)
        obj.data = me2
        obj.modifiers.clear()
        nv = me2.vertices
        acc = [Vector((0, 0, 0)) for _ in nv]
        for p in me2.polygons:
            for li in p.loop_indices:
                acc[me2.loops[li].vertex_index] += p.normal
        for i, v in enumerate(nv):
            n = acc[i]
            if n.length > 1e-9:
                v.co += n.normalized() * offset_out
        me2.update()
    # normales cohérentes (coque fermée après solidify)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj

def delete_faces_in(src, center, size):
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.faces.ensure_lookup_table()
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    kill = [f for f in bm.faces
            if abs(f.calc_center_median().x - cx) <= sx and
               abs(f.calc_center_median().y - cy) <= sy and
               abs(f.calc_center_median().z - cz) <= sz]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(src.data)
    bm.free()
    src.data.update()

# ----------------------------------------------------------------------------
# Lissage d'angles (remplace autosmooth)
# ----------------------------------------------------------------------------
def smooth_angle(obj, angle_deg=42.0, smooth=True):
    me = obj.data
    for p in me.polygons:
        p.use_smooth = smooth
    cos_lim = math.cos(math.radians(angle_deg))
    # arêtes vives entre faces à dièdre > angle
    edge_faces = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            edge_faces.setdefault(ek, []).append(p.normal)
    emap = {}
    for e in me.edges:
        emap[e.key] = e
    for ek, normals in edge_faces.items():
        if len(normals) == 2 and normals[0].dot(normals[1]) < cos_lim:
            e = emap.get(ek)
            if e is not None:
                e.use_edge_sharp = True
    me.update()

# ----------------------------------------------------------------------------
# Caméras / lumières
# ----------------------------------------------------------------------------
def add_camera(name, location, target, lens=80, sensor=36, col_name="13_CAMERAS"):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    if hasattr(cd, "dof"):
        cd.dof.use_dof = False
    cam = bpy.data.objects.new(name, cd)
    cam.location = location
    bpy.data.collections[col_name].objects.link(cam)
    point_at(cam, target)
    return cam

def point_at(obj, target, track='-Z', up='Y'):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat(track, up).to_euler()

def add_area_light(name, location, target, size, size_y, energy, color=(1, 1, 1),
                   col_name="12_STUDIO"):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    ob.location = location
    bpy.data.collections[col_name].objects.link(ob)
    if target is not None:
        point_at(ob, target)
    return ob

# ----------------------------------------------------------------------------
# Matériaux: helper d'affectation
# ----------------------------------------------------------------------------
def assign(obj, mat):
    if obj.data is None:
        return
    if hasattr(obj.data, "materials"):
        obj.data.materials.clear()
        obj.data.materials.append(mat)

def set_in(node, name, value):
    inp = node.inputs.get(name)
    if inp is not None:
        try:
            inp.default_value = value
            return True
        except Exception:
            return False
    return False

def log(*a):
    print("[BUILD]", *a, flush=True)
