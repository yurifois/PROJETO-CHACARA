"""Carros e pessoas para o site, em GLB, modelados por script (sem assets de terceiros).
Uso: blender -b --factory-startup -P tools/blender/humanizacao.py
Saída: public/modelo/carros.glb (hatch, sedã, SUV, picape) e public/modelo/pessoas.glb (seis tipos de pessoa).
Comprimir depois com o gltf_tools.mjs da skill blender-to-web.
Eixos do GLB: x = frente (carro e pessoa olham para +x), y = cima.
O site troca a cor dos materiais por nome: pintura (carro); pele, camisa, calca, sapato, cabelo, chapeu (pessoa).
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEST = os.path.join(REPO, "public", "modelo")
os.makedirs(DEST, exist_ok=True)


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


MATS = {}


def material(nome, cor, rough=.5, metal=0.0):
    if nome in MATS:
        return MATS[nome]
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    MATS[nome] = m
    return m


def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def perfil(nome, pts, largura, mat, bevel=.06, seg=3, y0=0.0, parent=None):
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
    ob = link(bpy.data.objects.new(nome, me))
    me.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, seg, "ANGLE"
    for f in me.polygons:
        f.use_smooth = True
    if parent:
        ob.parent = parent
    return ob


def caixa(nome, c, s, mat, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    ob = bpy.context.active_object
    ob.name = nome
    ob.scale = s
    ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments = bevel, 2
    if parent:
        ob.parent = parent
    return ob


def cilindro(nome, c, r, larg, mat, eixo="Y", seg=24, bevel=.02, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=larg, location=c)
    ob = bpy.context.active_object
    ob.name = nome
    if eixo == "Y":
        ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments = bevel, 2
    bpy.ops.object.shade_smooth()
    if parent:
        ob.parent = parent
    return ob


def juntar(nome, obs):
    """Aplica modificadores e junta tudo num objeto só, com a origem no chão."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target="MESH")
    for o in obs:
        o.parent = None
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = nome
    ob.data.name = nome
    return ob


def exportar(arquivo):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(DEST, arquivo), export_format="GLB", export_texcoords=False,
                              export_normals=True, export_materials="EXPORT", export_apply=True, export_yup=True,
                              export_image_format="NONE")
    print("GLB", arquivo, flush=True)


# ================================================================ carros
limpar()
pintura = material("pintura", (.55, .58, .6), rough=.28, metal=.6)
vidro = material("vidro_carro", (.03, .045, .055), rough=.04, metal=.3)
pneu = material("pneu", (.025, .025, .025), rough=.92)
roda = material("roda", (.62, .64, .66), rough=.3, metal=.9)
farol = material("farol", (.95, .95, .92), rough=.08)
lanterna = material("lanterna", (.55, .03, .02), rough=.2)
preto = material("plastico", (.035, .035, .04), rough=.75)
caixa_roda = material("caixa_roda", (.01, .01, .01), rough=1)
placa = material("placa", (.92, .93, .95), rough=.4)
cromo = material("cromo", (.8, .8, .82), rough=.15, metal=1)

# Cada tipo: comprimento L, largura W, entre-eixos, raio do pneu, perfil da carroceria (x, z), perfil da cabine e dos vidros.
TIPOS = {
    "carro_hatch": dict(L=3.95, W=1.70, eixo=1.25, r=.31,
                        corpo=[(-1.95, .34), (1.95, .34), (2.0, .55), (1.92, .78), (.95, .88), (.4, .9), (-1.75, .93), (-1.98, .85), (-2.0, .5)],
                        cab=[(.82, .88), (-.05, 1.43), (-1.45, 1.45), (-1.92, .92)],
                        vid=[(.74, .9), (-.02, 1.38), (-1.4, 1.4), (-1.84, .95)]),
    "carro_sedan": dict(L=4.55, W=1.75, eixo=1.35, r=.32,
                        corpo=[(-2.25, .34), (2.25, .34), (2.3, .56), (2.22, .78), (1.1, .9), (.5, .92), (-1.55, .94), (-2.18, .9), (-2.3, .55)],
                        cab=[(.95, .9), (.05, 1.44), (-1.0, 1.46), (-1.68, .94)],
                        vid=[(.87, .92), (.08, 1.39), (-.96, 1.41), (-1.6, .96)]),
    "carro_suv": dict(L=4.45, W=1.82, eixo=1.38, r=.36,
                      corpo=[(-2.2, .4), (2.2, .4), (2.25, .64), (2.18, .88), (1.1, 1.0), (.45, 1.02), (-1.95, 1.04), (-2.22, .92), (-2.25, .56)],
                      cab=[(.95, 1.0), (.05, 1.6), (-1.7, 1.62), (-2.05, 1.02)],
                      vid=[(.86, 1.02), (.08, 1.54), (-1.62, 1.56), (-1.96, 1.05)]),
    "carro_picape": dict(L=5.3, W=1.86, eixo=1.6, r=.38, picape=True,
                         corpo=[(-2.65, .44), (2.65, .44), (2.7, .7), (2.62, .98), (1.55, 1.1), (1.0, 1.12), (-2.6, 1.14), (-2.7, .6)],
                         cab=[(1.4, 1.1), (.55, 1.78), (-.85, 1.8), (-1.0, 1.12)],
                         vid=[(1.31, 1.12), (.58, 1.72), (-.8, 1.74), (-.93, 1.15)]),
}


def carro(nome, t):
    obs = []
    L, W, r = t["L"], t["W"], t["r"]
    half = L / 2
    obs.append(perfil("carroceria", t["corpo"], W, pintura, bevel=.09, seg=4))
    # cabine de vidro com teto e colunas na cor do carro por cima: o para-brisa e o vidro de trás aparecem
    c0, c1, c2, c3 = t["cab"]
    wc = W - .16
    obs.append(perfil("vidros", t["cab"], wc, vidro, bevel=.05, seg=3))
    obs.append(perfil("teto", [(c1[0] + .06, c1[1] - .05), (c1[0] - .02, c1[1] + .015), (c2[0] + .02, c2[1] + .015),
                               (c2[0] - .04, c2[1] - .05)], wc + .03, pintura, bevel=.03, seg=3))
    ux, uz = c1[0] - c0[0], c1[1] - c0[1]
    for s in (-1, 1):
        yy = s * (wc / 2 - .015)
        obs.append(perfil("coluna_a", [c0, c1, (c1[0] - .07, c1[1]), (c0[0] - .1, c0[1])], .05, pintura, bevel=0, y0=yy))
        obs.append(perfil("coluna_c", [c2, c3, (c3[0] + .14, c3[1]), (c2[0] + .1, c2[1])], .05, pintura, bevel=0, y0=yy))
        xb = (c1[0] + c2[0]) / 2 + (.25 if t.get("picape") else 0)
        obs.append(perfil("coluna_b", [(xb - .05, c0[1]), (xb + .05, c0[1]), (xb + .05, c1[1]), (xb - .05, c1[1])], .05, pintura, bevel=0, y0=yy))
        # frisos pretos das portas
        obs.append(caixa("friso", (0, s * (W / 2 + .004), t["corpo"][0][1] + .3), (2 * t["eixo"] - .5, .012, .03), preto))
    zb = t["corpo"][0][1]
    # para-choques, soleiras e grade
    obs.append(perfil("parachoque_d", [(half - .15, zb - .06), (half + .07, zb - .06), (half + .09, zb + .2), (half - .15, zb + .2)], W - .04, preto, bevel=.04))
    obs.append(perfil("parachoque_t", [(-half - .09, zb - .06), (-half + .15, zb - .06), (-half + .15, zb + .2), (-half - .11, zb + .2)], W - .04, preto, bevel=.04))
    obs.append(perfil("soleira", [(-t["eixo"] + .2, zb - .06), (t["eixo"] - .2, zb - .06), (t["eixo"] - .2, zb + .06), (-t["eixo"] + .2, zb + .06)], W + .02, preto, bevel=.03))
    zf = t["corpo"][2][1] + .04
    obs.append(caixa("grade", (half + .01, 0, zf), (.06, W * .42, .14), preto, bevel=.01))
    obs.append(caixa("placa_d", (half + .1, 0, zb + .08), (.02, .4, .13), placa))
    obs.append(caixa("placa_t", (-half - .12, 0, zb + .3), (.02, .4, .13), placa))
    for s in (-1, 1):
        obs.append(caixa("farol", (half - .02, s * (W / 2 - .2), zf + .03), (.1, .32, .11), farol, bevel=.02))
        obs.append(caixa("lanterna", (-half + .02, s * (W / 2 - .14), zf + .08), (.08, .2, .16), lanterna, bevel=.015))
        for x in (t["eixo"], -t["eixo"]):
            # caixa de roda escura atrás do pneu: aparece como arco preto na lateral
            obs.append(cilindro("arco", (x, s * (W / 2 - .07), r), r + .07, .2, caixa_roda, seg=28, bevel=0))
            obs.append(cilindro("pneu", (x, s * (W / 2 - .1), r), r, .22, pneu, seg=28, bevel=.05))
            obs.append(cilindro("roda", (x, s * (W / 2 + .012), r), r * .62, .02, roda, seg=20, bevel=0))
            obs.append(cilindro("cubo", (x, s * (W / 2 + .025), r), r * .16, .02, cromo, seg=12, bevel=0))
            for k in range(5):
                a = k / 5 * math.tau
                sp = caixa("raio", (x + math.cos(a) * r * .3, s * (W / 2 + .022), r + math.sin(a) * r * .3), (r * .5, .015, .05), roda)
                sp.rotation_euler = (0, -a, 0)
                obs.append(sp)
        zr = t["cab"][0][1] + .08
        xr = t["cab"][0][0] - .2
        obs.append(perfil("retrovisor", [(xr, zr), (xr + .2, zr), (xr + .18, zr + .13), (xr + .02, zr + .13)], .14, pintura, bevel=.03, y0=s * (W / 2 + .08)))
        for xm in ((.25, -.85) if not t.get("picape") else (.15,)):
            obs.append(caixa("macaneta", (xm, s * (W / 2 + .005), t["corpo"][4][1] - .08), (.14, .02, .03), preto))
    if t.get("picape"):
        # caçamba aberta: fundo escuro e três paredes na cor do carro
        z0, z1 = t["corpo"][-2][1], t["corpo"][5][1]
        xb0, xb1 = -half + .08, t["cab"][-1][0] - .06
        obs.append(caixa("cacamba_fundo", ((xb0 + xb1) / 2, 0, z1 - .02), (xb1 - xb0, W - .16, .03), preto))
        # abre a caçamba: um bloco escuro que tampa o topo da carroceria nessa região
        obs.append(caixa("cacamba_vazio", ((xb0 + xb1) / 2, 0, z1 + .005), (xb1 - xb0 - .02, W - .18, .02), caixa_roda))
        for s in (-1, 1):
            obs.append(caixa("cacamba_lado", ((xb0 + xb1) / 2, s * (W / 2 - .04), z1 + .2), (xb1 - xb0, .08, .4), pintura, bevel=.02))
        obs.append(caixa("tampa", (xb0, 0, z1 + .2), (.08, W, .4), pintura, bevel=.02))
        obs.append(caixa("cacamba_frente", (xb1, 0, z1 + .2), (.06, W - .1, .4), pintura, bevel=.02))
        obs.append(caixa("santo_antonio", (xb1 - .1, 0, z1 + .55), (.05, W - .1, .05), preto))
        for s in (-1, 1):
            obs.append(caixa("santo_antonio_pe", (xb1 - .1, s * (W / 2 - .1), z1 + .32), (.05, .05, .45), preto))
    elif nome == "carro_suv":
        for s in (-1, 1):
            obs.append(caixa("rack", (-.6, s * (W / 2 - .2), t["cab"][1][1] + .04), (1.6, .04, .04), preto))
    ob = juntar(nome, obs)
    return ob


for i, (nome, t) in enumerate(TIPOS.items()):
    ob = carro(nome, t)
    ob.location = (0, i * 4, 0)
for ob in bpy.data.objects:
    ob.location = (0, 0, 0)
exportar("carros.glb")

# ================================================================ pessoas
limpar()
MATS.clear()
M_PELE = material("pele", (.62, .44, .33), rough=.55)
M_CAMISA = material("camisa", (.75, .3, .25), rough=.85)
M_CALCA = material("calca", (.2, .25, .38), rough=.85)
M_SAPATO = material("sapato", (.08, .07, .07), rough=.6)
M_CABELO = material("cabelo", (.06, .045, .035), rough=.7)
M_CHAPEU = material("chapeu", (.78, .66, .42), rough=.9)


def corrente(nome, pts, raios, sub=2):
    """Um membro como corrente de pontos com o modificador Skin: corpo orgânico, contínuo e leve."""
    me = bpy.data.meshes.new(nome)
    me.from_pydata([Vector(p) for p in pts], [(i, i + 1) for i in range(len(pts) - 1)], [])
    ob = link(bpy.data.objects.new(nome, me))
    sk = ob.modifiers.new("skin", "SKIN")
    sk.use_smooth_shade = True
    sk.branch_smoothing = .5
    for i, rr in enumerate(raios):
        rx, ry = (rr, rr) if not isinstance(rr, tuple) else rr
        me.skin_vertices[0].data[i].radius = (rx, ry)
    me.skin_vertices[0].data[0].use_root = True
    ss = ob.modifiers.new("sub", "SUBSURF")
    ss.levels = sub
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return ob


def param_corrente(p, pts):
    """Posição relativa (0 no início, 1 no fim) do ponto p ao longo da corrente."""
    segs = [(Vector(pts[i]), Vector(pts[i + 1])) for i in range(len(pts) - 1)]
    lens = [(b - a).length for a, b in segs]
    tot = sum(lens)
    best, bt, acc = 1e9, 0, 0
    for (a, b), ln in zip(segs, lens):
        d = b - a
        u = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-9)))
        q = a + d * u
        dist = (p - q).length
        if dist < best:
            best, bt = dist, (acc + u * ln) / tot
        acc += ln
    return bt


def pintar(ob, regra):
    """Dá a cada face o material que a regra escolher (pela posição da face)."""
    me = ob.data
    me.materials.clear()
    ordem = [M_PELE, M_CAMISA, M_CALCA, M_SAPATO, M_CABELO, M_CHAPEU]
    for m in ordem:
        me.materials.append(m)
    mw = ob.matrix_world
    for f in me.polygons:
        f.material_index = ordem.index(regra(mw @ f.center))


def esfera(nome, c, s, seg=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=c)
    ob = bpy.context.active_object
    ob.name = nome
    ob.scale = s
    bpy.ops.object.shade_smooth()
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return ob


POSES = {
    # pernas: (quadril, joelho, tornozelo, ponta do pé) por lado; braços: (ombro, cotovelo, pulso, mão)
    "parado": dict(
        perna={1: [(0, .09, .92), (.015, .1, .5), (0, .1, .09), (.16, .11, .035)],
               -1: [(0, -.09, .92), (.015, -.1, .5), (0, -.1, .09), (.16, -.11, .035)]},
        braco={1: [(0, .19, 1.4), (-.01, .23, 1.12), (.03, .235, .87), (.05, .225, .77)],
               -1: [(0, -.19, 1.4), (-.01, -.23, 1.12), (.03, -.235, .87), (.05, -.225, .77)]}),
    "andando": dict(
        perna={1: [(0, .09, .92), (.13, .1, .52), (.2, .1, .1), (.36, .105, .05)],
               -1: [(0, -.09, .92), (-.05, -.1, .5), (-.22, -.1, .16), (-.09, -.1, .025)]},
        braco={1: [(0, .19, 1.4), (-.07, .225, 1.13), (-.13, .23, .89), (-.15, .225, .8)],
               -1: [(0, -.19, 1.4), (.08, -.225, 1.13), (.2, -.23, .93), (.25, -.225, .85)]}),
    "conversando": dict(
        perna={1: [(0, .09, .92), (.02, .12, .5), (0, .14, .09), (.15, .17, .035)],
               -1: [(0, -.09, .92), (.0, -.1, .5), (-.02, -.1, .09), (.14, -.11, .035)]},
        braco={1: [(0, .19, 1.4), (-.01, .23, 1.12), (.03, .235, .87), (.05, .225, .77)],
               -1: [(0, -.19, 1.4), (.02, -.24, 1.14), (.24, -.21, 1.17), (.33, -.2, 1.19)]}),
}


def pessoa(nome, pose="parado", mulher=False, saia=False, cabelo_longo=False, manga_longa=False,
           bermuda=False, chapeu=False, escala=1.0, cabeca=1.0):
    P = POSES[pose]
    obs = []
    joelho_z = .5
    # pernas
    for s in (1, -1):
        pts = P["perna"][s]
        q, j, tz, pe = [Vector(v) for v in pts]
        pan = j + (tz - j) * .35 + Vector((-.012, 0, 0))
        pts = [tuple(q), tuple(q + (j - q) * .5), tuple(j), tuple(pan), tuple(tz), tuple(pe)]
        raios = [.1 if mulher else .095, .078, .056, .06, .038, .045]
        ob = corrente("perna", pts, raios)

        def regra(p, pts=pts):
            if p.z < .115:
                return M_SAPATO
            if saia:
                return M_PELE
            if bermuda and p.z < joelho_z + .04:
                return M_PELE
            return M_CALCA
        pintar(ob, regra)
        obs.append(ob)
    # tronco: bacia, cintura, peito, ombros, pescoço
    tr_pts = [(0, 0, .86), (0, 0, .98), (0, 0, 1.12), (.0, 0, 1.3), (0, 0, 1.41), (.01, 0, 1.49), (.015, 0, 1.56)]
    if mulher:
        tr_r = [.12, .155, .12, .145, .12, .048, .045]
    else:
        tr_r = [.11, .145, .135, .165, .13, .055, .05]
    ob = corrente("tronco", tr_pts, tr_r)
    # tronco é mais largo que fundo: achata na frente-trás
    ob.scale = (.68, 1.12, 1)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(scale=True)

    def regra_tronco(p):
        if p.z > 1.47:
            return M_PELE
        if p.z < 1.0 and not saia:
            return M_CALCA
        return M_CAMISA
    pintar(ob, regra_tronco)
    obs.append(ob)
    if saia:
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=.27, radius2=.16, depth=.48, location=(0, 0, .74))
        sk = bpy.context.active_object
        sk.scale = (.8, 1, 1)
        bpy.ops.object.shade_smooth()
        sk.data.materials.append(M_CALCA)
        bpy.ops.object.transform_apply(scale=True)
        pintar(sk, lambda p: M_CALCA)
        obs.append(sk)
    # braços
    for s in (1, -1):
        pts = [(0, s * .09, 1.43)] + P["braco"][s]
        pts[1] = (pts[1][0], s * (.17 if mulher else .18), pts[1][2])
        ob = corrente("braco", pts, [.05, .05 if not mulher else .045, .04, .031, .036])
        corte = .85 if manga_longa else .4

        def regra(p, pts=pts, corte=corte):
            return M_CAMISA if param_corrente(p, pts) < corte else M_PELE
        pintar(ob, regra)
        obs.append(ob)
    # cabeça, cabelo e chapéu
    hc = Vector((.015, 0, 1.655))
    hs = Vector((.098, .08, .113)) * cabeca
    hd = esfera("cabeca", hc, hs)
    pintar(hd, lambda p: M_PELE)
    obs.append(hd)
    nariz = esfera("nariz", hc + Vector((hs.x * .96, 0, -.01)), (.018, .013, .025), seg=8, rings=6)
    pintar(nariz, lambda p: M_PELE)
    obs.append(nariz)
    for s in (1, -1):
        orelha = esfera("orelha", hc + Vector((0, s * hs.y * .97, 0)), (.02, .01, .03), seg=8, rings=6)
        pintar(orelha, lambda p: M_PELE)
        obs.append(orelha)
    if not chapeu:
        hr = esfera("cabelo", hc + Vector((-.012, 0, .012)), hs * 1.08, seg=24, rings=14)
        bm = bmesh.new()
        bm.from_mesh(hr.data)
        # coordenadas locais da esfera do cabelo, relativas ao centro da cabeça (a esfera está 1,2 cm atrás e acima)
        lim_tras = -.2 if cabelo_longo else -.04
        apagar = [v for v in bm.verts if (v.co.z + .012 < lim_tras) or (v.co.x - .012 > .03 and v.co.z + .012 < .05)
                  or (v.co.x - .012 > -.02 and v.co.z + .012 < -.03)]
        bmesh.ops.delete(bm, geom=apagar, context="VERTS")
        bm.to_mesh(hr.data)
        bm.free()
        sol = hr.modifiers.new("sol", "SOLIDIFY")
        sol.thickness = .008
        pintar(hr, lambda p: M_CABELO)
        obs.append(hr)
        if cabelo_longo:
            rabo = esfera("cabelo_costas", hc + Vector((-.07, 0, -.13)), (.04, .085, .13), seg=12, rings=8)
            pintar(rabo, lambda p: M_CABELO)
            obs.append(rabo)
    else:
        aba = cilindro("aba", (hc.x, 0, hc.z + .07), .21, .014, M_CHAPEU, eixo="Z", seg=28, bevel=.004)
        copa = cilindro("copa", (hc.x - .005, 0, hc.z + .12), .105, .1, M_CHAPEU, eixo="Z", seg=20, bevel=.02)
        fita = cilindro("fita", (hc.x - .005, 0, hc.z + .09), .107, .028, M_CABELO, eixo="Z", seg=20, bevel=0)
        for o, m in ((aba, M_CHAPEU), (copa, M_CHAPEU), (fita, M_CABELO)):
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.convert(target="MESH")
            pintar(o, lambda p, m=m: m)
            obs.append(o)
    ob = juntar(nome, obs)
    ob.scale = (escala, escala, escala)
    bpy.ops.object.transform_apply(scale=True)
    return ob


pessoa("homem_parado", "parado")
pessoa("homem_andando", "andando", manga_longa=False)
pessoa("mulher_vestido", "conversando", mulher=True, saia=True, cabelo_longo=True, escala=.95)
pessoa("mulher_andando", "andando", mulher=True, cabelo_longo=True, escala=.95)
pessoa("idoso_chapeu", "parado", manga_longa=True, chapeu=True, escala=.97)
pessoa("crianca", "andando", bermuda=True, escala=.62, cabeca=1.22)
exportar("pessoas.glb")
