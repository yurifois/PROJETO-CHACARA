"""Renderiza fotos da cena já montada (chacara.blend, gravada por realista.py --blend 1), sem montar tudo de novo.
  blender -b <chacara.blend> -P tools/blender/realista_fotos.py -- --vistas foto604,portao --res 1920x1080 --samples 160 --name final
Opções: --cam x,y,z,tx,ty,tz,lens (altura absoluta)  --sol az,elev,força  --sky força  --exposure EV"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realista_voo as V
a = sys.argv[sys.argv.index("--") + 1:]
O = {a[i][2:]: a[i + 1] for i in range(0, len(a), 2)}
s = bpy.context.scene
w, h = O.get("res", "1920x1080").split("x")
s.render.resolution_x, s.render.resolution_y = int(w), int(h); s.render.resolution_percentage = 100
s.cycles.samples = int(O.get("samples", 160)); s.render.use_persistent_data = True
s.render.use_simplify = True; s.cycles.texture_limit_render = O.get("tex", "1024")   # cabe em 8 GB de vídeo com outros programas abertos
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
s.cycles.device = "GPU"
if "sol" in O:
    az, el, f = [float(v) for v in O["sol"].split(",")]
    so = bpy.data.objects["sol"]; so.data.energy = f
    az, el = math.radians(az), math.radians(el)
    so.rotation_euler = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).to_track_quat("Z", "Y").to_euler()
if "sky" in O:
    s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = float(O["sky"])
if "exposure" in O:
    s.view_settings.exposure = float(O["exposure"])
if "cor" in O:
    h = O["cor"]; bpy.data.lights["sol"].color = [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
if "hdri" in O:
    next(n for n in s.world.node_tree.nodes if n.type == "TEX_ENVIRONMENT").image = bpy.data.images.load("E:/Claude/biblioteca/polyhaven/hdri/" + O["hdri"] + "_4k.hdr")
if "skyrot" in O:
    next(n for n in s.world.node_tree.nodes if n.type == "MAPPING").inputs["Rotation"].default_value[2] = math.radians(float(O["skyrot"]))
if "noite" in O:            # luzes acesas: vidros da casa 1, piscina iluminada por dentro e balizadores
    def emite(mat, cor, f):
        for m in bpy.data.materials:
            if m.name.split(".")[0] == mat:
                N, L = m.node_tree.nodes, m.node_tree.links; b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
                if not b:               # vidro puro: soma a luz do cômodo por trás
                    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*cor, 1); e.inputs[1].default_value = f
                    ad = N.new("ShaderNodeAddShader"); L.new(out.inputs["Surface"].links[0].from_socket, ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs["Surface"]); continue
                b.inputs["Emission Color"].default_value = (*cor, 1); b.inputs["Emission Strength"].default_value = f
    k = float(O["noite"]); emite("vidro_escuro", (1, .5, .18), .2 * k); emite("persiana", (1, .5, .2), .1 * k)
    for m in bpy.data.materials:        # cômodo iluminado por dentro: claro em cima, móveis e cortinas escurecendo embaixo
        if m.name.split(".")[0] == "vidro_escuro":
            N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
            g = N.new("ShaderNodeNewGeometry").outputs["Position"]; sp = N.new("ShaderNodeSeparateXYZ"); L.new(g, sp.inputs[0])
            r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = 6.0; r.inputs[2].default_value = 8.1; r.inputs[3].default_value = .12; r.inputs[4].default_value = 1.0; L.new(sp.outputs["Z"], r.inputs[0])
            nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.1; nz.inputs["Detail"].default_value = 3; L.new(g, nz.inputs["Vector"])
            mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(r.outputs[0], mu.inputs[0]); L.new(nz.outputs[0], mu.inputs[1])
            m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = .55 * k; L.new(mu.outputs[0], m2.inputs[0]); L.new(m2.outputs[0], b.inputs["Emission Strength"])
    wn, wl = s.world.node_tree.nodes, s.world.node_tree.links; bg = wn["Background"]; src = bg.inputs["Color"].links[0].from_socket
    az_ = wn.new("ShaderNodeVectorMath"); az_.operation = "MULTIPLY"; az_.inputs[1].default_value = (.3, .52, 1.15); wl.new(src, az_.inputs[0]); wl.new(az_.outputs[0], bg.inputs["Color"])
    def luz(x, z, y, f, cor=(1, .62, .32), r=.08):
        l = bpy.data.lights.new("luz", "POINT"); l.energy = f * k; l.color = cor; l.shadow_soft_size = r
        o = bpy.data.objects.new("luz", l); o.location = (x, -z, y); s.collection.objects.link(o)
    for x in (-57, -54.4, -51.8): luz(x, -42.3, 2.75, 45, (.55, .85, 1), .15); luz(x, -39.1, 2.75, 45, (.55, .85, 1), .15)
    for x in (-58, -53.6, -49): luz(x, -49.9, 7.7, 40)
    for x, z in ((-66.2, -36.7), (-67.8, -42.4), (-44.2, -43.4), (-47.2, -34.2), (-66, -47.2), (-57, -47.4), (-42.6, -52.6)): luz(x, z, 4.15, 22, r=.04)
    emite("vidro", (1, .55, .22), 1.1 * k); emite("vidro_c3", (1, .55, .22), 1.1 * k); emite("vidro_varanda", (1, .55, .22), .25 * k)
    for x, z, y, f in ((-61.5, -58, 7.6, 60), (-64, -55, 7.4, 40),                                             # varanda da casa 1
                       (-30.9, 10.3, 4.9, 30), (-32.8, 15.3, 4.9, 30), (-34.3, 20.5, 4.9, 30), (-33.2, 24.9, 4.9, 35), (-29, 24.6, 4.9, 35),   # casa 2
                       (-3.5, -16.5, 5.5, 60), (3, -11.2, 5.3, 40), (-7.8, -23, 5.2, 30), (20, -14, 5.2, 35), (27, -14, 5.2, 30),            # casas 3 e 4
                       (46.1, 46, 4.6, 40), (50, 52.5, 4.4, 35), (57.5, 52.5, 4.4, 35), (65, 52.5, 4.4, 35), (38.5, 58, 3.9, 35),            # caseiro
                       (-110.4, -8.4, 5.0, 45), (-110.4, -3.6, 5.0, 45), (-108.8, -6, 5.2, 45)): luz(x, z, y, f)                             # portão
    for x in (-21.5, -16.5, -11.5, -6.5, -1.5): luz(x, -70.7, 7.9, 55, (1, .8, .55), .15)                      # horta por dentro
    for x, z in ((-114, -10), (-118, -12), (-114, -2), (-118, 0), (-27, 4), (-38, 20), (-12, -8), (30, 56), (-14, -62), (-2, -63)): luz(x, z, V.chao(x, z) + .35, 20, r=.04)
pasta = os.path.dirname(bpy.data.filepath)
V.ajustes()
if "cam" in O:
    v = [float(x) for x in O["cam"].split(",")]
    c = bpy.data.cameras.new("livre"); o = bpy.data.objects.new("livre", c); s.collection.objects.link(o)
    o.location = (v[0], -v[2], v[1]); o.rotation_euler = (Vector((v[3], -v[5], v[4])) - o.location).to_track_quat("-Z", "Y").to_euler(); c.lens = v[6]; c.clip_end = 3000
    O["vistas"] = "livre"
CJ = json.load(open(os.path.join(pasta, "cams.json")))
def camera(n):
    if n not in CJ:
        return bpy.data.objects[n]
    cm = CJ[n]; c = bpy.data.cameras.new(n); o = bpy.data.objects.new(n, c); s.collection.objects.link(o); c.lens = cm["lens"]; c.clip_end = 3000
    o.matrix_world = Matrix.Translation(cm["C"]) @ (Matrix(cm["R"]).transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4()
    return o
if "voo" in O:              # --voo aerea-portao,portao-horta : quadros de cada voo em <pasta>/voos/<nome>/0000.jpg
    V.voar(O["voo"].split(","), camera, pasta, O)
else:
    for n in O["vistas"].split(","):
        s.camera = camera(n); s.render.filepath = os.path.join(pasta, O.get("name", "f") + "_" + n + ".png")
        bpy.ops.render.render(write_still=True); print("PRONTO", s.render.filepath, flush=True)
