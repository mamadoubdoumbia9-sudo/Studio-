"""RÉALITÉ DÉCHIRÉE — Matériaux PBR + textures générées (embarquées dans le .blend)."""
import bpy, math
import numpy as np
from scommon import set_in, log

# ----------------------------------------------------------------------------
# Textures générées (numpy -> image Blender, packées)
# ----------------------------------------------------------------------------
def _img(name, arr, float_buf=False):
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    if arr.shape[-1] == 3:
        a = np.ones((h, w, 4), dtype=np.float32)
        a[..., :3] = arr
        arr = a
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, width=w, height=h, float_buffer=float_buf)
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.pack()
    return img

def gen_carbon_tex(size=512):
    """Twill 2x2 carbone (niveaux de gris + couleur)."""
    n = size
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    cell = n / 16.0
    cx = np.floor(xx / cell)
    cy = np.floor(yy / cell)
    # motif twill 2x2: alternance horizontal/vertical
    twill = ((cx + cy) % 4 < 2).astype(np.float32)
    u = (xx % cell) / cell
    v = (yy % cell) / cell
    # brillance du fil (ondulation)
    warp = np.sin(u * math.pi)          # fil horizontal
    weft = np.sin(v * math.pi)          # fil vertical
    g = twill * warp + (1 - twill) * weft
    g = 0.005 + 0.035 * (g ** 1.4)
    # fines striures de fibre
    stri = 0.012 * np.sin((xx + yy * 0.3) * 2.0)
    g = np.clip(g + stri, 0.02, 0.9)
    rgb = np.stack([g * 0.85, g * 0.9, g], axis=-1)  # léger bleu froid
    return _img("TEX_Carbon_Twill", rgb)

def gen_tread_tex(size=512):
    """Sculpture de gomme: blocs latéraux + rainures (bump)."""
    n = size
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    # u = circonférence (x), v = largeur (y)
    blocks = np.zeros((n, n), dtype=np.float32)
    rows = 18
    cols = 26
    for r in range(rows):
        shift = (r % 2) * 0.5
        y0 = r * n / rows
        y1 = y0 + n / rows * 0.72
        for c in range(cols):
            x0 = (c + shift) * n / cols
            x1 = x0 + n / cols * 0.68
            blocks[int(y0):max(int(y1), int(y0) + 1),
                   int(x0) % n:max(int(x1), int(x0) + 1) % n or n] = 1.0
            if int(x1) >= n:
                blocks[int(y0):max(int(y1), int(y0) + 1), 0:int(x1) - n] = 1.0
    # bord de la bande de roulement (v centrale)
    edge = np.abs(yy / n - 0.5)
    band = (edge < 0.30).astype(np.float32)
    g = 0.35 + 0.65 * blocks * band
    # rainure centrale
    g[(np.abs(yy / n - 0.5) < 0.02)] = 0.15
    # grain de gomme
    rng = np.random.default_rng(7)
    g = np.clip(g + rng.normal(0, 0.03, (n, n)), 0, 1)
    return _img("TEX_TireTread", np.stack([g] * 3, axis=-1))

def gen_screen_tex(name, kind="cluster"):
    """Écran numérique sobre (bleu électrique sur noir)."""
    if kind == "cluster":
        w, h = 768, 384
        arr = np.zeros((h, w, 3), dtype=np.float32)
        arr[..., :] = np.array([0.01, 0.015, 0.03])
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        blue = np.array([0.15, 0.55, 1.0])
        # deux anneaux de compte-tours
        for cx, r0 in ((w * 0.27, 130), (w * 0.73, 130)):
            d = np.sqrt((xx - cx) ** 2 + (yy - h * 0.52) ** 2)
            ring = (np.abs(d - r0) < 5)
            arr[ring] = blue * 0.8
            arc = (np.abs(d - r0) < 14) & (xx > cx) & (d > r0 - 14)
            arr[arc] = blue * 0.35
        # zone centrale
        arr[int(h * 0.30):int(h * 0.74), int(w * 0.44):int(w * 0.56)] = np.array([0.05, 0.12, 0.25])
        # petites barres
        for i in range(6):
            y0 = int(h * 0.80)
            arr[y0:y0 + 8, int(w * 0.10 + i * w * 0.14):int(w * 0.10 + i * w * 0.14) + 40] = blue * 0.6
        return _img(name, arr)
    else:
        w, h = 512, 768
        arr = np.zeros((h, w, 3), dtype=np.float32)
        arr[..., :] = np.array([0.01, 0.012, 0.02])
        blue = np.array([0.13, 0.5, 0.95])
        rng = np.random.default_rng(3)
        # cartes / tuiles
        for r in range(5):
            for c in range(2):
                y0 = int(h * (0.06 + r * 0.18))
                x0 = int(w * (0.06 + c * 0.48))
                arr[y0:y0 + int(h * 0.14), x0:x0 + int(w * 0.42)] = np.array([0.03, 0.05, 0.10])
                arr[y0:y0 + 6, x0:x0 + int(w * 0.42)] = blue * 0.7
        # bande basse
        arr[int(h * 0.94):, :] = blue * 0.25
        return _img(name, arr)

def gen_stitch_tex(size=256):
    """Couture (piqûre) pour cuir: points en diagonale."""
    n = size
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    g = np.full((n, n), 0.5, dtype=np.float32)
    # ligne de couture horizontale au centre
    d = np.abs(yy - n / 2)
    g[d < n * 0.06] = 0.35
    dash = ((xx // (n / 14)) % 2 == 0)
    g[(d < n * 0.03) & dash] = 0.9
    return _img(name, np.stack([g] * 3, axis=-1))

# ----------------------------------------------------------------------------
# Construction des matériaux
# ----------------------------------------------------------------------------
def _new_mat(name):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def build_all_materials():
    mats = {}

    # --- Peinture multicouche noir métallisé profond, reflets bleutés --------
    m, nt, b, out = _new_mat("CarPaint_DeepBlue_Black")
    set_in(b, "Base Color", (0.012, 0.016, 0.035, 1))
    set_in(b, "Metallic", 0.85)
    set_in(b, "Roughness", 0.32)
    set_in(b, "Coat Weight", 1.0)
    set_in(b, "Coat Roughness", 0.10)
    set_in(b, "Coat IOR", 1.5)
    set_in(b, "Specular IOR Level", 0.6)
    # écaillement métallique (flake)
    n_fl = nt.nodes.new("ShaderNodeTexNoise")
    n_fl.inputs["Scale"].default_value = 900.0
    n_fl.inputs["Detail"].default_value = 2.0
    n_cr = nt.nodes.new("ShaderNodeValToRGB")
    n_cr.color_ramp.elements[0].position = 0.42
    n_cr.color_ramp.elements[1].position = 0.58
    nt.links.new(n_fl.outputs["Fac"], n_cr.inputs["Fac"])
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.025
    nt.links.new(n_fl.outputs["Fac"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    # variation subtile de rugosité
    n_n2 = nt.nodes.new("ShaderNodeTexNoise")
    n_n2.inputs["Scale"].default_value = 25.0
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.inputs["To Min"].default_value = 0.26
    n_mr.inputs["To Max"].default_value = 0.38
    nt.links.new(n_n2.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], b.inputs["Roughness"])
    mats["paint"] = m

    # --- Carbone tissé 2x2 (texture embarquée, box projection) --------------
    carbon_img = bpy.data.images.get("TEX_Carbon_Twill") or gen_carbon_tex()
    m, nt, b, out = _new_mat("Carbon_Fiber_Twill")
    set_in(b, "Metallic", 0.15)
    set_in(b, "Roughness", 0.42)
    set_in(b, "Specular IOR Level", 0.3)
    set_in(b, "Coat Weight", 0.35)
    set_in(b, "Coat Roughness", 0.18)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14, 14, 14)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = carbon_img
    tex.projection = 'BOX'
    tex.projection_blend = 0.25
    tex.interpolation = 'Closest'
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.25
    n_bp.inputs["Distance"].default_value = 0.002
    nt.links.new(tex.outputs["Color"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    # refléter un peu la rugosité
    n_rv = nt.nodes.new("ShaderNodeValToRGB")
    n_rv.color_ramp.elements[0].color = (0.15, 0.15, 0.15, 1)
    n_rv.color_ramp.elements[1].color = (0.45, 0.45, 0.45, 1)
    nt.links.new(tex.outputs["Color"], n_rv.inputs["Fac"])
    nt.links.new(n_rv.outputs["Color"], b.inputs["Roughness"])
    mats["carbon"] = m

    # --- Verre automobile fumé ---------------------------------------------
    m, nt, b, out = _new_mat("Glass_Tinted")
    set_in(b, "Base Color", (0.35, 0.42, 0.5, 1))
    set_in(b, "Metallic", 0.0)
    set_in(b, "Roughness", 0.02)
    set_in(b, "Transmission Weight", 1.0)
    set_in(b, "IOR", 1.45)
    set_in(b, "Specular IOR Level", 0.5)
    # teinte via volume (absorption) pour crédibilité
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.4, 0.48, 0.58, 1)
    vol.inputs["Density"].default_value = 420.0
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    m.use_transparent_shadow = True if hasattr(m, "use_transparent_shadow") else None
    mats["glass"] = m

    # --- Caoutchouc pneu ----------------------------------------------------
    tread_img = bpy.data.images.get("TEX_TireTread") or gen_tread_tex()
    m, nt, b, out = _new_mat("Rubber_Tire")
    set_in(b, "Base Color", (0.015, 0.015, 0.016, 1))
    set_in(b, "Metallic", 0.0)
    set_in(b, "Roughness", 0.78)
    set_in(b, "Specular IOR Level", 0.35)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 1.0, 1.0)   # 4x autour
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = tread_img
    tex.extension = 'REPEAT'
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.55
    n_bp.inputs["Distance"].default_value = 0.004
    nt.links.new(tex.outputs["Color"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    # grain de gomme fin
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 400.0
    n_n.inputs["Detail"].default_value = 4.0
    n_bp2 = nt.nodes.new("ShaderNodeBump")
    n_bp2.inputs["Strength"].default_value = 0.12
    nt.links.new(n_n.outputs["Fac"], n_bp2.inputs["Height"])
    nt.links.new(n_bp2.outputs["Normal"], b.inputs["Normal"])
    mats["tire"] = m

    # --- Métaux -------------------------------------------------------------
    m, nt, b, out = _new_mat("Metal_Aluminium_Dark")
    set_in(b, "Base Color", (0.32, 0.33, 0.35, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.35)
    mats["alu"] = m

    m, nt, b, out = _new_mat("Metal_Titanium_Brushed")
    set_in(b, "Base Color", (0.42, 0.41, 0.39, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.42)
    set_in(b, "Anisotropic", 0.7)
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 60.0
    n_n.inputs["Distortion"].default_value = 0.2
    n_st = nt.nodes.new("ShaderNodeTexWave")
    n_st.inputs["Scale"].default_value = 120.0
    n_st.inputs["Distortion"].default_value = 6.0
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.08
    nt.links.new(n_st.outputs["Fac"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    mats["titanium"] = m

    m, nt, b, out = _new_mat("Metal_Steel_Brake")
    set_in(b, "Base Color", (0.45, 0.46, 0.47, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.28)
    # rainures concentriques (usure disque)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_w = nt.nodes.new("ShaderNodeTexWave")
    n_w.wave_type = 'RINGS'
    n_w.inputs["Scale"].default_value = 90.0
    nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.10
    nt.links.new(n_w.outputs["Fac"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    mats["steel"] = m

    m, nt, b, out = _new_mat("Rim_Gunmetal")
    set_in(b, "Base Color", (0.09, 0.095, 0.11, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.24)
    set_in(b, "Anisotropic", 0.4)
    mats["rim"] = m

    m, nt, b, out = _new_mat("Caliper_Blue_Anode")
    set_in(b, "Base Color", (0.03, 0.12, 0.55, 1))
    set_in(b, "Metallic", 0.9)
    set_in(b, "Roughness", 0.30)
    set_in(b, "Coat Weight", 0.5)
    mats["caliper"] = m

    m, nt, b, out = _new_mat("Exhaust_Titanium_Burnt")
    set_in(b, "Base Color", (0.25, 0.22, 0.20, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.35)
    # bleuissement de chaleur
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 8.0
    n_cr = nt.nodes.new("ShaderNodeValToRGB")
    n_cr.color_ramp.elements[0].color = (0.25, 0.22, 0.20, 1)
    n_cr.color_ramp.elements[1].color = (0.10, 0.14, 0.45, 1)
    nt.links.new(n_n.outputs["Fac"], n_cr.inputs["Fac"])
    nt.links.new(n_cr.outputs["Color"], b.inputs["Base Color"])
    mats["exhaust"] = m

    # --- Plastiques ---------------------------------------------------------
    m, nt, b, out = _new_mat("Plastic_Matte_Black")
    set_in(b, "Base Color", (0.0008, 0.0008, 0.001, 1))
    set_in(b, "Roughness", 0.95)
    set_in(b, "Specular IOR Level", 0.05)
    mats["plastic_matte"] = m

    m, nt, b, out = _new_mat("Plastic_Gloss_Black")
    set_in(b, "Base Color", (0.01, 0.01, 0.012, 1))
    set_in(b, "Roughness", 0.12)
    set_in(b, "Coat Weight", 0.7)
    mats["plastic_gloss"] = m

    # --- Grille métallique (maille) ----------------------------------------
    m, nt, b, out = _new_mat("Grille_Metal_Mesh")
    set_in(b, "Base Color", (0.03, 0.03, 0.035, 1))
    set_in(b, "Metallic", 0.9)
    set_in(b, "Roughness", 0.45)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_b = nt.nodes.new("ShaderNodeTexBrick")
    n_b.inputs["Scale"].default_value = 60.0
    n_b.inputs["Color1"].default_value = (0.02, 0.02, 0.022, 1)
    n_b.inputs["Color2"].default_value = (0.08, 0.08, 0.09, 1)
    n_b.inputs["Mortar"].default_value = (0.35, 0.35, 0.38, 1)
    n_b.inputs["Mortar Size"].default_value = 0.01
    nt.links.new(tc.outputs["Object"], n_b.inputs["Vector"])
    nt.links.new(n_b.outputs["Color"], b.inputs["Base Color"])
    mats["grille"] = m

    # --- LEDs ---------------------------------------------------------------
    m, nt, b, out = _new_mat("LED_White_Cold")
    set_in(b, "Base Color", (0.8, 0.9, 1.0, 1))
    set_in(b, "Emission Color", (0.75, 0.87, 1.0, 1))
    set_in(b, "Emission Strength", 3.5)
    set_in(b, "Roughness", 0.3)
    mats["led_white"] = m

    m, nt, b, out = _new_mat("LED_Blue_Electric")
    set_in(b, "Base Color", (0.1, 0.3, 1.0, 1))
    set_in(b, "Emission Color", (0.04, 0.22, 1.0, 1))
    set_in(b, "Emission Strength", 2.5)
    set_in(b, "Roughness", 0.3)
    mats["led_blue"] = m

    m, nt, b, out = _new_mat("LED_Red_Tail")
    set_in(b, "Base Color", (0.6, 0.02, 0.02, 1))
    set_in(b, "Emission Color", (1.0, 0.05, 0.03, 1))
    set_in(b, "Emission Strength", 3.5)
    set_in(b, "Roughness", 0.3)
    mats["led_red"] = m

    # --- Intérieur ----------------------------------------------------------
    m, nt, b, out = _new_mat("Leather_Black_Stitch")
    set_in(b, "Base Color", (0.007, 0.007, 0.008, 1))
    set_in(b, "Roughness", 0.58)
    set_in(b, "Specular IOR Level", 0.3)
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 250.0
    n_n.inputs["Detail"].default_value = 6.0
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.15
    nt.links.new(n_n.outputs["Fac"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    mats["leather"] = m

    m, nt, b, out = _new_mat("Alcantara_Soft")
    set_in(b, "Base Color", (0.009, 0.009, 0.010, 1))
    set_in(b, "Roughness", 0.95)
    set_in(b, "Specular IOR Level", 0.15)
    set_in(b, "Sheen Weight", 0.1) if node_has(b, "Sheen Weight") else None
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 500.0
    n_bp = nt.nodes.new("ShaderNodeBump")
    n_bp.inputs["Strength"].default_value = 0.10
    nt.links.new(n_n.outputs["Fac"], n_bp.inputs["Height"])
    nt.links.new(n_bp.outputs["Normal"], b.inputs["Normal"])
    mats["alcantara"] = m

    m, nt, b, out = _new_mat("Belt_Webbing")
    set_in(b, "Base Color", (0.022, 0.022, 0.026, 1))
    set_in(b, "Roughness", 0.9)
    mats["belt"] = m

    # --- Écrans -------------------------------------------------------------
    cluster_img = bpy.data.images.get("TEX_ScreenCluster") or gen_screen_tex("TEX_ScreenCluster", "cluster")
    center_img = bpy.data.images.get("TEX_ScreenCenter") or gen_screen_tex("TEX_ScreenCenter", "center")
    for nm, img, strength in (("Screen_Cluster_UI", cluster_img, 1.3),
                              ("Screen_Center_UI", center_img, 1.1)):
        m, nt, b, out = _new_mat(nm)
        set_in(b, "Base Color", (0.01, 0.01, 0.01, 1))
        set_in(b, "Roughness", 0.1)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tc.outputs["Generated"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        set_in(b, "Emission Strength", strength)
        mats["screen_cluster" if "Cluster" in nm else "screen_center"] = m

    m, nt, b, out = _new_mat("Screen_Off_Black")
    set_in(b, "Base Color", (0.008, 0.008, 0.01, 1))
    set_in(b, "Roughness", 0.08)
    set_in(b, "Coat Weight", 1.0)
    mats["screen_off"] = m

    # --- Studio -------------------------------------------------------------
    m, nt, b, out = _new_mat("Studio_Floor_Epoxy")
    set_in(b, "Base Color", (0.045, 0.047, 0.05, 1))
    set_in(b, "Metallic", 0.0)
    set_in(b, "Roughness", 0.22)
    set_in(b, "Specular IOR Level", 0.55)
    n_n = nt.nodes.new("ShaderNodeTexNoise")
    n_n.inputs["Scale"].default_value = 3.0
    n_n.inputs["Detail"].default_value = 8.0
    n_cr = nt.nodes.new("ShaderNodeValToRGB")
    n_cr.color_ramp.elements[0].color = (0.012, 0.013, 0.015, 1)
    n_cr.color_ramp.elements[1].color = (0.022, 0.023, 0.026, 1)
    nt.links.new(n_n.outputs["Fac"], n_cr.inputs["Fac"])
    nt.links.new(n_cr.outputs["Color"], b.inputs["Base Color"])
    n_n2 = nt.nodes.new("ShaderNodeTexNoise")
    n_n2.inputs["Scale"].default_value = 40.0
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.inputs["To Min"].default_value = 0.12
    n_mr.inputs["To Max"].default_value = 0.22
    nt.links.new(n_n2.outputs["Fac"], n_mr.inputs["Value"])
    nt.links.new(n_mr.outputs["Result"], b.inputs["Roughness"])
    mats["floor"] = m

    m, nt, b, out = _new_mat("Backdrop_Dark")
    set_in(b, "Base Color", (0.03, 0.031, 0.034, 1))
    set_in(b, "Roughness", 0.85)
    mats["backdrop"] = m

    # --- Suspension / mécanique --------------------------------------------
    m, nt, b, out = _new_mat("Suspension_Steel")
    set_in(b, "Base Color", (0.5, 0.5, 0.52, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.32)
    mats["susp"] = m

    m, nt, b, out = _new_mat("Spring_Titanium")
    set_in(b, "Base Color", (0.55, 0.5, 0.42, 1))
    set_in(b, "Metallic", 1.0)
    set_in(b, "Roughness", 0.3)
    mats["spring"] = m

    m, nt, b, out = _new_mat("Brake_Hose_Black")
    set_in(b, "Base Color", (0.02, 0.02, 0.02, 1))
    set_in(b, "Roughness", 0.7)
    mats["hose"] = m

    log("matériaux créés:", len(bpy.data.materials))
    return mats

def node_has(node, name):
    return node.inputs.get(name) is not None
