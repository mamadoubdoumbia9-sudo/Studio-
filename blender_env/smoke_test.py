import bpy, sys, os
print("Blender:", bpy.app.version_string)
# clean default scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 8
sc.render.resolution_x = 320
sc.render.resolution_y = 240
sc.render.image_settings.file_format = 'PNG'
# simple scene: sphere + light + camera
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0,0,0))
obj = bpy.context.active_object
mat = bpy.data.materials.new("TestMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.8, 0.1, 0.1, 1)
bsdf.inputs["Metallic"].default_value = 1.0
obj.data.materials.append(mat)
bpy.ops.object.light_add(type='SUN', location=(3,-3,5))
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam)
cam.location = (4,-4,2)
import mathutils
direction = mathutils.Vector((0,0,0)) - cam.location
cam.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
sc.camera = cam
out = "/home/user/Studio-/blender_env/smoke.png"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("render exists:", os.path.exists(out), os.path.getsize(out) if os.path.exists(out) else 0)
# save + reopen
blend = "/home/user/Studio-/blender_env/smoke.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend)
bpy.ops.wm.open_mainfile(filepath=blend)
print("reopened objects:", len(bpy.data.objects), "materials:", len(bpy.data.materials))
print("SMOKE OK")
