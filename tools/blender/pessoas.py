"""Prepara as pessoas e os bichos do site a partir da Microsoft Rocketbox (licença MIT).
Uso: blender -b --factory-startup -P tools/blender/pessoas.py -- <pasta rocketbox> <pasta de saída> [nomes...]
Pessoa: malha com ossos + animação em laço de 8 s, passada do esqueleto da animação para o da pessoa.
No GLB todos olham para +z.
"""
import glob, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, SO = a[0], a[1], a[2:]
PESSOAS = {  # avatar: (animação, segundo inicial)
    "Male_Adult_09": ("m_gestic_talk_neutral_01", 1), "Female_Adult_08": ("f_gestic_talk_neutral_01", 4),
    "Sports_Male_01": ("m_idle_neutral_02", 0), "Female_Party_02": ("f_idle_look_around_01", 0),
    "Female_Adult_01": ("f_idle_neutral_01", 1), "Gardener_Male_01": ("m_idle_look_around_01", 0),
    "Male_Child_01": ("m_idle_neutral_01", 0), "Female_Child_01": ("f_idle_neutral_02", 0),
    "Male_Adult_14": ("m_idle_breathe_01", 0), "Wood_Male_01": ("m_idle_neutral_01", 3),
    "Male_Adult_16": ("m_idle_look_around_01", 1), "Male_Adult_01": ("m_idle_neutral_02", 3)}
BICHOS = ["Bird_Chicken_Brown_01", "Bird_Chicken_White_01", "Bird_Rooster_Brown_01", "Dog_Beagle_01", "Dog_GermanShepard_01"]
PASSO, DUR, MISTURA = 3, 80, 8  # 1 amostra a cada 3 quadros (10 por segundo), 8 s, 0,8 s de emenda


def material(m, pasta, tam):
    """Refaz o material com as texturas achadas na pasta (os caminhos do FBX não existem mais)."""
    n = m.name.split(".")[0]
    def acha(suf):
        f = [x for x in glob.glob(os.path.join(pasta, "*.tga")) if os.path.basename(x).lower() == f"{n}_{suf}.tga".lower()]
        return f[0] if f else None
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Roughness"].default_value = .6 if "head" in n else .82
    b.inputs["Metallic"].default_value = 0
    cor = acha("color")
    if not cor: print("SEM TEXTURA", n); return
    im = bpy.data.images.load(cor); t = tam // 2 if "head" in n or "opacity" in n else tam
    if im.size[0] > t: im.scale(t, t)
    im.pack()
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = im
    nt.links.new(ti.outputs[0], b.inputs["Base Color"])
    if "opacity" in n:
        g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .4
        nt.links.new(ti.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Alpha"])
    nm = acha("normal") if "body" in n else None
    if nm:
        im = bpy.data.images.load(nm); im.colorspace_settings.name = "Non-Color"; im.scale(tam // 2, tam // 2); im.pack()
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = im
        nn = nt.nodes.new("ShaderNodeNormalMap"); nn.inputs[0].default_value = .8
        nt.links.new(ti.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs["Normal"])


def exporta(nome, anim):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, nome + ".glb"), export_format="GLB", export_yup=True, export_image_format="AUTO",
        export_animations=anim, export_animation_mode="ACTIVE_ACTIONS", export_force_sampling=False, export_optimize_animation_size=True,
        export_skins=anim, export_def_bones=False, export_morph=False, export_tangents=False)


chave = lambda n: n.split(" ", 1)[1] if " " in n else n   # tira o prefixo Bip01/Bip02

for nome, (anim, t0) in PESSOAS.items():
    if SO and nome not in SO: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pasta = glob.glob(os.path.join(SRC, "Avatars", "*", nome))[0]
    bpy.ops.import_scene.fbx(filepath=os.path.join(pasta, "Export", nome + ".fbx"))
    av = next(o for o in bpy.data.objects if o.type == "ARMATURE"); malha = next(o for o in bpy.data.objects if o.type == "MESH")
    for ac in list(bpy.data.actions): bpy.data.actions.remove(ac)
    for m in malha.data.materials: material(m, os.path.join(pasta, "Textures"), 1024)
    av_ob = av.matrix_world.copy()
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=glob.glob(os.path.join(SRC, "Animations", "*", anim + ".max.fbx"))[0])
    novos = [o for o in bpy.data.objects if o not in antes]
    an = next(o for o in novos if o.type == "ARMATURE")
    A = {chave(b.name): b for b in an.pose.bones}
    face = ("Eye", "Mouth", "Lip", "Jaw", "Masseter", "Caninus", "Cheek", "brow", "Nose", "Tongue")
    ossos = [b for b in av.pose.bones if chave(b.name) in A and not any(f in b.name for f in face)]
    dep = bpy.context.evaluated_depsgraph_get()
    amostras = []
    for k in range(DUR + MISTURA):
        bpy.context.scene.frame_set(1 + t0 * 30 + k * PASSO)
        W = an.matrix_world; q = {}
        for b in ossos:
            p = A[chave(b.name)]
            if b.parent and chave(b.parent.name) in A:
                q[b.name] = ((A[chave(b.parent.name)].matrix.inverted() @ p.matrix).to_quaternion(), None)
            else:
                w = W @ p.matrix; q[b.name] = (w.to_quaternion(), w.to_translation())
        amostras.append(q)
    raiz = next(b for b in ossos if amostras[0][b.name][1] is not None)
    alt = (av_ob @ raiz.bone.matrix_local).to_translation().z
    base = amostras[0][raiz.name][1].copy()
    alt_an = np.mean([s[raiz.name][1].z for s in amostras])
    esc = alt / alt_an
    bpy.context.scene.frame_set(1)
    for o in novos: bpy.data.objects.remove(o)
    for o in list(bpy.data.objects):
        if o.type == "EMPTY": bpy.data.objects.remove(o)
    for ac in list(bpy.data.actions): bpy.data.actions.remove(ac)
    av.matrix_world = av_ob
    bpy.context.scene.render.fps = 10
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, DUR
    ult = {}
    for k in range(DUR + 1):
        kk = k % DUR
        for b in ossos:
            r, loc = amostras[kk][b.name]
            if kk < MISTURA:  # o começo entra misturado com a continuação do fim: laço sem salto
                r2, l2 = amostras[kk + DUR][b.name]; f = kk / MISTURA
                r = r2.slerp(r, f); loc = l2.lerp(loc, f) if loc else None
            rest = b.bone.matrix_local
            if loc is None:
                rel = b.parent.bone.matrix_local.inverted() @ rest
                L = Matrix.Translation(rel.to_translation()) @ r.to_matrix().to_4x4()
                bas = rel.inverted() @ L
            else:
                d = (loc - base); w = Vector((d.x * esc, d.y * esc, loc.z * esc))
                escala = av_ob.to_scale().x
                alvo = av_ob.inverted() @ (Matrix.Translation(w) @ r.to_matrix().to_4x4() @ Matrix.Scale(escala, 4))
                bas = rest.inverted() @ alvo
            b.rotation_mode = "QUATERNION"
            qq = bas.to_quaternion()
            if b.name in ult and ult[b.name].dot(qq) < 0: qq.negate()
            ult[b.name] = qq; b.rotation_quaternion = qq; b.keyframe_insert("rotation_quaternion", frame=k)
            if loc is not None: b.location = bas.to_translation(); b.keyframe_insert("location", frame=k)
    ac = av.animation_data.action
    for layer in ac.layers:
        for st in layer.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    # medida com a pose aplicada: pés no chão
    zs = []
    for k in (0, 30, 60):
        bpy.context.scene.frame_set(k); ev = malha.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
        c = np.array([(ev.matrix_world @ v.co)[:] for v in me.vertices]); zs.append((c.min(0).round(2), c.max(0).round(2))); ev.to_mesh_clear()
    print("PESSOA", nome, [(list(map(float, l)), list(map(float, h))) for l, h in zs], len(malha.data.polygons), flush=True)
    malha.name = "corpo"; av.name = "ossos"
    exporta(nome, True)

for nome in BICHOS:
    if SO and nome not in SO: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pasta = os.path.join(SRC, "Animals", nome)
    bpy.ops.import_scene.fbx(filepath=os.path.join(pasta, "Export", nome + ".fbx"))
    malha = next(o for o in bpy.data.objects if o.type == "MESH")
    for m in malha.data.materials: material(m, os.path.join(pasta, "Textures"), 512)
    mw = malha.matrix_world.copy(); malha.modifiers.clear(); malha.parent = None
    malha.data.transform(mw); malha.matrix_world = Matrix()
    c = np.array([v.co[:] for v in malha.data.vertices]); lo, hi = c.min(0), c.max(0)
    malha.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    for o in list(bpy.data.objects):
        if o != malha: bpy.data.objects.remove(o)
    malha.vertex_groups.clear(); malha.name = malha.data.name = nome
    print("BICHO", nome, [round(v, 2) for v in malha.dimensions], len(malha.data.polygons), flush=True)
    exporta(nome, False)
