"""RÉALITÉ DÉCHIRÉE — Rendu de contrôle des caméras (étape I)."""
import sys, os, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

OUT_BLEND = "/home/user/Studio-/livrables/Realite_DeChiree_Hypercar_Phase1.blend"
RENDER_DIR = "/home/user/Studio-/livrables/renders"

def parse_args():
    a = {"cams": [], "samples": None, "res": None, "blend": OUT_BLEND, "prefix": ""}
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--samples":
            a["samples"] = int(args[i + 1]); i += 2
        elif args[i] == "--res":
            w, h = args[i + 1].split("x"); a["res"] = (int(w), int(h)); i += 2
        elif args[i] == "--blend":
            a["blend"] = args[i + 1]; i += 2
        elif args[i] == "--prefix":
            a["prefix"] = args[i + 1]; i += 2
        else:
            a["cams"].append(args[i]); i += 1
    return a

def main():
    a = parse_args()
    bpy.ops.wm.open_mainfile(filepath=a["blend"])
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    if a["samples"]:
        sc.cycles.samples = a["samples"]
    sc.cycles.use_denoising = True
    if a["res"]:
        sc.render.resolution_x, sc.render.resolution_y = a["res"]
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    os.makedirs(RENDER_DIR, exist_ok=True)
    cams = a["cams"] or [o.name for o in bpy.data.objects if o.type == 'CAMERA']
    for cname in cams:
        cam = bpy.data.objects.get(cname)
        if cam is None:
            print("[RENDER] caméra introuvable:", cname, flush=True)
            continue
        sc.camera = cam
        out = os.path.join(RENDER_DIR, f"{a['prefix']}{cname}.png")
        sc.render.filepath = out
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] {cname} -> {out} ({time.time()-t:.1f}s)", flush=True)

if __name__ == "__main__":
    main()
