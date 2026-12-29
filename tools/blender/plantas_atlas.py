"""Fotografa as plantas reais (Poly Haven, CC0) de lado, com fundo transparente, e monta o atlas plantas.webp da maquete.
  blender -b --factory-startup -P tools/blender/plantas_atlas.py -- <pasta de saida>
4x4 células: linha 0 = vinca (4 variações), 1 = heliophila x2 e ursinia x2, 2 = searsia x4 (cerca/arbusto), 3 = shrub_03 x2 e shrub_02 x2"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
FORA = sys.argv[sys.argv.index("--") + 1]; BIB = "E:/Claude/biblioteca/polyhaven/modelos"; C = 320
s = bpy.context.scene; bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
s.render.engine = "CYCLES"; s.cycles.samples = 48; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = C
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
s.cycles.device = "GPU"; s.view_settings.view_transform = "Standard"; s.render.image_settings.color_mode = "RGBA"
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.15
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.type = "ORTHO"
A = np.zeros((4 * C, 4 * C, 4), np.float32); PROP = []
def foto(objs, cel, giro, el=14):
    for o in s.objects:
        if o.type == "MESH": o.hide_render = o not in objs
    P = [o.matrix_world @ Vector(b) for o in objs for b in o.bound_box]
    mn = Vector([min(q[i] for q in P) for i in range(3)]); mx = Vector([max(q[i] for q in P) for i in range(3)]); c = (mn + mx) / 2
    a, e = math.radians(giro), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    cam.location = c + d * 20; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); cam.data.ortho_scale = max(mx.z - mn.z, (mx.xy - mn.xy).length * .8) * 1.02
    f = os.path.join(FORA, "cel.png"); s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"; v = np.empty(C * C * 4, np.float32); im.pixels.foreach_get(v); bpy.data.images.remove(im)
    l, k = cel; A[(3 - l) * C:(4 - l) * C, k * C:(k + 1) * C] = v.reshape(C, C, 4); print("CEL", cel, round(mx.z - mn.z, 2), flush=True)
for l, L in enumerate(([("periwinkle_plant", 4)], [("flower_heliophila", 2), ("flower_ursinia", 2)], [("searsia_lucida", 4)], [("shrub_03", 2), ("shrub_02", 2)])):
    k = 0
    for n, q in L:
        antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{BIB}/{n}/{n}_2k.gltf"); bpy.context.view_layer.update()
        O = sorted([o for o in set(bpy.data.objects) - antes if o.type == "MESH"], key=lambda o: o.name)
        O = [o for o in O if "LOD0" in o.name] or O
        for i in range(q): foto([O[i % len(O)]], (l, k), i * 67); k += 1
        for o in set(bpy.data.objects) - antes: bpy.data.objects.remove(o)
# cor das folhas espalhada para fora do recorte (evita borda preta)
from numpy import roll
rgb, al = A[..., :3].copy(), A[..., 3:].copy(); m = (al > .5).astype(np.float32); acc = rgb * m
for _ in range(24):
    n_ = sum(roll(m, (dy, dx), (0, 1)) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))); a_ = sum(roll(acc, (dy, dx), (0, 1)) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    novo = (m < .5) & (n_ > 0); acc = np.where(novo, a_ / np.maximum(n_, 1), acc); m = np.where(novo, 1, m)
im = bpy.data.images.new("plantas", 4 * C, 4 * C, alpha=True); im.alpha_mode = "CHANNEL_PACKED"; im.colorspace_settings.name = "Non-Color"
im.pixels.foreach_set(np.concatenate((acc, al), 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(FORA, "plantas.png"); im.file_format = "PNG"; im.save()
