"""Prepara os carros do site a partir de modelos CC-BY (Sketchfab, via Objaverse). Créditos em public/modelo/CREDITOS.md.
Uso: blender -b --factory-startup -P tools/blender/carros.py -- <pasta com os .glb originais> <pasta de saída>
Cada carro sai em tamanho real, frente em +x, rodas no chão, uma malha por material, texturas de até 1024 px.
"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
# nome: (comprimento real em m, giro para a frente apontar para +x)
CARROS = {"punto": (3.76, 90), "logan": (4.25, 90), "amarok": (5.25, 90), "fusca": (4.07, -90), "cruze": (4.6, 90)}


def pratear(img):
    """Lataria laranja vira prata: tira a cor só dos pontos alaranjados da textura."""
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4)
    r, g, b = a[:, 0], a[:, 1], a[:, 2]
    mx, mn = a[:, :3].max(1), a[:, :3].min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    k = np.clip((sat - .35) / .25, 0, 1) * (r > g) * (g > b) * (g > r * .3)
    cinza = np.clip(mx * .82, 0, 1)
    for i, t in enumerate((.98, 1.0, 1.02)):
        a[:, i] = a[:, i] * (1 - k) + np.clip(cinza * t, 0, 1) * k
    img.pixels.foreach_set(a.ravel()); img.update(); img.pack()


for nome, (comp, giro) in CARROS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, nome + ".glb"))
    bpy.context.view_layer.update()
    # fora: a forma auxiliar dos ossos que o importador cria e o plano de sombra pintada do Punto
    for o in list(bpy.data.objects):
        if o.type == "MESH" and (o.name.startswith("Icosphere") or (o.data.materials and o.data.materials[0] and "shadow" in o.data.materials[0].name)):
            bpy.data.objects.remove(o)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        if o.data.users > 1: o.data = o.data.copy()
        o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in ms])
    lo, hi = P.min(0), P.max(0)
    s = comp / max(hi[0] - lo[0], hi[1] - lo[1])
    c = (lo + hi) / 2
    M = Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation((-c[0], -c[1], -lo[2]))
    for o in ms: o.data.transform(M)
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.join()
    ob = bpy.context.object; ob.name = ob.data.name = "carro_" + nome
    for o in list(bpy.data.objects):
        if o != ob: bpy.data.objects.remove(o)
    cores = {n.image for m in ob.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image
             and any(l.to_socket.name == "Base Color" or l.to_node.type in ("MIX", "MIX_RGB") for l in n.outputs[0].links)}
    for i in bpy.data.images:   # cor em 1024; relevo e brilho em 512
        t = 1024 if i in cores else 512
        if i.size[0] > t: i.scale(t, max(1, int(i.size[1] * t / i.size[0])))
    if nome == "punto":
        for m in ob.data.materials:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and n.outputs[0].links and any(l.to_socket.name == "Base Color" for l in n.outputs[0].links):
                    pratear(n.image)
    print("CARRO", nome, [round(v, 2) for v in ob.dimensions], len(ob.data.polygons), [(m.name, m.blend_method if hasattr(m, "blend_method") else "") for m in ob.data.materials], flush=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"carro_{nome}.glb"), export_format="GLB", export_yup=True, export_image_format="AUTO", export_animations=False)
