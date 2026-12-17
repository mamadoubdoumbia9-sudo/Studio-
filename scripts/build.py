"""RÉALITÉ DÉCHIRÉE — Orchestrateur de construction par étapes (A→K)."""
import sys, os, time, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

OUT_BLEND = "/home/user/Studio-/livrables/Realite_DeChiree_Hypercar_Phase1.blend"

def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.length_unit = 'METERS'
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 128
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    if hasattr(sc.cycles, "denoiser"):
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 10
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.glossy_bounces = 6
    sc.cycles.diffuse_bounces = 4
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    # gestion des couleurs: AgX (Blender >= 4.0)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.view_settings.exposure = 0.45
    return sc

STAGES = {}

def stage(name):
    def deco(fn):
        STAGES[name] = fn
        return fn
    return deco

@stage("materials")
def st_materials(ctx):
    import smaterials
    ctx["mats"] = smaterials.build_all_materials()

@stage("body")
def st_body(ctx):
    import sbody
    sbody.build_body(ctx["mats"])

@stage("wheels")
def st_wheels(ctx):
    import swheels
    swheels.build_wheels(ctx["mats"])

@stage("interior")
def st_interior(ctx):
    import sinterior
    sinterior.build_interior(ctx["mats"])

@stage("details")
def st_details(ctx):
    import sdetails
    sdetails.build_details(ctx["mats"])

@stage("studio")
def st_studio(ctx):
    import sstudio
    sstudio.build_studio(ctx["mats"])

@stage("finalise")
def st_finalise(ctx):
    # nom d'identité du projet
    bpy.context.scene.name = "Realite_DeChiree_Vehicle_Main"
    # sauvegarde
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("[BUILD] sauvegardé:", OUT_BLEND, flush=True)

def main():
    names = sys.argv[1:] if len(sys.argv) > 1 else ["materials", "body", "wheels",
                                                    "interior", "details", "studio", "finalise"]
    t0 = time.time()
    ctx = {}
    # scène fraîche sauf si on reprend explicitement
    fresh_scene()
    for n in names:
        if n not in STAGES:
            print("[BUILD] étape inconnue:", n, flush=True)
            continue
        t = time.time()
        print(f"[BUILD] === étape: {n} ===", flush=True)
        try:
            STAGES[n](ctx)
        except Exception:
            traceback.print_exc()
            print(f"[BUILD] ÉCHEC étape {n}", flush=True)
            sys.exit(1)
        print(f"[BUILD] étape {n} OK ({time.time()-t:.1f}s)", flush=True)
    print(f"[BUILD] terminé en {time.time()-t0:.1f}s", flush=True)

if __name__ == "__main__":
    main()
