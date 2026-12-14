"""Carro (SUV) e pessoa (manequim de maquete) para o site, em GLB, modelados por script.
Uso: blender -b --factory-startup -P tools/blender/humanizacao.py
Saída: public/modelo/carro.glb e public/modelo/pessoa.glb (comprimir depois com o gltf_tools.mjs da skill blender-to-web).
Eixos do GLB: x = comprimento do carro (frente em +x), y = cima, z = largura.
"""
import math
import os

import bmesh
import bpy

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEST = os.path.join(REPO, "public", "modelo")
os.makedirs(DEST, exist_ok=True)


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(nome, cor, rough=.5, metal=0.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def perfil(nome, pts, largura, mat, bevel=.06, seg=3, y0=0.0):
    """Extruda um perfil lateral (x, altura) na largura (eixo Y do Blender) e arredonda as quinas."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0 - largura / 2, z)) for x, z in pts]
    b = [bm.verts.new((x, y0 + largura / 2, z)) for x, z in pts]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, seg, "ANGLE"
    for f in me.polygons:
        f.use_smooth = True
    return ob


def cilindro(nome, x, y, z, r, larg, mat, eixo="Y", seg=24, bevel=.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=larg, location=(x, y, z))
    ob = bpy.context.active_object
    ob.name = nome
    if eixo == "Y":
        ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments = bevel, 2
    bpy.ops.object.shade_smooth()
    return ob


def exportar(arquivo):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.convert(target="MESH")
    bpy.ops.export_scene.gltf(filepath=os.path.join(DEST, arquivo), export_format="GLB", export_texcoords=False,
                              export_normals=True, export_materials="EXPORT", export_apply=True, export_yup=True,
                              export_image_format="NONE")
    print("GLB", arquivo, flush=True)


# ---------------------------------------------------------------- carro (SUV médio, 4,45 × 1,82 × 1,62 m)
limpar()
pintura = material("pintura", (.55, .58, .6), rough=.28, metal=.6)
vidro = material("vidro_carro", (.03, .05, .06), rough=.05, metal=.2)
pneu = material("pneu", (.02, .02, .02), rough=.9)
roda = material("roda", (.6, .62, .64), rough=.3, metal=.9)
farol = material("farol", (.95, .95, .9), rough=.1)
lanterna = material("lanterna", (.5, .02, .02), rough=.2)
preto = material("plastico", (.04, .04, .045), rough=.7)
L, Wd = 4.45, 1.82
# carroceria: frente em +x; capô baixo, para-brisa inclinado, teto e traseira quase reta
corpo = [(-2.2, .38), (2.2, .38), (2.25, .62), (2.18, .86), (1.1, .98), (.45, 1.0), (-1.95, 1.02), (-2.22, .9), (-2.25, .55)]
perfil("carroceria", corpo, Wd, pintura, bevel=.09, seg=4)
cabine = [(.95, .98), (.05, 1.56), (-1.7, 1.58), (-2.05, 1.0)]
perfil("teto", cabine, Wd - .16, pintura, bevel=.07, seg=4)
janelas = [(.86, 1.0), (.08, 1.5), (-1.62, 1.52), (-1.96, 1.03)]
perfil("janelas", janelas, Wd - .12, vidro, bevel=.03, seg=2)
# para-choques e soleiras escuras
perfil("parachoque_d", [(2.1, .3), (2.3, .3), (2.32, .55), (2.1, .55)], Wd - .04, preto, bevel=.04)
perfil("parachoque_t", [(-2.32, .3), (-2.1, .3), (-2.1, .55), (-2.34, .55)], Wd - .04, preto, bevel=.04)
perfil("soleira", [(-1.6, .3), (1.5, .3), (1.5, .42), (-1.6, .42)], Wd + .02, preto, bevel=.03)
for s in (-1, 1):
    perfil("farol", [(2.12, .72), (2.24, .72), (2.2, .84), (2.06, .86)], .34, farol, bevel=.02, y0=s * .62)
    perfil("lanterna", [(-2.27, .72), (-2.2, .72), (-2.18, .9), (-2.24, .9)], .3, lanterna, bevel=.015, y0=s * .66)
    for x in (1.38, -1.38):
        cilindro("pneu", x, s * .78, .36, .36, .26, pneu, bevel=.05)
        cilindro("roda", x, s * .92, .36, .22, .02, roda, bevel=.0)
    perfil("retrovisor", [(.7, 1.05), (.92, 1.05), (.9, 1.18), (.72, 1.18)], .14, pintura, bevel=.03, y0=s * 1.0)
exportar("carro.glb")

# ---------------------------------------------------------------- pessoa (manequim de maquete, 1,74 m)
limpar()
pele = material("manequim", (.86, .84, .8), rough=.6)


def capsula(nome, a, b, r):
    (ax, ay, az), (bx, by, bz) = a, b
    d = math.dist(a, b)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=a)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=d, location=((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2))
    c = bpy.context.active_object
    dx, dy, dz = bx - ax, by - ay, bz - az
    c.rotation_euler = (math.atan2(math.hypot(dx, dy), dz) * 0, 0, 0)
    c.rotation_mode = "QUATERNION"
    from mathutils import Vector
    c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector((dx, dy, dz)))


for s in (-1, 1):
    capsula("perna", (0, s * .1, .08), (0, s * .1, .5), .075)
    capsula("coxa", (0, s * .1, .5), (0, s * .1, .9), .09)
    capsula("braco", (0, s * .22, 1.42), (.02, s * .25, 1.12), .055)
    capsula("antebraco", (.02, s * .25, 1.12), (.06, s * .24, .86), .048)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.055, location=(.07, s * .24, .8))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(.05, s * .1, .03))
    bpy.context.active_object.scale = (.26, .1, .06)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1, location=(0, 0, 1.2))
tronco = bpy.context.active_object
tronco.scale = (.13, .22, .34)
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=(0, 0, .93))
bpy.context.active_object.scale = (.13, .19, .12)
capsula("pescoco", (0, 0, 1.46), (0, 0, 1.53), .05)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1, location=(.01, 0, 1.63))
bpy.context.active_object.scale = (.105, .085, .12)
for ob in bpy.data.objects:
    ob.data.materials.clear()
    ob.data.materials.append(pele)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
bpy.ops.object.shade_smooth()
bpy.ops.object.join()
exportar("pessoa.glb")
