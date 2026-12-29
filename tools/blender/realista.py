"""Imagem realista (Cycles) da área da piscina, no ângulo exato da foto DJI_0604.
Aproveita a cena de chacara.py (casas, terreno, medidas) e troca o que aparece de perto por peças de verdade:
grama em lâminas, telhas uma a uma, coqueiros folíolo a folíolo, pedras do deck, água com cáusticas, fachada da foto.

  blender -b --factory-startup -P tools/blender/realista.py -- --res 1920x1080 --samples 128 --name piscina
"""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "chacara.py"), encoding="utf8").read().split("# ---------------------------------------------------------------- montagem e render")[0]
__file__ = os.path.join(AQUI, "chacara.py")
exec(compile(src, "chacara.py", "exec"))

BIB = "E:/Claude/biblioteca/polyhaven"
OUT = os.path.join(WORK, "realista")
CAM = json.load(open(os.path.join(OUT, "cam604b.json")))
for m_ in os.listdir(BIB + "/modelos"):
    p_ = f"{BIB}/modelos/{m_}/{m_}_2k.gltf"
    if m_ not in K.ASSETS and os.path.exists(p_):
        K.ASSETS[m_] = p_


_ramp = K.ramp
K.ramp = lambda N, L, f, st, i="LINEAR": _ramp(N, L, f, [(p, tuple(c)[:3]) for p, c in st], i)


def T(name):
    if name not in K.ASSETS:
        b = f"{BIB}/texturas/{name}"
        K.ASSETS[name] = {"diff": b + "-Diffuse.jpg", "rough": b + "-Rough.jpg", "nor": b + "-nor_gl.jpg"}
    return name


# vistas: x, altura, z, alvo x, altura, z, lente (nomes = fotos reais em _jpg)
VISTAS = {
    "portao": (-125.5, 2.3, -7.2, -109, 1.9, -6, 18.5), "casa2": (-49, 9, 1, -26, 2.2, 16.5, 30), "casa2_sul": (-34, 9.5, 40, -24.5, 2, 18, 30), "casa2_leste": (-9, 3, 2, -23, 2.2, 14.5, 26), "casa4": (43, 7, -20, 24, 1.8, -18.5, 28), "caseiro_n": (45, 13, 12, 62, 1, 36, 26), "churr": (-22, 5, -45, -11.5, 1.6, -33, 28), "casa1_leste": (-34, 7.5, -43, -50, 5.6, -54, 26), "mureta": (-47, 2.2, -39, -53, 5.2, -50, 26), "casas34": (-20, 7, 6, 8, 1, -21, 26),
    "horta": (-4, 4.5, -46, -11, 1.4, -71, 26), "caseiro": (34, 11, 66, 60, 1, 45, 28), "aerea": (-118, 72, 48, -22, 0, -22, 27),
    "casa1_oeste": (-92, 9, -40, -58, 1.5, -55, 28), "campo": (-88, 5, 8, -40, 1, -30, 24),
}
LISTA = [v for v in str(OPTS.get("vistas", "")).split(",") if v]


def cam_de(v):
    c = W(v[0], v[2], v[1]); f = (W(v[3], v[5], v[4]) - c).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized(); d = f.cross(r)
    return {"C": list(c), "R": [list(r), list(d), list(f)], "lens": v[6]}


CAMS = [("foto604", CAM)] if not LISTA or "foto604" in LISTA else []
CAMS += [(n, cam_de(VISTAS[n])) for n in LISTA if n in VISTAS]


def cor_atributo(m, mix=1.0, contraste=0.0, atr="cor"):
    """Multiplica a cor base do material pela cor por peça gravada na malha."""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    a = N.new("ShaderNodeAttribute"); a.attribute_name = atr
    s = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else tuple(b.inputs["Base Color"].default_value)
    L.new(K.mix_rgb(N, L, mix, s, a.outputs["Color"], "MULTIPLY"), b.inputs["Base Color"])
    return m


def malha(name, verts, faces, mats, cores=None, uv=None, smooth=False, mi=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if cores:
        a = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", [c for v in cores for c in (*v, 1)])
    if uv:
        u = me.uv_layers.new(name="UVMap")
        for l in me.loops:
            u.data[l.index].uv = uv[l.vertex_index]
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if mi:
        me.polygons.foreach_set("material_index", mi)
    me.update()
    return me


def poe(name, me, mw):
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.matrix_world = mw
    return o


def var_objeto(N, L, col, amp=.35, hue=.03):
    """Variação de brilho e tom por instância."""
    oi = N.new("ShaderNodeObjectInfo")
    hs = N.new("ShaderNodeHueSaturation")
    L.new(K.math_node(N, L, "MULTIPLY_ADD", oi.outputs["Random"], amp, 1 - amp / 2), hs.inputs["Value"])
    L.new(K.math_node(N, L, "MULTIPLY_ADD", oi.outputs["Random"], hue, .5 - hue / 2), hs.inputs["Hue"])
    L.new(col, hs.inputs["Color"])
    return hs.outputs["Color"]


# ================================================================ materiais novos
M["brickface"] = K.textured("tijolinho", T("brick_wall_003"), 1.15, tint=lin("#f2a986"), value=.92, sat=1.1, normal=.8)
M["woodwall"] = K.textured("parede_madeira", T("wood_planks"), 2.2, tint=lin("#a4603c"), value=.8, rot=math.pi / 2)
M["stone"] = K.textured("pedra_goias", T("stone_tiles_02"), 2.2, tint=lin("#f2dcbc"), value=1.0)
M["poste"] = K.principled("poste_cinza", lin("#a9a9a2"), rough=.6)
M["frame"] = K.principled("caixilho", lin("#d9d3c6"), rough=.5)
MURO = K.textured("muro_pedra", T("stone_wall_04"), 2.0, tint=lin("#e0b492"), value=.95, normal=1.6)


def mat_folha(name, base, trans=.45, rough=.42, amp=.3, hue=.03, uvgrad=None):
    m, N, L, b = K.new_mat(name)
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "cor"
    c = K.mix_rgb(N, L, 1.0, a.outputs["Color"], (*base, 1), "MULTIPLY")
    c = var_objeto(N, L, c, amp, hue)
    if name == "grama":
        nz = K.noise_tex(N, L, N.new("ShaderNodeNewGeometry").outputs["Position"], .22, 6, .65)
        c = K.mix_rgb(N, L, 1, c, K.ramp(N, L, nz, [(.36, (.72, .85, .8)), (.52, (1, 1, 1)), (.68, (1.55, 1.25, 1.1))]), "MULTIPLY")
    L.new(c, b.inputs["Base Color"])
    K.inp(b, "Roughness", rough)
    K.inp(b, ["Specular IOR Level", "Specular"], .35)
    tr = N.new("ShaderNodeBsdfTranslucent")
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Hue"].default_value = .485; hs.inputs["Saturation"].default_value = 1.15; hs.inputs["Value"].default_value = 1.5
    L.new(c, hs.inputs["Color"]); L.new(hs.outputs["Color"], tr.inputs["Color"])
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = trans
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def sujeira(m, forca=.75, cor="#6d5a48"):
    """Encardido junto ao chão, nos cantos e escorridos (como nas fotos)."""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); c = b.inputs["Base Color"]
    src_ = c.links[0].from_socket if c.links else tuple(c.default_value)
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .7; ao.samples = 4
    geo = N.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, .22); L.new(geo, mp.inputs["Vector"])
    n1 = K.noise_tex(N, L, mp.outputs[0], 2.6, 7, .68)
    k = K.math_node(N, L, "MULTIPLY", K.math_node(N, L, "SUBTRACT", 1.28, ao.outputs["AO"]), K.math_node(N, L, "MULTIPLY_ADD", n1, 2.4, -.65))
    k = K.math_node(N, L, "MULTIPLY", K.math_node(N, L, "MINIMUM", K.math_node(N, L, "MAXIMUM", k, 0), 1), forca)
    L.new(K.mix_rgb(N, L, k, src_, (*lin(cor), 1)), c)


for _k in ("white", "beige", "mint", "olive", "brick", "plinth", "concrete", "paving", "frame", "stone", "brickface", "woodwall"):
    sujeira(M[_k], {"paving": 1, "concrete": 1, "frame": .5, "brickface": .5, "woodwall": .4}.get(_k, .8))


def plastico():
    """Filme agrícola usado: translúcido, enrugado, com poeira e tela de sombra por baixo."""
    m, N, L, b = K.new_mat("plastico_estufa")
    g_ = N.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, .25, .25); L.new(g_, mp.inputs["Vector"])
    ru = K.noise_tex(N, L, mp.outputs[0], 3.2, 6, .6); po = K.noise_tex(N, L, g_, .9, 7, .7)
    c = K.ramp(N, L, po, [(.3, lin("#8d8375")), (.62, lin("#cfcbc2"))]); K.inp(b, "Roughness", .42)
    # lona velha (foto 0592): escorridos cinza-amarronzados que descem o arco, manchas de lodo e remendos rasgados
    me = N.new("ShaderNodeMapping"); me.inputs["Scale"].default_value = (2.6, .16, .12); L.new(g_, me.inputs["Vector"])
    es = K.ramp(N, L, K.noise_tex(N, L, me.outputs[0], 1.6, 7, .68), [(.40, (.13, .115, .09, 1)), (.50, (.52, .48, .41, 1)), (.60, (1, 1, 1, 1))])
    lo = K.ramp(N, L, K.noise_tex(N, L, g_, .45, 5, .65), [(.38, (.42, .43, .33, 1)), (.58, (1, 1, 1, 1))])
    def vezes(p, q, f):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = f
        L.new(p, x.inputs[6]); L.new(q, x.inputs[7]); return x.outputs[2]
    c = vezes(vezes(c, es, .85), lo, .7); L.new(c, b.inputs["Base Color"])
    K.bump_into(N, L, b, ru, .7, .09)
    tl = N.new("ShaderNodeBsdfTranslucent"); L.new(c, tl.inputs["Color"]); tp = N.new("ShaderNodeBsdfTransparent"); tp.inputs[0].default_value = (.75, .72, .66, 1)
    m1 = N.new("ShaderNodeMixShader"); m1.inputs[0].default_value = .45; L.new(b.outputs[0], m1.inputs[1]); L.new(tl.outputs[0], m1.inputs[2])
    m2 = N.new("ShaderNodeMixShader"); L.new(K.math_node(N, L, "MULTIPLY_ADD", po, -.7, .72), m2.inputs[0]); L.new(m1.outputs[0], m2.inputs[1]); L.new(tp.outputs[0], m2.inputs[2])
    L.new(m2.outputs[0], N["Material Output"].inputs["Surface"])
    return m


M["plastic"] = plastico()


# ================================================================ chão
DECK = [(x, z) for x, z in D["POOL"]["deck"]]
def dentro(x, z, poly):
    r = False
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0) + x0:
            r = not r
    return r


def dist_poly(x, z, poly):
    d = 1e9
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        L2 = (x1 - x0) ** 2 + (z1 - z0) ** 2
        t = clamp(((x - x0) * (x1 - x0) + (z - z0) * (z1 - z0)) / L2, 0, 1)
        d = min(d, math.hypot(x - x0 - t * (x1 - x0), z - z0 - t * (z1 - z0)))
    return d


# caminho de lajes à direita (foto 0604) e trilha de terra ao fundo
TRILHA = [(-45.4, -61.6), (-44.6, -58.6), (-43.7, -55.8), (-42.6, -53.4), (-41.2, -51.2), (-39.4, -49.4), (-37, -48)]
ortho_im = bpy.data.images.load(os.path.join(REPO, "src", "assets", "site", "ortho.jpg"))
ow, oh = ortho_im.size
import numpy as np
opx = np.empty(ow * oh * 4, np.float32); ortho_im.pixels.foreach_get(opx); opx = opx.reshape(oh, ow, 4)[:, :, :3]


def orto(x, z, r=6):
    i = int((x - OX) / OW * ow); j = int((1 - (z - OZ) / OD) * oh)
    p = opx[max(0, j - r):j + r, max(0, i - r):i + r]
    return p.reshape(-1, 3).mean(0) if p.size else np.array((.3, .4, .2))


FB = D["FLOWERBED"]
def muro_alt(x):
    """Altura da mureta de pedra atrás do canteiro: inteira no canteiro, morrendo em curva para a direita (fotos 0603 e 0604)."""
    return .85 * (1 - K.sstep(-47.5, -37.5, x)) * K.sstep(-70, -66.2, x)


def muro_z(x):
    return -48.88 + 1.3 * K.sstep(-46.5, -37, x)


def degrau(x, z):
    """A casa 1 fica num platô: o gramado de cima chega nivelado ao topo da mureta e sobe de leve até a calçada (foto 0604)."""
    zm = muro_z(x)
    total = max(1.22, 5.03 - ground(x, -51.2)) * K.sstep(-80, -65, x) * (1 - K.sstep(-46, -34, x) * .8)
    h = min(muro_alt(x), total)
    fim = 1.75 + 2.2 * K.sstep(-47, -40, x) + 1.5 * (1 - K.sstep(-70, -66, x))
    return (h * K.sstep(zm + .02, zm - .14, z) + (total - h) * K.sstep(zm - .1, zm - fim, z)) * K.sstep(-100, -78, z)


PISO_CASA = 4.98


_g0 = ground
_TOPO = _g0(-53, -41) + .18
def ground(x, z):
    b = _g0(x, z)
    if -75 < x < -32 and -58 < z < -23:
        k = 1 - K.sstep(1.0, 9.0, 0 if dentro(x, z, DECK) else dist_poly(x, z, DECK))
        b += (_TOPO - .05 - b) * k
    return b + .05 * noise.noise(Vector((x * .35, z * .35, 0)))


def terra(x, z):
    """0 = grama cheia, 1 = terra: borda do deck, trilha, manchas da ortofoto."""
    t = 0
    if not dentro(x, z, DECK):
        d = dist_poly(x, z, DECK)
        t = max(t, 1 - K.sstep(.12, .42, d + .16 * noise.noise(Vector((x * 1.7, z * 1.7, 3)))))
    for (a, b), (c, d) in zip(TRILHA, TRILHA[1:]):
        t = max(t, 1 - K.sstep(.5, .85, dist_poly(x, z, [(a, b), (c, d)]) + .12 * noise.noise(Vector((x * 2, z * 2, 1)))))
    c = orto(x, z, 4)
    verm = (c[0] - c[1]) / max(.05, c.max())
    if not (-62 <= x <= -36 and -64 <= z <= -26):
        t = max(t, K.sstep(-.005, .1, verm + .07 * noise.noise(Vector((x * 1.6, z * 1.6, 5))) + .05 * noise.noise(Vector((x * 4, z * 4, 8)))))
    return t


def chao():
    m, N, L, b = K.new_mat("chao")
    nm_ = N.new("ShaderNodeNormalMap")
    tc = N.new("ShaderNodeTexCoord")
    g, gr, gn = K.tex_maps(N, L, T("grass_path_2"), 3.1, tc.outputs["Object"], box=False)
    s, sr, sn = K.tex_maps(N, L, T("red_laterite_soil_stones"), 2.5, tc.outputs["Object"], box=False)
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.1; hs.inputs["Value"].default_value = .55
    L.new(K.mix_rgb(N, L, 1.0, g, (*lin("#b9d08a"), 1), "MULTIPLY"), hs.inputs["Color"])
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "cor"
    sep = N.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], sep.inputs[0])
    hs3 = N.new("ShaderNodeHueSaturation"); hs3.inputs["Hue"].default_value = .535; hs3.inputs["Saturation"].default_value = .85; hs3.inputs["Value"].default_value = 1.3; L.new(s, hs3.inputs["Color"])
    sc = hs3.outputs["Color"]
    of = N.new("ShaderNodeTexImage"); of.image = ortho_im
    mo = N.new("ShaderNodeMapping"); mo.vector_type = "POINT"; mo.inputs["Scale"].default_value = (1 / OW, 1 / OD, 1); mo.inputs["Location"].default_value = (-OX / OW, (OZ + OD) / OD, 0)
    L.new(tc.outputs["Object"], mo.inputs["Vector"]); L.new(mo.outputs[0], of.inputs["Vector"])
    oh_ = N.new("ShaderNodeHueSaturation"); oh_.inputs["Hue"].default_value = .497; oh_.inputs["Saturation"].default_value = 1.25; oh_.inputs["Value"].default_value = .46
    gr_ = K.ramp(N, L, K.noise_tex(N, L, tc.outputs["Object"], 3.5, 8, .75), [(.35, (.55, .55, .55)), (.65, (1.25, 1.25, 1.25))])
    L.new(K.mix_rgb(N, L, 1, of.outputs["Color"], gr_, "MULTIPLY"), oh_.inputs["Color"])
    vd = N.new("ShaderNodeCameraData").outputs["View Distance"]
    lg = K.math_node(N, L, "MULTIPLY", K.math_node(N, L, "MINIMUM", K.math_node(N, L, "MAXIMUM", K.math_node(N, L, "MULTIPLY_ADD", vd, .018, -.7), 0), 1), .97)
    fade = K.math_node(N, L, "MULTIPLY_ADD", lg, -1.36, 1.2)
    L.new(fade, nm_.inputs["Strength"])      # de longe o relevo repetido vira quadriculado: some com a distância
    L.new(K.mix_rgb(N, L, lg, K.mix_rgb(N, L, sep.outputs[0], hs.outputs["Color"], sc), oh_.outputs["Color"]), b.inputs["Base Color"])
    K.inp(b, "Roughness", .95)
    nm = nm_
    L.new(K.mix_rgb(N, L, sep.outputs[0], gn, sn), nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    x0, x1, z0, z1, p = OX, OX + OW, OZ, OZ + OD, .4
    nx, nz = int((x1 - x0) / p), int((z1 - z0) / p)
    V, C = [], []
    import hashlib
    chave = hashlib.md5(b"".join(f.__code__.co_code + repr([c for c in f.__code__.co_consts if not hasattr(c, 'co_code')]).encode() for f in (terra, degrau, ground, orto)) + repr((TRILHA, DECK, p)).encode()).hexdigest()[:12]
    cache = os.path.join(OUT, f"chao_{chave}.npz")     # as contas do terreno levam 40 s; guarda para a próxima
    if os.path.exists(cache):
        z_ = np.load(cache); V, C = z_["V"].tolist(), z_["C"].tolist()
    for j in range(nz + 1 if not V else 0):
        for i in range(nx + 1):
            x, z = x0 + i * p, z0 + j * p
            t = terra(x, z)
            y = ground(x, z) + degrau(x, z) - .03 * t
            if dentro(x, z, [(-59.3, -42.9), (-51, -42.9), (-51, -38.5), (-59.3, -38.5)]):
                y -= 3
            V.append((x, -z, y)); C.append((t, t, t))
    if not os.path.exists(cache):
        np.savez(cache, V=np.array(V, np.float32), C=np.array(C, np.float32))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    F = [f[::-1] for f in F]
    poe("terreno_perto", malha("chao", V, F, [m], C, smooth=True), Matrix())


def tufo(seed, lado=.5, n=1100, h=(.035, .085)):
    r = random.Random(seed)
    V, F, C = [], [], []
    for _ in range(n):
        x, y = r.uniform(-lado / 2, lado / 2) * 1.25, r.uniform(-lado / 2, lado / 2) * 1.25
        a, hh, w = r.uniform(0, 6.283), r.uniform(*h) * (1.5 if r.random() < .06 else 1), r.uniform(.0016, .0032)
        cv = r.uniform(.2, 1.1) * hh
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy * w, dx * w
        q = r.uniform(.75, 1.2); seco = r.random() < .1
        base = (.55, .5, .28) if seco else (.135 * q, .235 * q, .055 * q)
        k = len(V)
        for i, t in enumerate((0, .45, .8)):
            cx, cy, cz = x + dx * cv * t * t, y + dy * cv * t * t, hh * t * (1 - .15 * t)
            lw = 1 - .35 * t
            V += [(cx - px * lw, cy - py * lw, cz), (cx + px * lw, cy + py * lw, cz)]
            s = .45 + .75 * t
            C += [tuple(c * s for c in base)] * 2
        V.append((x + dx * cv, y + dy * cv, hh * .86)); C.append(tuple(c * 1.25 for c in base))
        F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 6)]
    return V, F, C


def visivel(x, z, margem=1.12):
    """Aparece em alguma das câmeras? Devolve também a menor distância."""
    r = (False, 1e9); y = ground(x, z)
    for _, cam_ in CAMS:
        R, C = cam_["R"], cam_["C"]
        p = (x - C[0], -z - C[1], y - C[2])
        q2 = R[2][0] * p[0] + R[2][1] * p[1] + R[2][2] * p[2]
        if q2 <= 0 or q2 > r[1]:
            continue
        f = cam_["lens"] / 36 / q2
        if abs(R[0][0] * p[0] + R[0][1] * p[1] + R[0][2] * p[2]) * f < .5 * margem and abs(R[1][0] * p[0] + R[1][1] * p[1] + R[1][2] * p[2]) * f < .5 * 9 / 16 * margem + .03:
            r = (True, q2)
    return r


def grama():
    g = mat_folha("grama", (1, 1, 1), trans=.4, rough=.5, amp=.4, hue=.035)
    perto = [malha(f"grama{i}", *tufo(i)[:2], [g], tufo(i)[2]) for i in range(8)]
    longe = [malha(f"gramal{i}", *tufo(50 + i, 1.0, 1300, (.05, .11))[:2], [g], tufo(50 + i, 1.0, 1300, (.05, .11))[2]) for i in range(5)]
    n = 0
    for passo, d0, d1, ms in ((.46, 0, 24, perto), (.8, 24, 75, longe)):
        x = LOT['x0'] - 1
        while x < LOT['x1']:
            z = LOT['z0']
            while z < LOT['z1']:
                px, pz = x + rnd(-.1, .1), z + rnd(-.1, .1)
                ok, d = visivel(px, pz)
                z += passo
                if not ok or not d0 <= d < d1 or dentro(px, pz, DECK) or dist_poly(px, pz, DECK) < .22:
                    continue
                if ocupado(px, pz):
                    continue
                if FB[0] - .1 < px < FB[2] + .1 and FB[1] - .25 < pz < FB[3] + .2:
                    continue
                t = terra(px, pz)
                if rnd(0, 1) < t * 1.15:
                    continue
                alt = 1 + .45 * noise.noise(Vector((px * .22, pz * .22, 9)))
                e = .02
                y = ground(px, pz) + degrau(px, pz)
                nx = (ground(px + .2, pz) + degrau(px + .2, pz) - y) / .2
                nz = (ground(px, pz + .2) + degrau(px, pz + .2) - y) / .2
                if abs(nx) > 1 or abs(nz) > 1:
                    continue
                M_ = Matrix(((1, 0, 0), (0, 1, 0), (nx, -nz, 1))).to_4x4()
                s = rnd(.95, 1.12)
                poe("grama", random.choice(ms), Matrix.Translation((px, -pz, y - .004)) @ M_ @ Matrix.Rotation(random.choice((0, 1, 2, 3)) * math.pi / 2 + rnd(-.3, .3), 4, "Z") @ Matrix.Diagonal((s, s, max(.6, alt) * (1 - .5 * t), 1)))
                n += 1
            x += passo
    print("GRAMA", n, flush=True)


# áreas sem grama: casa 1 com a calçada, lavanderia, garagem
CASAS = [(-60, -61.6, -47.2, -50.3, .5), (-59.8, -67.2, -52.6, -61.4, .4), (-65.6, -62.8, -60, -53.4, .5), (-42.3, -60.3, -35.8, -55.8, .5), (-52.6, -70.5, -35, -61.4, .1), (-44.5, -65, -35, -58.5, .1)]


# ================================================================ deck de pedra
RET = [(*rect_of(h)[:2], rect_of(h)[2] / 2 + .45, rect_of(h)[3] / 2 + .45, rect_of(h)[4] * DEG) for h in D["HOUSES"] if not h["id"].startswith("c1-") and not h.get("open")]
RET += [((a + c) / 2, (b + d) / 2, (c - a) / 2, (d - b) / 2, 0) for a, b, c, d in D["PAVED"] + [D["GREENHOUSE"]["r"]]]
ENTRADA = [(-104.0, -3.2), (-109.8, -2.9), (-113, -1.9), (-116.4, -1.0), (-119.2, .3), (-120.9, 1.6), (-124.8, 2.2), (-124.8, -15.4), (-121.0, -14.4), (-118.2, -12.8), (-114.6, -11.2), (-111.8, -10.0), (-109.8, -9.1), (-104.0, -8.8)]


def ocupado(x, z):
    if any(a - e < x < c + e and b - e < z < d_ + e for a, b, c, d_, e in CASAS):
        return True
    for cx, cz, hw, hd, rot in RET:
        dx, dz = x - cx, -(z - cz); c, s_ = math.cos(rot), math.sin(rot)
        if abs(dx * c + dz * s_) < hw and abs(-dx * s_ + dz * c) < hd:
            return True
    return x < -103 and dentro(x, z, ENTRADA)


def deck_pedra():
    m = K.textured("arenito", T("sandstone_cracks"), 1.5, value=1.0, sat=.5, normal=.5, rough=(.5, .42))
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    s = b.inputs["Base Color"].links[0].from_socket
    bw = N.new("ShaderNodeRGBToBW"); L.new(s, bw.inputs[0])
    k = K.math_node(N, L, "MULTIPLY_ADD", bw.outputs[0], .9, .42)
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "cor"
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; L.new(a.outputs["Color"], sc.inputs[0]); L.new(k, sc.inputs["Scale"])
    man = K.noise_tex(N, L, N.new("ShaderNodeTexCoord").outputs["Object"], .9, 6, .62)
    L.new(K.mix_rgb(N, L, 1.0, sc.outputs[0], K.ramp(N, L, man, [(.32, (.55, .5, .44, 1)), (.56, (1, 1, 1, 1))]), "MULTIPLY"), b.inputs["Base Color"])
    top = _TOPO
    pal = [lin(h) for h in ("#b99e7c", "#b3946f", "#beaa8b", "#b28a66", "#b48f6c", "#a99377", "#b99a76", "#b0845f", "#c2b295")]
    bm = bmesh.new(); lay = bm.verts.layers.float_color.new("cor")
    r = random.Random(5)
    wx0, wz0, wx1, wz1 = D["POOL"]["water"]
    for X0, Z0, X1, Z1 in ((-62, -45.5, -48.1, -36.1), (-48.1, -45.8, -44.7, -41.25)):
        z = Z0
        while z < Z1 - .02:
            h = min(r.choice((.32, .38, .45, .5)), Z1 - z)
            if Z1 - z - h < .15:
                h = Z1 - z
            x = X0
            while x < X1 - .02:
                w = min(r.uniform(.4, .95), X1 - x)
                if X1 - x - w < .15:
                    w = X1 - x
                g_ = .006
                y = top + r.uniform(-.003, .004)
                c = Vector(r.choice(pal)) * r.uniform(.86, 1.05)
                q = [(x + g_, z + g_), (x + w - g_, z + g_), (x + w - g_, z + h - g_), (x + g_, z + h - g_)]
                cima = [bm.verts.new((a + r.uniform(-.004, .004), -b_ + r.uniform(-.004, .004), y + r.uniform(-.002, .002))) for a, b_ in q]
                baixo = [bm.verts.new((v.co.x, v.co.y, top - .05)) for v in cima]
                for v in cima + baixo:
                    v[lay] = (*c, 1)
                bm.faces.new(cima[::-1])
                for i in range(4):
                    bm.faces.new((cima[i], cima[(i + 1) % 4], baixo[(i + 1) % 4], baixo[i]))
                x += w
            z += h
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = K._obj("lajes", bm, [m])
    bv = o.modifiers.new("b", "BEVEL"); bv.width = .004; bv.segments = 2
    cut(o, K.prism('cortador', contorno(-.1)[::-1], lambda x, y: top + .5, 2.5, m))
    rj = K.textured("rejunte", T("red_laterite_soil_stones"), 1.5, tint=lin("#d8c2a6"), value=.7)
    base = K.prism("rejunte", [(x, -z) for x, z in DECK], lambda x, y: top - .008, .4, rj)
    cut(base, K.prism('cortador', contorno(-.1)[::-1], lambda x, y: top + .5, 2.5, rj))


# ================================================================ água
def agua():
    m, N, L, b = K.new_mat("agua_real")
    out = N["Material Output"]
    K.inp(b, "Base Color", (1, 1, 1, 1)); K.inp(b, "Roughness", 0.0); K.inp(b, "IOR", 1.333)
    K.inp(b, ["Transmission Weight", "Transmission"], 1.0)
    pos = N.new("ShaderNodeTexCoord").outputs["Object"]
    n1 = K.noise_tex(N, L, pos, 2.2, 2, .5); n2 = K.noise_tex(N, L, pos, 7.5, 2, .5)
    h = K.math_node(N, L, "ADD", K.math_node(N, L, "MULTIPLY", n1, .028), K.math_node(N, L, "MULTIPLY", n2, .006))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1; bp.inputs["Distance"].default_value = 1.0
    L.new(h, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.86, .97, .99, 1)
    mx = N.new("ShaderNodeMixShader")
    L.new(K.math_node(N, L, "MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), mx.inputs[0])
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    M["water"] = m
    # casco de fibra azul com cáusticas (linhas finas de luz que a água desenha no fundo)
    m, N, L, b = K.new_mat("fibra")
    pos = N.new("ShaderNodeTexCoord").outputs["Object"]
    dis = N.new("ShaderNodeTexNoise"); dis.inputs["Scale"].default_value = 1.6; L.new(pos, dis.inputs["Vector"])
    ad = N.new("ShaderNodeVectorMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = (.55, .55, .55)
    L.new(dis.outputs["Color"], ad.inputs[0]); L.new(pos, ad.inputs[2])
    tot = None
    for esc, lar in ((2.3, .055), (3.9, .05)):
        v = N.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = esc
        L.new(ad.outputs[0], v.inputs["Vector"])
        k = K.ramp(N, L, v.outputs["Distance"], [(0, (1, 1, 1, 1)), (lar, (.35, .35, .35, 1)), (lar * 4, (0, 0, 0, 1))], "EASE")
        bw = N.new("ShaderNodeRGBToBW"); L.new(k, bw.inputs[0])
        tot = bw.outputs[0] if tot is None else K.math_node(N, L, "ADD", tot, bw.outputs[0])
    esc = K.math_node(N, L, "MULTIPLY_ADD", tot, .32, .72)
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[0].default_value = lin("#3fa3d0"); L.new(esc, sc.inputs["Scale"])
    L.new(sc.outputs[0], b.inputs["Base Color"]); K.inp(b, "Roughness", .35)
    M["poolTile"] = m
    M["poolRim"] = K.principled("borda_piscina", lin("#6cbfe2"), rough=.28)


def contorno(e=0.0, n=14):
    """Piscina de fibra da foto: retângulo de lados levemente arqueados e cantos curtos."""
    x0, z0, x1, z1 = D["POOL"]["water"]
    x0, z0, x1, z1 = x0 + e, z0 + e, x1 - e, z1 - e
    P = []
    for (ax, az), (bx, bz) in zip([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]):
        L_ = math.hypot(bx - ax, bz - az); nx, nz = (bz - az) / L_, -(bx - ax) / L_
        for i in range(n):
            t = .035 + .93 * i / (n - 1); q = .2 * L_ / 7.5 * math.sin(math.pi * t)
            P.append((ax + (bx - ax) * t + nx * q, -(az + (bz - az) * t + nz * q)))
    return P


def tubo(pts, r, m, s=12):
    cu = bpy.data.curves.new("tubo", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 5; cu.resolution_u = 16
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    sp.use_endpoint_u = True; sp.order_u = 3; cu.materials.append(m)
    o = bpy.data.objects.new("tubo", cu); scene.collection.objects.link(o)


def piscina():
    t = _TOPO
    aneis = [(-.2, t - .03), (-.2, t + .035), (-.17, t + .05), (-.02, t + .05), (.02, t + .03), (.05, t - .1), (.07, t - .16), (.11, t - .2), (.22, t - 1.2), (.34, t - 1.33)]
    V, F, MI = [], [], []
    n = len(contorno())
    for e, y in aneis:
        V += [(x, z, y) for x, z in contorno(e)]
    for a in range(len(aneis) - 1):
        for k in range(n):
            F.append((a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k)); MI.append(0 if a < 5 else 1)
    F.append(tuple((len(aneis) - 1) * n + k for k in range(n))); MI.append(1)
    poe("casco", malha("casco", V, F, [M["poolRim"], M["poolTile"]], smooth=True, mi=MI), Matrix())
    C_ = contorno(.03)
    poe("agua", malha("agua", [(x, z, t - .17) for x, z in C_], [tuple(range(n))[::-1]], [M["water"]]), Matrix())
    o = bpy.data.objects["agua"]
    if o.data.polygons[0].normal.z < 0:
        o.data.flip_normals()
    x0, z0, x1, z1 = D["POOL"]["water"]
    for dx in (0, .5):          # escadinha de inox no canto noroeste (foto 0604)
        x = x0 + .75 + dx
        tubo([(x, -z0 + .62, t), (x, -z0 + .62, t + .5), (x, -z0 + .6, t + .86), (x, -z0 + .3, t + .92), (x, -z0 - .06, t + .8), (x, -z0 - .16, t + .3), (x, -z0 - .16, t - 1.0)], .021, M["inox"])
    for k in range(3):
        K.box("degrau", x0 + .75, x0 + 1.25, -z0 - .21, -z0 - .11, t - .35 - k * .28, t - .32 - k * .28, M["inox"], bevel=.004)


# ================================================================ telhado telha a telha
def telha_malha(m):
    """Telha paulista: capa em arco com o canal ao lado, 21,5 x 40 cm, com espessura na ponta."""
    X = [-.5, -.42, -.34, -.27, -.2, -.1, 0, .1, .2, .27, .34, .42, .5]
    f = lambda x: .062 * math.sqrt(max(0, 1 - (x / .29) ** 2)) if abs(x) < .29 else -.022 * math.cos((abs(x) - .5) / .21 * math.pi / 2)
    V, F, C = [], [], []
    for t, z0, e in ((0, .026, 1), (1.08, 0, .93)):
        for x in X:
            V.append((x * .215 * (e if abs(x) < .29 else 1), t * .37, f(x) + z0))
    n = len(X)
    F += [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    k = len(V)
    for x in X:
        V.append((x * .215, 0, f(x) + .026 - .016)); V.append((x * .215, .1, f(x) + .008))
    F += [(k + 2 * i, k + 2 * i + 2, i + 1, i) for i in range(n - 1)] + [(k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2, k + 2 * i) for i in range(n - 1)]
    return malha("telha_peca", V, F, [m], smooth=True)


def mat_telha(name, c0, c1, mofo):
    m, N, L, b = K.new_mat(name)
    geo = N.new("ShaderNodeNewGeometry").outputs["Position"]
    oi = N.new("ShaderNodeObjectInfo").outputs["Random"]
    c = K.ramp(N, L, oi, [(0, (*c0, 1)), (.55, (*c1, 1)), (.93, (*[v * 1.12 for v in c1], 1)), (1, (*[v * .62 for v in c0], 1))])
    fino = K.noise_tex(N, L, geo, 38, 5, .65); larg = K.noise_tex(N, L, geo, .8, 7, .68); med = K.noise_tex(N, L, geo, 5, 6, .7)
    c = K.mix_rgb(N, L, .5, c, K.ramp(N, L, fino, [(.3, (.55, .55, .55, 1)), (.7, (1.25, 1.25, 1.25, 1))]), "MULTIPLY")
    k = K.math_node(N, L, "MULTIPLY", K.math_node(N, L, "ADD", larg, med), .5)
    mk = K.ramp(N, L, k, [(.46, (0, 0, 0, 1)), (.63, (mofo, mofo, mofo, 1))])
    c = K.mix_rgb(N, L, mk, c, (*lin("#4a443d"), 1))
    L.new(c, b.inputs["Base Color"]); K.inp(b, "Roughness", .86)
    K.bump_into(N, L, b, fino, .35, .006)
    return m


def chapa_malha(m, t=(1.06, 1.83)):
    """Chapa ondulada de fibrocimento/zinco: onda de 17,7 cm, sobreposta na de baixo."""
    n = 48; V, F = [], []
    for y, z in ((0, .012), (t[1] * 1.06, 0)):
        for i in range(n + 1):
            x = (i / n - .5) * t[0]; V.append((x, y, .024 * math.cos(2 * math.pi * x / (t[0] / 6)) + z))
    for i in range(n + 1):
        V.append((V[i][0], 0, V[i][2] - .008))
    F = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)] + [(2 * n + 2 + i, 2 * n + 3 + i, i + 1, i) for i in range(n)]
    return malha("chapa_peca", V, F, [m], smooth=True)


ONDA = {}


def telhados():
    ONDA.update({"telha_laranja": mat_telha("t_laranja", lin("#c07a52"), lin("#d99a72"), .4), "zinco_ferrugem": mat_telha("t_ferrugem", lin("#7c5a4e"), lin("#96766a"), .7), "fibrocimento": mat_telha("t_fibro", lin("#8f8b84"), lin("#aaa69e"), .85),
                 "zinco_azul": mat_telha("t_azul", lin("#7fa2b8"), lin("#94b6c9"), .35), "zinco_claro": mat_telha("t_claro", lin("#b8bab8"), lin("#d2d4d2"), .3)})
    ripa = K.textured("ripa_solta", T("wood_planks_dirt"), 1.2, tint=lin("#a08470"), value=.8)
    desb, barro = mat_telha("t_desb", lin("#b9a493"), lin("#d2c3b4"), .5), mat_telha("t_barro", lin('#95522f'), lin('#b57146'), .7)
    mats = {}
    for o in bpy.data.objects:
        if o.name.startswith("telhado") and o.type == "MESH" and o.data.materials and o.data.materials[0] in (M["tile"], M["fadedtile"]):
            if o.name.startswith("telhado_portao"):
                mats[o.name] = mat_telha("t_portao", lin("#5a4a3e"), lin("#7b6754"), .95); continue
            mats[o.name] = desb if o.data.materials[0] == M["fadedtile"] else barro
        elif o.name.startswith(("telhado", "cobertura")) and o.type == "MESH" and o.data.materials and o.data.materials[0] in (M["rust"], M["fibro"], M["bluemetal"], M["metallight"], M["orange"]):
            mats[o.name] = ONDA[o.data.materials[0].name.split(".")[0]]
    peca = {}
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in [o for o in bpy.data.objects if o.name in mats]:
        mt = mats[o.name]
        onda = mt in ONDA.values(); PW, PH = (1.0, 1.75) if onda else (.215, .37)
        me0 = peca.setdefault(mt.name, (chapa_malha if onda else telha_malha)(mt)) if mt.name not in peca else peca[mt.name]
        mw = o.matrix_world.copy()
        grupos = {}
        for p in o.data.polygons:
            nn = (mw.to_3x3() @ p.normal).normalized()
            if nn.z < 0:
                nn = -nn
            key = next((k for k in grupos if (Vector(k) - nn).length < .02), None) or tuple(nn)
            grupos.setdefault(key, []).extend(mw @ o.data.vertices[i].co for i in p.vertices)
        for nn, pts in grupos.items():
            nn = Vector(nn)
            up = (Vector((0, 0, 1)) - nn * nn.z).normalized(); u = up.cross(nn).normalized()
            c0 = sum(pts, Vector()) / len(pts)
            P2 = [((p - c0).dot(u), (p - c0).dot(up)) for p in pts]
            from mathutils.geometry import convex_hull_2d
            H = [P2[i] for i in convex_hull_2d([Vector(p) for p in P2])]
            ar = sum(a[0] * b_[1] - b_[0] * a[1] for a, b_ in zip(H, H[1:] + H[:1]))
            if ar < 0:
                H = H[::-1]
            ed = []
            for a, b_ in zip(H, H[1:] + H[:1]):
                l = math.hypot(b_[0] - a[0], b_[1] - a[1])
                if l > .05:
                    ed.append((-(b_[1] - a[1]) / l, (b_[0] - a[0]) / l, ((b_[1] - a[1]) * a[0] - (b_[0] - a[0]) * a[1]) / l))
            x0, x1 = min(p[0] for p in H), max(p[0] for p in H); y0, y1 = min(p[1] for p in H), max(p[1] for p in H)
            reg = Matrix((u, up, nn)).transposed().to_4x4()
            nc, nr = max(1, round((x1 - x0) / PW)), max(1, math.ceil((y1 - y0 + .07) / PH - .25))
            for r in range(nr):
                for c in range(nc):
                    x, y = x0 + (c + .5) * (x1 - x0) / nc, y0 - .07 + r * (y1 - y0 + .07) / nr
                    cor = [min(e[0] * (x + a) + e[1] * (y + b_) + e[2] for e in ed) for a, b_ in ((-.47 * PW, .07), (.47 * PW, .07), (-.47 * PW, PH), (.47 * PW, PH))]
                    if max(cor) < .0:
                        continue
                    me = me0
                    pos = c0 + u * x + up * y + nn * (.045 + rnd(0, .007))
                    if min(cor) < -.02 and (y > y0 + .1 or onda):   # telha cortada no espigão
                        bm = bmesh.new(); bm.from_mesh(me0)
                        for e in ed:
                            if abs(e[0]) > .05 or onda and e[1] < -.9:
                                pn = Vector((e[0], e[1], 0)); d = e[0] * x + e[1] * y + e[2]
                                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=-pn * d, plane_no=pn, clear_inner=True)
                        me = bpy.data.meshes.new("telha_cortada"); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(mt)
                    poe('telha', me, Matrix.Translation(pos) @ reg @ (Matrix() if onda else Matrix.Rotation(rnd(-.018, .018), 4, 'Z') @ Matrix.Rotation(rnd(-.012, .012), 4, 'Y'))); n += 1
            # ripas soltas por cima (foto 0604)
            if "c1-main" in o.name or "c1-north" in o.name:
                for _ in range(int((x1 - x0) * (y1 - y0) / 3.2)):
                    x, y = rnd(x0, x1), rnd(y0 + .4, y1)
                    if min(e[0] * x + e[1] * y + e[2] for e in ed) < .45:
                        continue
                    L_ = rnd(.8, 1.6)
                    q = (reg @ Matrix.Rotation(rnd(-.1, .1), 4, "Z")).to_euler()
                    K.obox("ripa_solta", c0 + u * x + up * y + nn * .135, (.06, L_, .022), q, ripa, bevel=.004)
        o.hide_render = True
    # chapas azuis translúcidas da casa 2 e do caseiro: onduladas, não lona lisa (foto 0588)
    N, L = M["tarp"].node_tree.nodes, M["tarp"].node_tree.links; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord").outputs["Object"]; ondas = []
    for o in bpy.data.objects:
        if o.name.startswith("lona") and o.parent and o.data.materials and o.data.materials[0] == M["tarp"]:
            ondas.append(o); o.location.z += .1
    wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Y"; wv.inputs["Scale"].default_value = 1.78; L.new(tc, wv.inputs["Vector"])
    K.bump_into(N, L, b, wv.outputs["Fac"], 1.0, .05)
    L.new(K.ramp(N, L, K.noise_tex(N, L, tc, 1.4, 7, .7), [(.3, lin("#5f8fb0")), (.6, lin("#8fbcd6"))]), b.inputs["Base Color"]); K.inp(b, "Roughness", .35)
    for o in bpy.data.objects:       # cumeeiras: sobem até a crista das telhas
        if o.name.startswith(('cumeeira', 'espigao')) and o.parent:
            o.location.z += .05
            if o.data.materials and o.data.materials[0] in (M["tile"], M["fadedtile"]):
                o.data.materials[0] = desb if o.data.materials[0] == M["fadedtile"] else barro
    print("TELHAS", n, flush=True)


# ================================================================ coqueiros
def fronde(seed, seca=False, m=None, mr=None):
    r = random.Random(seed)
    Lf = r.uniform(4.4, 5.4); V, F, C, MI = [], [], [], []
    cai = r.uniform(.6, .95) * (1.5 if seca else 1)
    P = [Vector((0, 0, 0))]; ang = .62
    S = 34
    for i in range(S):
        t = i / S
        ang -= cai * 2.0 / S * (.35 + 1.3 * t)
        P.append(P[-1] + Vector((math.cos(ang), 0, math.sin(ang))) * Lf / S)
    def pt(t):
        k = min(S - 1e-4, t * S); i = int(k); return P[i].lerp(P[i + 1], k - i), (P[min(S, i + 1)] - P[i]).normalized()
    # raque
    for i in range(S + 1):
        w = .035 * (1 - i / S) + .006
        k = len(V)
        d = (P[min(S, i + 1)] - P[max(0, i - 1)]).normalized(); up = Vector((-d.z, 0, d.x))
        V += [tuple(P[i] + Vector((0, -w, 0))), tuple(P[i] + up * w * .7), tuple(P[i] + Vector((0, w, 0))), tuple(P[i] - up * w * .5)]
        C += [(.42, .4, .16) if not seca else (.45, .33, .2)] * 4
        if i:
            for q in range(4):
                F.append((k - 4 + q, k - 4 + (q + 1) % 4, k + (q + 1) % 4, k + q)); MI.append(0)
    N_ = 96
    for i in range(N_):
        t = .13 + .87 * i / N_
        o, d = pt(t)
        ll = (1.05 * math.sin(math.pi * min(1, .22 + .8 * t)) ** .7 + .12) * r.uniform(.85, 1.08)
        for sd in (-1, 1):
            if r.random() < (.12 if seca else .03):
                continue
            fr = .55 + .5 * t + r.uniform(-.12, .12)
            dv = (d * fr + Vector((0, sd, 0)) + Vector((0, 0, r.uniform(-.05, .28)))).normalized()
            w = .0155 * r.uniform(.8, 1.15); q = r.uniform(.8, 1.2)
            base = (.105 * q, .165 * q, .045 * q) if not seca else (.27 * q, .22 * q, .145 * q)
            if not seca and r.random() < .08:
                base = (.3, .32, .1)
            k = len(V); p = o.copy(); v = dv.copy(); sg = 5
            for j in range(sg + 1):
                u = j / sg
                lw = w * (math.sin(math.pi * (.18 + .8 * u)) ** .6 if u < 1 else .05)
                sdv = v.cross(Vector((0, 0, 1)))
                sdv = sdv.normalized() if sdv.length > .05 else Vector((1, 0, 0))
                V += [tuple(p + sdv * lw + Vector((0, 0, -lw * .55))), tuple(p), tuple(p - sdv * lw + Vector((0, 0, -lw * .55)))]
                cc = tuple(c * (.8 + .4 * u) for c in base); C += [cc] * 3
                p = p + v * ll / sg
                v = (v + Vector((0, 0, -(.2 + .45 * u) * (2.0 if seca else 1.35)))).normalized()
                if j:
                    for z_ in (0, 1):
                        F.append((k + 3 * (j - 1) + z_, k + 3 * (j - 1) + z_ + 1, k + 3 * j + z_ + 1, k + 3 * j + z_)); MI.append(0)
    return malha(f"fronde{seed}", V, F, [m], C, smooth=True, mi=MI)


def palms():
    fm = mat_folha("folha_coco", (1, 1, 1), trans=.34, rough=.36, amp=.3, hue=.02)
    vd = [fronde(i, m=fm) for i in range(6)]; sc = [fronde(20 + i, True, fm) for i in range(3)]
    casca = K.textured("casca_coco", T("palm_tree_bark"), .9, value=.6)
    coco = K.principled("coco", lin("#7d8a3a"), rough=.5)
    pos = [(-65.4, -37.6, 7), (-66.9, -43.3, 7.6)] + [(-80 + 1.5 * math.cos(k * 1.9) + .5 * (k % 3), -58.5 + 1.5 * math.sin(k * 1.9), 6.2 + 1.1 * (k * 7 % 4)) for k in range(8)] + [(-79 + .8 * math.cos(k * 2.2), -44.5 + .8 * math.sin(k * 2.2), 3.2 + .5 * (k % 3)) for k in range(5)] + [(x + (9 if -53 < z < -43 and x > -41 else 0), z, 6 + (i * 5 % 4) * .5) for i, (x, z) in enumerate(D['PALMS']) if not (x < -66 and z < -38) and (x, z) != (-41.6, -50.5)]
    for x, z, h in pos:
        y = ground(x, z) + degrau(x, z); lx, ly = rnd(-.5, .5), rnd(-.5, .5)
        V, F = [], []; n, s = 60, 14
        fino = .62 if x < -72 else 1
        for i in range(n + 1):
            t = i / n; r = fino * (.125 + .13 * (1 - t) ** 6 + .012 * (i % 2)); r *= 1 - .25 * t
            for k in range(s):
                a = 2 * math.pi * k / s
                V.append((x + lx * t * t + r * math.cos(a), -z + ly * t * t + r * math.sin(a), y - .1 + (h + .1) * t))
        F = [(i * s + k, i * s + (k + 1) % s, (i + 1) * s + (k + 1) % s, (i + 1) * s + k) for i in range(n) for k in range(s)]
        poe("estipe", malha("estipe", V, F, [casca], smooth=True), Matrix())
        top = Vector((x + lx, -z + ly, y + h)); q = 27 if fino == 1 else 11
        a0 = rnd(0, 6)
        for k in range(q):
            t = k / q
            el = 1.0 - 1.35 * t + rnd(-.1, .1)       # de cima para baixo da copa
            seca = t > .9
            poe("fronde", random.choice(sc if seca else vd), Matrix.Translation(top + Vector((0, 0, .1 - .25 * t))) @ Matrix.Rotation(a0 + k * 2.39996, 4, "Z") @ Matrix.Rotation(-(el - .45) if not seca else 1.0, 4, "Y") @ Matrix.Rotation(rnd(-.35, .35), 4, "X") @ Matrix.Scale((rnd(.82, 1.05) * (.75 + .25 * min(1, t * 4))) * (.72 if fino < 1 else 1), 4))
        for k in range(9 if fino == 1 else 0):
            a = rnd(0, 6.28); K.sphere("coco", top.x + .26 * math.cos(a), top.y + .26 * math.sin(a), top.z - rnd(.12, .4), .11, coco, squash=1.15, seg=16)


# ================================================================ fachada, canteiro, móveis
def fachada():
    for o in list(bpy.data.objects):     # tira as janelas genéricas do lado sul/leste da casa 1
        if o.parent and o.parent.name == GR["c1-main"].name and not o.name.startswith(("telhado", "forro", "testeira", "cumeeira", "espigao", "parede", "embasamento", "calcada", "rodape")):
            bpy.data.objects.remove(o)
    y0 = GR['c1-main'].matrix_world.translation.z + .15
    zf, xa, xb = -50.75, -59.55, -47.65
    esc = K.principled("esquadria", lin("#2c1d15"), rough=.45)
    pano = K.textured("persiana", "hessian_230", .6, sat=.1, value=1.9, tint=lin("#efe9dd"), normal=.3) if "hessian_230" in K.ASSETS else K.principled("persiana", lin("#ddd8ca"), rough=.9)
    vid = K.principled("vidro_escuro", lin("#0c1012"), rough=.03); K.inp(vid.node_tree.nodes["Principled BSDF"], ["Specular IOR Level", "Specular"], .9)
    B = lambda n, x0, x1, z0, z1, a, b, m, bev=.004: K.box(n, x0, x1, -z1, -z0, y0 + a, y0 + b, m, bevel=bev)
    # mureta de tijolinho com pingadeira e fiada de pedra embaixo
    B("mureta", xa + .1, xb + .15, zf, zf + .17, .14, .98, M["brickface"])
    B("pingadeira", xa + .06, xb + .2, zf - .02, zf + .21, .98, 1.03, M["stone"])
    B("fiada_pedra", xa + .1, xb + .16, zf, zf + .2, -.15, .16, MURO)
    n = 9; w = (xb - xa) / n; tipo = "vpvvpvvpv"
    for i in range(n + 1):
        x = xa + i * w
        B("montante", x - .05, x + .05, zf - .02, zf + .1, 1.0, 3.05, esc)
    B("verga", xa, xb, zf - .02, zf + .11, 2.86, 3.05, esc)
    for i, k in enumerate(tipo):
        a, b = xa + i * w + .05, xa + (i + 1) * w - .05
        if k == "p":
            nv = 40; V = []
            for j in range(nv + 1):
                x = a + (b - a) * j / nv; dz = .012 * math.sin(j * 1.35) + .006 * math.sin(j * .5)
                V += [(x, -(zf + .075 + dz), y0 + 1.04), (x, -(zf + .075 + dz * .6), y0 + 2.86)]
            poe("persiana", malha("persiana", V, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(nv)], [pano], smooth=True), Matrix())
        else:
            B("vidro", a, b, zf + .02, zf + .035, 1.03, 2.86, vid, 0)
            for xx in (a, (a + b) / 2, b):
                B("caixilho", xx - .022, xx + .022, zf + .02, zf + .06, 1.03, 2.86, esc, .002)
            for yy in (1.05, 2.84):
                B("caixilho", a, b, zf + .02, zf + .06, yy - .025, yy + .025, esc, .002)
    # lado leste: porta de vidro na quina, montantes, ar-condicionado, toldo enrolado
    xe = -47.65
    E = lambda n_, z0, z1, a, b, d0, d1, m, bev=.004: K.box(n_, xe + d0, xe + d1, -z1, -z0, y0 + a, y0 + b, m, bevel=bev)
    E("vidro", -52.1, -50.85, .15, 2.9, .0, .025, vid, 0)
    for z in (-52.15, -50.8, -54.4, -56.4, -58.4, -60.9):
        E("montante", z - .045, z + .045, .1, 3.05, 0, .06, esc)
    E("rodape", -61.0, -50.6, -.12, .16, -.05, .07, M["white"])
    ar = K.principled("ar", lin("#d8d6cf"), rough=.5)
    E("ar_cond", -55.6, -54.8, 1.75, 2.3, 0, .38, ar, .02)
    gr = K.principled("ar_grade", lin("#3a3c3c"), rough=.6)
    for k in range(9):
        E("ar_grade", -55.52, -54.88, 1.8 + k * .05, 1.82 + k * .05, .38, .386, gr, 0)
    lonac = K.principled("lona_cinza", lin("#77776f"), rough=.85)
    E("toldo", -56.8, -52.2, 2.45, 2.95, .52, .55, lonac, .004)
    E("toldo", -60.6, -57.0, 2.55, 2.95, .52, .55, lonac, .004)


def lanternim():
    """Volume alto com telhado de uma água e janelinhas, na ponta oeste da casa 1 (fotos 0603 e 0604)."""
    y = GR["c1-main"].matrix_world.translation.z
    esc = K.principled("madeira_lanternim", lin("#3a2219"), rough=.6); vid = bpy.data.materials["vidro_escuro"]
    x0, x1, z0, z1 = -60.6, -56.0, -58.6, -55.6
    K.box("lanternim", x0, x1, -z1, -z0, y + 3.2, y + 5.35, M["woodwall"], bevel=.01)
    for i in range(4):
        a = x0 + .35 + i * 1.05
        K.box("lan_vidro", a, a + .85, -z1 - .02, -z1 + .02, y + 4.75, y + 5.15, vid, bevel=0)
        K.box("lan_caixilho", a - .05, a + .9, -z1 - .035, -z1 - .015, y + 5.13, y + 5.2, esc, bevel=.003)
    for k, m in ((0, M["frame"]), (1, bpy.data.materials["t_desb"])):   # laje inclinada: sobe para oeste
        a, b = Vector((x0 - .7, -(z0 + z1) / 2, y + 5.72 + .12 * k)), Vector((x1 + 1.0, -(z0 + z1) / 2, y + 5.05 + .12 * k))
        K.beam("lan_teto", a, b, z1 - z0 + 1.5 - .1 * k, .13, m, bevel=.01)


def canteiro():
    x0, z0, x1, z1 = FB
    y = ground(-57, -47) + .02
    # muro de arrimo em pedras soltas de verdade
    pal = [lin(h) for h in ("#9a7a60", "#86694f", "#a88a6c", "#937d68", "#75594a", "#a38264")]
    m = cor_atributo(K.textured("pedra_arrimo", T("sandstone_cracks"), .9, sat=.45, value=1.15, normal=1.5))
    r = random.Random(3)
    base_ = lambda x: ground(x, muro_z(x) + .7)
    topo_ = lambda x: ground(x, muro_z(x) - .3) + muro_alt(x) + .015
    V, F, C = [], [], []
    cw, ch = .27, .2; sem = {}
    for a in range(int((-38.0 - x0) / cw) + 2):
        for b_ in range(-1, 8):
            sem[a, b_] = (x0 - .15 + (a + .5 * (b_ % 2) + r.uniform(-.36, .36)) * cw, (b_ + r.uniform(-.36, .36)) * ch)
    for (a, b_), (sx, sy) in sem.items():        # cada pedra é a célula mais próxima do seu centro, com junta de massa
        yb, yt = base_(sx) - .12, topo_(sx) - .05; P = [(sx - .5, sy - .5), (sx + .5, sy - .5), (sx + .5, sy + .5), (sx - .5, sy + .5)]
        cortes = [((q[0] - sx), (q[1] - sy), ((q[0] ** 2 - sx ** 2) + (q[1] ** 2 - sy ** 2)) / 2) for k_, q in sem.items() if k_ != (a, b_) and abs(k_[0] - a) < 3 and abs(k_[1] - b_) < 3] + [(0, 1, yt - yb), (0, -1, 0)]
        for nx, ny, d in cortes:
            Q = []
            for u, v in zip(P, P[1:] + P[:1]):
                du, dv = nx * u[0] + ny * u[1] - d, nx * v[0] + ny * v[1] - d
                if du <= 0: Q.append(u)
                if (du < 0) != (dv < 0): f = du / (du - dv); Q.append((u[0] + (v[0] - u[0]) * f, u[1] + (v[1] - u[1]) * f))
            P = Q
            if len(P) < 3: break
        if len(P) < 3: continue
        mx, my = sum(u[0] for u in P) / len(P), sum(u[1] for u in P) / len(P); raio = min(math.hypot(u[0] - mx, u[1] - my) for u in P)
        if raio < .035: continue
        P2 = []                                   # quinas aparadas
        for u, v, w in zip(P[-1:] + P[:-1], P, P[1:] + P[:1]):
            P2 += [(v[0] + (u[0] - v[0]) * .16, v[1] + (u[1] - v[1]) * .16), (v[0] + (w[0] - v[0]) * .16, v[1] + (w[1] - v[1]) * .16)]
        f0, f1 = 1 - .009 / raio, 1 - .03 / raio; k = len(V); m_ = len(P2); fr = r.uniform(.15, .2); c = Vector(r.choice(pal)) * r.uniform(.6, 1.05); ix, iy = r.uniform(-.06, .06), r.uniform(-.08, .08)
        for f_, dz in ((f0, .11), (f0, fr - .018), (f1, fr)):
            for u in P2:
                x, h_ = mx + (u[0] - mx) * f_, my + (u[1] - my) * f_
                V.append((x, -(muro_z(x) + dz + ((x - mx) * ix + (h_ - my) * iy if dz > .12 else 0)), yb + h_)); C.append(tuple(c))
        for g_ in (0, 1):
            F += [(k + g_ * m_ + q, k + g_ * m_ + (q + 1) % m_, k + (g_ + 1) * m_ + (q + 1) % m_, k + (g_ + 1) * m_ + q) for q in range(m_)]
        F.append(tuple(k + 2 * m_ + q for q in range(m_)))
    # massa por trás das pedras e capa de cimento no topo, acompanhando a curva
    massa = detail("massa_muro", "gravel_concrete", lin("#8a7a69"), .5); capa_ = detail("capa_muro", "gravel_concrete", lin("#a59a8a"), .4)
    xs = [x0 - .15 + i * .3 for i in range(int((-37.6 - x0) / .3) + 1)]
    def fita(nome, mt, za, zb, ya, yb):
        Vf, Ff = [], []
        for x in xs:
            z = muro_z(x); Vf += [(x, -(z + za), ya(x)), (x, -(z + zb), ya(x)), (x, -(z + zb), yb(x)), (x, -(z + za), yb(x))]
        for i in range(len(xs) - 1):
            for q in range(4):
                Ff.append((4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q))
        Ff += [(3, 2, 1, 0), tuple(4 * (len(xs) - 1) + q for q in range(4))]
        me = malha(nome, Vf, Ff, [mt]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        poe(nome, me, Matrix())
    fita("muro_massa", massa, .125, -.26, lambda x: base_(x) - .3, lambda x: topo_(x) - .045)
    fita("muro_capa", capa_, .215, -.28, lambda x: topo_(x) - .05, lambda x: topo_(x) + .005)
    poe("arrimo", malha("arrimo", V, F, [m], C), Matrix())
    terra_ = K.textured("terra_canteiro", T("red_laterite_soil_stones"), 1.4, tint=lin("#c8a88c"), value=.7, sat=.7)
    K.box("terra", x0, x1, -z1, -z0, y - .2, y + .09, terra_, bevel=.02)
    br = detail("meio_fio_caiado", "gravel_concrete", lin("#dedbd0"), .3)
    for a in range(int((x1 - x0) / 1.0)):
        K.obox("meio_fio", (x0 + a + .5, -z1 + rnd(-.01, .01), y + .06), (.985, .11, .2), (0, 0, rnd(-.008, .008)), br, bevel=.015)
    K.obox("meio_fio", (x1, -(z0 + z1) / 2, y + .06), (.11, z1 - z0, .2), (0, 0, 0), br, bevel=.015)
    for _ in range(900):
        x, z = rnd(x0 + .2, x1 - .2), rnd(z0 + .2, z1 - .15)
        if noise.noise(Vector((x * .5, 4, 2))) < -.25:
            continue
        K.place_variant(random.choice(("periwinkle_plant",) * 7 + ("flower_heliophila", "flower_ursinia")), x, -z, y + .07, rnd(0, 360), height=rnd(.3, .62))


def moveis():
    top = _TOPO
    for o in list(bpy.data.objects):
        if o.name.startswith(("espreguicadeira", "chuveiro", "ralo")):
            bpy.data.objects.remove(o)
    pl = K.principled("plastico_branco", lin("#eceae4"), rough=.38)
    def esp(cx, cz, ang):
        R = Matrix.Translation((cx, -cz, top)) @ Matrix.Rotation(ang, 4, "Z")
        def bar(a, b, w, t):
            a, b = Vector(a), Vector(b); d = b - a
            q = d.to_track_quat("X", "Z").to_matrix().to_4x4()
            o = K.box("espreg", -d.length / 2, d.length / 2, -w / 2, w / 2, -t / 2, t / 2, pl, bevel=min(w, t) * .3)
            o.matrix_world = R @ Matrix.Translation((a + b) / 2) @ q
        for s in (-.3, .3):
            bar((-1.0, s, .33), (.3, s, .33), .045, .06)              # longarinas
            bar((.25, s, .33), (.92, s, .98), .045, .055)             # encosto
            bar((-.82, s, .33), (-.55, s, .0), .045, .04); bar((.05, s * 1.08, .5), (-.35, s * 1.08, 0), .045, .035)
            bar((.05, s * 1.08, .5), (.62, s * 1.08, 0), .045, .035); bar((-.05, s * 1.08, .53), (.5, s * 1.08, .56), .06, .03)
        for i in range(11):
            x = -.98 + i * .115; bar((x, -.29, .355), (x, .29, .355), .09, .014)
        for i in range(8):
            t = (i + .5) / 8; bar((.25 + .67 * t, -.29, .345 + .65 * t), (.25 + .67 * t, .29, .345 + .65 * t), .1, .014)
        for x in (-.55, -.35, .62):
            bar((x, -.31, .02), (x, .31, .02), .035, .035)
    esp(-49.5, -39.35, .12); esp(-49.45, -40.75, -.05)
    pau = K.textured("esteio_velho", T("wood_planks_grey"), 1.0, tint=lin("#d8d6c0"), value=1.5)
    sx, sz = -44.75, -42.1
    K.box("esteio_chuveiro", sx - .06, sx + .06, -sz - .06, -sz + .06, top - .1, top + 2.45, pau, bevel=.01)
    K.tube("cano", Vector((sx - .09, -sz, top + .9)), Vector((sx - .09, -sz, top + 2.36)), .012, M["inox"], 12)
    K.tube("cano", Vector((sx - .09, -sz, top + 2.36)), Vector((sx - .52, -sz + .1, top + 2.4)), .012, M["inox"], 12)
    K.cyl("ducha", sx - .52, -sz + .1, .075, top + 2.3, top + 2.38, M["inox"], verts=24, r2=.02)
    az = K.principled("tampa_fibra", lin("#4c9cc4"), rough=.4)   # tampa da casa de máquinas no gramado
    y = ground(-53, -34)
    K.obox("tampa", (-51.9, 33.7, y + .12), (1.5, 1.1, .12), (.02, .05, .3), az, bevel=.03); K.obox("tampa", (-51.9, 33.7, y + .19), (1.15, .75, .05), (.02, .05, .3), az, bevel=.02)
    # lajes do caminho
    pal = [lin(h) for h in ("#cdb593", "#b99f80", "#d8c6a8", "#c0a88c")]
    pm = cor_atributo(K.textured("laje_caminho", T("sandstone_cracks"), 1.3, sat=.4, value=1.5))
    V, F, C = [], [], []
    for (a, b), (c, d) in zip(TRILHA, TRILHA[1:]):
        L_ = math.hypot(c - a, d - b); n = max(1, round(L_ / .55))
        for i in range(n):
            t = (i + .5) / n; x, z = a + (c - a) * t, b + (d - b) * t
            an = math.atan2(d - b, c - a) + rnd(-.08, .08); k = len(V); y = ground(x, z) + degrau(x, z) + .02; cc = Vector(random.choice(pal)) * rnd(.85, 1.1)
            m_ = 7; q = [(.31 * math.cos(2 * math.pi * j / m_ + .4) * rnd(.9, 1.12), .5 * math.sin(2 * math.pi * j / m_ + .4) * rnd(.88, 1.12)) for j in range(m_)]
            for h in (0, -.09):
                for px, pz in q:
                    V.append((x + px * math.cos(an) - pz * math.sin(an), -(z + px * math.sin(an) + pz * math.cos(an)), y + h)); C.append(tuple(cc))
            F += [tuple(range(k + m_ - 1, k - 1, -1))] + [(k + j, k + (j + 1) % m_, k + m_ + (j + 1) % m_, k + m_ + j) for j in range(m_)]
    poe("lajes_caminho", malha("lajes_caminho", V, F, [pm], C), Matrix())


# ================================================================ vegetação
def viva(objs):
    K.recolor_leaves(objs, hue=.522, sat=1.1, value=1.12)


def plantar(mid, x, z, h, var=True):
    y = ground(x, z) + degrau(x, z) - .03
    if var:
        K.place_variant(mid, x, -z, y, rnd(0, 360), height=h, hook=viva)
    else:
        K.place(mid, x, -z, y, rnd(0, 360), height=h, hook=viva)


def vegetacao():
    fl = "arvore_florida"; K.ASSETS[fl] = K.ASSETS["jacaranda_tree"]
    def ama(objs):
        K.recolor_leaves(objs, hue=.5, sat=1.1, value=1.1)
        for m in {sl.material for o in objs for sl in o.material_slots if sl.material}:
            N, L = m.node_tree.nodes, m.node_tree.links
            for h in [q for q in N if q.type == "HUE_SAT"]:
                k = K.ramp(N, L, K.noise_tex(N, L, N.new("ShaderNodeNewGeometry").outputs["Position"], .75, 5, .7), [(.44, (0, 0, 0)), (.52, (1, 1, 1))])
                bw = N.new("ShaderNodeRGBToBW"); L.new(k, bw.inputs[0])
                for so in [l.to_socket for l in h.outputs["Color"].links]:
                    L.new(K.mix_rgb(N, L, bw.outputs[0], h.outputs["Color"], (*lin("#e3b51c"), 1)), so)
    wx, wz = D["WINDMILL"]["c"]
    n = 0
    for i, (x, z, r, cr, cg, cb) in enumerate(D["site"]["trees"]):
        if dist_poly(x, z, DECK) < 4 or (-72 < x < -46 and -66 < z < -34) or math.hypot(x - wx, z - wz) < 2.4 or x > LOT["x1"] or x < LOT["x0"] or z < LOT["z0"] or z > LOT["z1"]:
            continue
        if any(math.hypot(x - c_["C"][0], -z - c_["C"][1]) < max(11, r * 1.8) and c_["C"][2] < ground(x, z) + 14 for _, c_ in CAMS) or math.hypot(x + 40, z + 32) < 20 or math.hypot(x + 4.8, z + 8.2) < 5 or -112 < x < -88 and abs(z + 6) < 5 or x < -103 and dist_poly(x, z, ENTRADA) < 3 or ocupado(x, z):
            continue
        flor = cr > 170 and cb < 80
        op = ["jacaranda_tree", "island_tree_01", "island_tree_02", "tree_small_02"] if r > 2.3 else ["island_tree_02", "tree_small_02", "tree_small_02"]
        mid = fl if flor else op[(i * 7 + int(x * 3)) % len(op)]
        src_, mn, mx = K.model_src(mid, ama if flor else viva)
        s_ = 2 * max(1.3, r) * 1.3 / max(mx.x - mn.x, mx.y - mn.y); h = (mx.z - mn.z) * s_; top = clamp(r * 1.6 + 3.5, 3, 17)
        if h > top * 1.2:
            s_ *= (top * 1.2 / h) ** .6
        K._instance(mid, src_, mn, mx, x, -z, ground(x, z) + degrau(x, z) - .08, rnd(0, 360), s_); n += 1
    print("ARVORES", n, flush=True)
    for i in range(16):   # arbusto na quina do deck
        a, r_ = i * 2.4, .72 * math.sqrt(i / 16)
        x, z = -48.1 + r_ * math.cos(a), -35.0 + r_ * math.sin(a)
        K.place_variant("searsia_lucida", x, -z, ground(x, z) - .05, rnd(0, 360), height=(1.75 - .75 * r_ ** 1.5) * rnd(.85, 1.05), k=random.randrange(4), hook=viva)
    for x, z, h in [(-57.4 + rnd(-1.2, 1.2), -33.6 + rnd(-1, 1), rnd(1.6, 2.9)) for _ in range(22)]:
        plantar("shrub_03", x, z, h)
    for x, z, h in ((-61.5, -49.6, .9), (-63.3, -48.9, .8), (-66.2, -47, 1.1), (-70, -46.5, 1.2), (-57.5, -49.4, 1.0), (-60.8, -50.4, 1.3), (-77, -52, 1.6), (-79, -47, 1.5), (-74, -45, .9)):
        plantar(random.choice(("searsia_lucida", "shrub_02")), x, z, h)
    for _ in range(80):     # folhas caídas e matinhos no gramado
        x, z = rnd(-66, -38), rnd(-49, -32)
        if visivel(x, z)[0] and not dentro(x, z, DECK) and dist_poly(x, z, DECK) > .4 and not (z < -46.4 and x < -47):
            plantar("dandelion_01", x, z, rnd(.05, .1))


def cerca_viva():
    """Cerca viva fechada até o chão: três fileiras de arbustos cheios, sem parede falsa aparente."""
    H = D["HEDGE"]["h"]; n = 0
    casca_ = K.principled("miolo_cerca", lin("#141a0c"), rough=1)
    for path in D["HEDGE"]["paths"]:
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            L_ = math.hypot(bx - ax, bz - az); dx, dz = (bx - ax) / L_, (bz - az) / L_
            c = (W(ax, az) + W(bx, bz)) / 2
            if L_ > 6:
                K.obox("miolo", (c.x, c.y, c.z + .9), (L_, .25, 1.8), (0, 0, math.atan2(-dz, dx)), casca_, bevel=0)
            t = 0
            porta = min(ax, bx) > -122 and max(ax, bx) < -108 and abs((az + bz) / 2 + 6) < 12
            while t < L_:
                for off, h, y0 in ((-.75, .55, -.1), (.75, .55, -.1), (0, 1.0, -.1), (-.4, .95, .5), (.4, .95, .5)):
                    o_ = off + rnd(-.15, .15); q = t + rnd(-.2, .2)
                    x, z = ax + dx * q - dz * o_, az + dz * q + dx * o_
                    z += (3.3 if (az + bz) / 2 > -6 else -3.3) if porta else 0
                    e = K.place_variant("searsia_lucida", x, -z, ground(x, z) + y0, rnd(0, 360), height=H * h * rnd(.85, 1.12) * (1.45 if porta else 1.1), k=random.randrange(4), hook=viva); n += 1
                t += .75
    print("CERCA", n, flush=True)


def morros():
    """Linha de morros cobertos de mata no horizonte (fotos 0588, 0594), fora do terreno."""
    m, N, L, b = K.new_mat("morros")
    g_ = N.new("ShaderNodeNewGeometry").outputs["Position"]
    L.new(K.ramp(N, L, K.noise_tex(N, L, g_, .09, 10, .8), [(.36, lin("#121a10")), (.66, lin("#33432a"))]), b.inputs["Base Color"]); K.inp(b, "Roughness", 1)
    V, F = [], []; n = 900
    for i in range(n):
        a = 2 * math.pi * i / n; alt = 22 + 46 * (noise.noise(Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, 5))) + .5) + 5 * noise.noise(Vector((math.cos(a) * 25, math.sin(a) * 25, 2))) + 3 * noise.noise(Vector((math.cos(a) * 140, math.sin(a) * 140, 7)))
        for r_, h in ((300, -8), (330, 7 + 3 * noise.noise(Vector((math.cos(a) * 160, math.sin(a) * 160, 1)))), (560, alt * .35), (760, alt), (900, -12)):
            V.append((r_ * math.cos(a), r_ * math.sin(a), h))
    F = [(5 * i + k, 5 * ((i + 1) % n) + k, 5 * ((i + 1) % n) + k + 1, 5 * i + k + 1) for i in range(n) for k in range(4)]
    poe("morros", malha("morros", V, F, [m], smooth=True), Matrix())


def ceu():
    w = bpy.data.worlds.new("ceu"); scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    env = N.new("ShaderNodeTexEnvironment"); env.image = image(f"{BIB}/hdri/{OPTS.get('hdri', 'kloofendal_48d_partly_cloudy_puresky')}_4k.hdr")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, float(OPTS.get("skyrot", 81)) * DEG)
    L.new(N.new("ShaderNodeTexCoord").outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    N["Background"].inputs["Strength"].default_value = float(OPTS.get("sky", 1.0)); L.new(env.outputs["Color"], N["Background"].inputs["Color"])
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 2048


# ================================================================ peças das outras áreas (fotos 0586, 0588, 0591, 0592)
def greenhouse():
    """Horta como na foto 0592: lona em arco só em cima, laterais com tela de sombra, saia de lona, canteiros suspensos de madeira."""
    x0, z0, x1, z1 = D["GREENHOUSE"]["r"]; cz = (z0 + z1) / 2; y = ground((x0 + x1) / 2, cz); hd = (z1 - z0) / 2 - .1
    yb, topo = 1.75, 3.55
    tela, N, L, b = K.new_mat("tela_sombra")
    K.inp(b, "Base Color", (*lin("#16181a"), 1)); K.inp(b, "Roughness", .9)
    tp = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .42
    L.new(b.outputs[0], mx.inputs[1]); L.new(tp.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    K.box("terra_horta", x0 - .9, x1 + 1.1, -z1 - .9, -z0 + .7, y - .3, y + .035, K.textured("terra_horta", T("red_laterite_soil_stones"), 2, tint=lin("#ffe6d0"), value=1.0, sat=.75), bevel=.03)
    arco = lambda t: (cz + hd * math.cos(math.pi * t), yb + (topo - yb) * math.sin(math.pi * t) ** .8)
    def lona(xa, xb, mat, name, amp=.05):
        nx, nt = int((xb - xa) / .16), 40; V = []
        for i in range(nx + 1):
            x = xa + (xb - xa) * i / nx; barr = amp * (1 - abs(math.cos(math.pi * (x - x0) / 2.4)))
            for j in range(nt + 1):
                z, h = arco(j / nt)
                h += -barr * math.sin(math.pi * j / nt) + .025 * noise.noise(Vector((x * 2.2, j * .25, 1)))
                if j in (0, nt):
                    h -= .12 + .16 * abs(noise.noise(Vector((x * 1.3, j, 4))))
                V.append((x, -z, y + h))
        F = [(i * (nt + 1) + j, i * (nt + 1) + j + 1, (i + 1) * (nt + 1) + j + 1, (i + 1) * (nt + 1) + j) for i in range(nx) for j in range(nt)]
        poe(name, malha(name, V, F, [mat], smooth=True), Matrix())
    fim = x0 + (x1 - x0) * .84
    lona(x0, fim, M["plastic"], "lona_horta"); lona(fim, x1 - .9, tela, "tela_teto", .02)
    ferro = K.principled("arco_ferro", lin("#8d8f8c"), rough=.5, metal=.5); madeira = M["wood"]
    for i in range(12):
        x = x0 + (x1 - x0) * i / 11
        P = [(x, -arco(j / 16)[0], y + arco(j / 16)[1] + .015) for j in range(17)]
        tubo([(x, -(cz + hd), y)] + P + [(x, -(cz - hd), y)], .024, ferro)
        for sg in (-1, 1):
            K.box("esteio_horta", x - .05, x + .05, -(cz + sg * hd) - .05, -(cz + sg * hd) + .05, y, y + yb, madeira, bevel=.006)
    branca = M["plastic"]
    for sg in (-1, 1):
        z = cz + sg * (hd + .02)
        poe("tela", malha("tela", [(x0, -z, y + .5), (x1, -z, y + .5), (x1, -z, y + yb), (x0, -z, y + yb)], [(0, 1, 2, 3)], [tela]), Matrix())
        nx = 150; V = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; h = .52 + .12 * noise.noise(Vector((x * .8, sg, 2)))
            V += [(x, -z - sg * (.05 + .03 * math.sin(x * 9)), y + .02), (x, -z - sg * (.03 + .03 * math.sin(x * 7)), y + h)]
        poe("saia", malha("saia", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(nx)], [branca], smooth=True), Matrix())
    for x in (x0, x1):   # fundo em arco, branco
        pts = [arco(j / 24) for j in range(25)]
        V = [(x, -z, y + h) for z, h in pts] + [(x, -(cz - hd), y), (x, -(cz + hd), y)]
        poe("ponta", malha("ponta", V, [tuple(range(len(V)))], [branca if x == x1 else tela]), Matrix())
    terra_ = K.textured("terra_horta2", T("red_laterite_soil_stones"), 1, tint=lin("#a07a60"), value=.6)
    n = 13; w = (x1 - x0 - 2) / n
    for i in range(n):
        for zc in (cz - 2.3, cz + 2.3):
            a = x0 + 1 + i * w + .25; b_ = a + w - .55
            K.box("canteiro_susp", a, b_, -zc - 1.35, -zc + 1.35, y + .62, y + .9, K.textured("madeira_canteiro", T("wood_planks"), 1.4, tint=lin("#d9a27c")), bevel=.01)
            K.box("terra_susp", a + .04, b_ - .04, -zc - 1.31, -zc + 1.31, y + .85, y + .915, terra_, bevel=0)
            for px in (a + .1, b_ - .1):
                for pz in (-1.2, 1.2):
                    K.box("pe", px - .04, px + .04, -zc + pz - .04, -zc + pz + .04, y, y + .62, madeira, bevel=0)
            if (i * 7 + int(zc)) % 4:
                for _ in range(26):
                    K.place_variant("celandine_01" if i % 2 else "dandelion_01", rnd(a + .12, b_ - .12), -zc + rnd(-1.2, 1.2), y + .9, rnd(0, 360), height=rnd(.16, .3), hook=viva)


def touceira(x, z, n=11, h=2.6):
    """Areca: várias hastes finas saindo do mesmo pé, com folhas arqueadas (fotos 0588 e 0591)."""
    fm = bpy.data.materials["folha_coco"] if "folha_coco" in bpy.data.materials else mat_folha("folha_coco", (1, 1, 1), trans=.34, rough=.36, amp=.3, hue=.02)
    fr = [fronde(60 + i, m=fm) for i in range(3)] + [fronde(80, True, fm)]
    tr = K.principled("haste_areca", lin("#8f8b4a"), rough=.6)
    y = ground(x, z)
    for k in range(n):
        a = k * 2.4; r = .5 * math.sqrt(k / n); bx, by = x + r * math.cos(a), -z + r * math.sin(a); hh = h * rnd(.35, .95)
        tx, ty = bx + math.cos(a) * hh * .22, by + math.sin(a) * hh * .22
        tubo([(bx, by, y), ((bx + tx) / 2 - .03, (by + ty) / 2, y + hh * .55), (tx, ty, y + hh)], .035, tr)
        for j in range(7):
            poe("fronde", fr[3] if j == 6 and k % 3 == 0 else random.choice(fr[:3]), Matrix.Translation((tx, ty, y + hh)) @ Matrix.Rotation(a + j * 2.39996, 4, "Z") @ Matrix.Rotation(-.55 + .12 * j, 4, "Y") @ Matrix.Rotation(rnd(-.4, .4), 4, "X") @ Matrix.Scale(rnd(.36, .5), 4))


def pedra_irregular():
    """Pedra goiás cortada em cacos com junta (entrada, foto 0586)."""
    m, N, L, b = K.new_mat("pedra_cacos")
    pos = N.new("ShaderNodeTexCoord").outputs["Object"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0); L.new(pos, mp.inputs["Vector"])
    ve = N.new("ShaderNodeTexVoronoi"); ve.feature = "DISTANCE_TO_EDGE"; ve.inputs["Scale"].default_value = 2.1; L.new(mp.outputs[0], ve.inputs["Vector"])
    vc = N.new("ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value = 2.1; L.new(mp.outputs[0], vc.inputs["Vector"])
    d, r_, nn = K.tex_maps(N, L, T("sandstone_cracks"), 1.6, pos, box=False)
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = .5; hs.inputs["Value"].default_value = .95; L.new(d, hs.inputs["Color"])
    sp = N.new("ShaderNodeSeparateColor"); L.new(vc.outputs["Color"], sp.inputs[0])
    c = K.mix_rgb(N, L, 1, hs.outputs["Color"], K.ramp(N, L, sp.outputs[0], [(0, (.62, .55, .5)), (.5, (.85, .78, .7)), (1, (1, .93, .84))]), "MULTIPLY")
    man = K.noise_tex(N, L, pos, .7, 7, .65)
    c = K.mix_rgb(N, L, 1, c, K.ramp(N, L, man, [(.35, (.6, .54, .48)), (.6, (1, 1, 1))]), "MULTIPLY")
    j = K.ramp(N, L, ve.outputs["Distance"], [(.006, (0, 0, 0)), (.02, (1, 1, 1))])
    L.new(K.mix_rgb(N, L, j, (*lin("#57483b"), 1), c), b.inputs["Base Color"]); K.inp(b, "Roughness", .8)
    bw = N.new("ShaderNodeRGBToBW"); L.new(j, bw.inputs[0]); K.bump_into(N, L, b, K.math_node(N, L, "ADD", bw.outputs[0], K.math_node(N, L, "MULTIPLY", K.noise_tex(N, L, pos, 9, 6, .6), .5)), .8, .012)
    return m


def tabuas_deitadas(nome, c0, c1, h=.13, suja=.5):
    m, N, L, b = K.new_mat(nome)
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]; sp = N.new("ShaderNodeSeparateXYZ"); L.new(pos, sp.inputs[0])
    u = K.math_node(N, L, "MULTIPLY", sp.outputs["Z"], 1 / h); f = K.math_node(N, L, "FRACT", u, 0); i_ = K.math_node(N, L, "FLOOR", u, 0)
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"; L.new(i_, wn.inputs["W"])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 1.2, 34); L.new(pos, mp.inputs["Vector"])
    veio = K.noise_tex(N, L, mp.outputs[0], 1.0, 6, .6); man = K.noise_tex(N, L, pos, .8, 6, .65)
    c = K.mix_rgb(N, L, wn.outputs["Value"], (*c0, 1), (*c1, 1))
    c = K.mix_rgb(N, L, 1, c, K.ramp(N, L, veio, [(.3, (.62, .6, .58)), (.7, (1.2, 1.18, 1.15))]), "MULTIPLY")
    c = K.mix_rgb(N, L, suja, c, K.ramp(N, L, man, [(.35, (.55, .53, .5)), (.65, (1.1, 1.1, 1.1))]), "MULTIPLY")
    j = K.ramp(N, L, f, [(.0, (.25, .22, .2)), (.07, (1, 1, 1))])
    L.new(K.mix_rgb(N, L, 1, c, j, "MULTIPLY"), b.inputs["Base Color"]); K.inp(b, "Roughness", .72)
    return m


LW = lambda g, x, y, z: Matrix.Translation(g.location) @ g.rotation_euler.to_matrix().to_4x4() @ Vector((x, -z, y))
C2 = {}


def casa2(g):
    """Casa 2 pelas fotos 0587 a 0590 e 0601 e pela ortofoto: telhado principal de 10,5 m com cumeeira em x = 1,4;
    ala da garagem com cumeeira própria; puxadinho sul mais baixo; lonas, caixa-d'água, toldos, cadeiras de vime."""
    C2["g"] = g; PI = .34; E0 = 3.05
    alt = lambda x: E0 + (5.2 - abs(x - 1.4)) * PI                     # telhado principal
    ala = lambda z: E0 + (4.0 - abs(z + 1.9)) * PI
    def agua_(nome, pts, mat=M["tile"], sobe=0, esp=.07):
        q = [(x, y - E0 + sobe, z) for x, y, z in pts]
        return mesh_from_tris(nome, [(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)], mat, g, E0 + .06, esp)
    q4 = lambda f, x0, x1, z0, z1: [(x0, f(x0, z0), z0), (x0, f(x0, z1), z1), (x1, f(x1, z1), z1), (x1, f(x1, z0), z0)]
    A = lambda x, z: alt(x); B_ = lambda x, z: ala(z); S_ = lambda x, z: 3.27 - (z - 6.4) * .2
    for nome, f, cx in (("telhado_c2o", A, (-3.8, 1.4, -9.45, 6.5)), ("telhado_c2l", A, (1.4, 6.7, -4.35, 6.5)), ("telhado_c2s", A, (1.4, 3.75, -9.45, -4.35)),
                        ("telhado_c2n", B_, (3.4, 11.5, -5.9, -1.9)), ("telhado_c2g", B_, (2.7, 11.5, -1.9, 2.1)), ("telhado_c2p", S_, (-3.6, 2.8, 6.4, 9.75))):
        agua_(nome, q4(f, *cx)); agua_("forro", q4(f, *cx), M["soffit"], -.12, 0)
    # lonas azuis: suíte (as duas águas) e puxadinho
    for f, cx in ((A, (-3.2, 1.4, -8.65, -4.55)), (A, (1.4, 3.5, -8.65, -4.7)), (S_, (-2.75, 2.35, 6.6, 9.7))):
        agua_("lona", q4(f, *cx), M["tarp"], .13, .02)
    # paredes de fechamento até o telhado
    br, md = M["white"], M["woodwall"]
    def fecha(pts, mat, eixo):
        agua_("oitao", pts, mat, -.06, .12)
    fecha([(-3.35, E0, -9), (3.35, E0, -9), (3.35, alt(3.35), -9), (1.4, alt(1.4), -9), (-3.35, alt(-3.35), -9)], br, "z")
    fecha([(3.35, E0, -9), (3.35, E0, -2.5), (3.35, alt(3.35), -2.5), (3.35, alt(3.35), -9)], br, "x")
    fecha([(-3.35, E0, 5.85), (6.6, E0, 5.85), (6.3, alt(6.3), 5.85), (1.4, alt(1.4), 5.85), (-3.35, alt(-3.35), 5.85)], md, "z")
    fecha([(6.95, E0, -5.4), (6.95, E0, 1.7), (6.95, ala(1.7), 1.7), (6.95, ala(-1.9), -1.9), (6.95, ala(-5.4), -5.4)], br, "x")
    fecha([(3.35, E0, -4.55), (6.95, E0, -4.55), (6.95, ala(-4.55), -4.55), (3.35, ala(-4.55), -4.55)], md, "z")
    # testeiras brancas nas pontas e beirais
    v = lambda x, y, z: LW(g, x, y, z)
    def viga(nome, a, b, w, h, m): K.beam(nome, v(*a), v(*b), w, h, m, bevel=.004)
    for a, b in (((-3.85, alt(-3.8) - .06, 6.55), (1.4, alt(1.4) - .06, 6.55)), ((1.4, alt(1.4) - .06, 6.55), (6.75, alt(6.7) - .06, 6.55)), ((-3.85, alt(-3.8) - .06, -9.5), (1.4, alt(1.4) - .06, -9.5)),
                 ((1.4, alt(1.4) - .06, -9.5), (3.8, alt(3.75) - .06, -9.5)), ((3.8, alt(3.75) - .06, -9.5), (3.8, alt(3.75) - .06, -4.3)), ((-3.85, alt(-3.8) - .08, -9.5), (-3.85, alt(-3.8) - .08, 6.55)), ((-3.65, S_(0, 9.75) - .04, 9.8), (2.85, S_(0, 9.75) - .04, 9.8))):
        viga("testeira", a, b, .035, .14, M["frame"])
    # tesoura de madeira aberta na ponta da garagem (foto 0601) e pilares brancos
    for a, b in (((11.3, E0 - .05, -5.7), (11.3, E0 - .05, 1.9)), ((11.3, E0 - .02, -5.8), (11.3, ala(-1.9) - .12, -1.9)), ((11.3, E0 - .02, 2.0), (11.3, ala(-1.9) - .12, -1.9)), ((11.3, E0, -1.9), (11.3, ala(-1.9) - .1, -1.9)), ((7, E0 - .05, 1.85), (11.3, E0 - .05, 1.85)), ((7, E0 - .05, -5.6), (11.3, E0 - .05, -5.6))):
        viga("viga_c2", a, b, .09, .16, M["post"])
    for x, z in ((11.15, -5.45), (11.15, 1.75), (11.15, -1.9)):
        lbox(g, "pilar_c2", .26, 3.0, .26, br, x, 1.5, z)
    # cortina plástica do norte, esticada para fora embaixo; tela no sul
    pl = K.principled("cortina_clara", lin("#c9c6bf"), rough=.45); q = []
    for i in range(25):
        x = 6.3 + 4.7 * i / 24; d = .05 * math.sin(i * 1.3); q.append(((x, 2.75, -5.75 + d), (x + .1, .1, -6.5 + d * 1.6)))
    poe("cortina_n", malha("cortina_n", [tuple(v(*p_)) for a in q for p_ in a], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(24)], [pl], smooth=True), Matrix())
    # telheiro de sombrite sobre esteios roliços
    tor = K.textured("tora_c2", T("palm_tree_bark"), .8, value=.9, sat=.5)
    for x in (12.0, 13.8):
        for z in (-4.8, -1.8, 1.1): K.tube("tora", v(x, -.1, z), v(x, 2.55 - (x - 12) * .1, z), .08, tor, 12)
    agua_("sombrite", [(11.4, 2.75, -5), (11.4, 2.75, 1.3), (14.0, 2.45, 1.3), (14.0, 2.45, -5)], M["shade"], -.06, .015)
    # calçada de cimento velho em volta, faixa caiada no pé da madeira e sarrafos verticais
    ci = detail("cimento_velho", "gravel_concrete", lin("#7f756a"), .6); cal = detail("cal_velha", "clay_plaster", lin("#cfcac0"), .5, .5, .9); sar = K.principled("sarrafo_c2", lin("#3a3029"), rough=.7)
    for x, z, w, d in ((-4.05, .2, 1.4, 20.2), (-.6, 9.75, 7.0, 1.3), (0, -9.6, 7.6, 1.0), (4.2, -7.0, 1.6, 5.0)): lbox(g, "calcada", w, .3, d, ci, x, -.05, z, bevel=.02)
    lbox(g, "faixa_cal", .03, .3, 10.95, cal, -3.46, .2, -3.52, bevel=0); lbox(g, "faixa_cal", 4.2, .32, .03, cal, 4.7, .2, 5.96, bevel=0)
    for z in (-8.95, -7.65, -5.85, -4.4, -2.9, -1.0, .0 + 1.9): lbox(g, "sarrafo", .035, 2.75, .07, sar, -3.455, 1.55, z, bevel=0)
    for x in (2.0, 3.3, 5.35, 6.85): lbox(g, "sarrafo", .07, 2.9, .035, sar, x, 1.6, 5.955, bevel=0)
    for x in (-2.2, -1.35, .7, 1.6): lbox(g, "sarrafo", .07, 2.4, .035, sar, x, 1.35, 9.105, bevel=0)
    # toldos de lona dos escritórios
    lo = K.textured("toldo_lona", "hessian_230", .5, sat=.3, value=1.3, tint=lin("#b9b2a6"), normal=.2) if "hessian_230" in K.ASSETS else K.principled("toldo_lona", lin("#9c968b"), rough=.9)
    for x0, x1, z, y in ((3.35, 5.3, 5.95, 2.55), (-1.3, .65, 9.1, 2.4)):
        P_ = [(x0, y, z), (x1, y, z), (x1, y - .25, z + .5), (x0, y - .25, z + .5), (x1, y - 1.15, z + .72), (x0, y - 1.15, z + .72)]
        poe("toldo_c2", malha("toldo_c2", [tuple(v(*p_)) for p_ in P_], [(0, 3, 2, 1), (3, 5, 4, 2), (0, 5, 3), (1, 2, 4)], [lo]), Matrix())
    # caixa-d'água branca no telhado
    bx, bz = -3.05, 1.55; by = alt(bx) + .1; tq = K.principled("caixa_branca", lin("#e9e8e3"), rough=.45)
    for sx in (-.24, .24):
        for sz in (-.24, .24): K.tube("pe_caixa", v(bx + sx, by - .05, bz + sz), v(bx + sx * .8, by + .5, bz + sz * .8), .018, tq, 8)
    c_ = v(bx, by, bz); K.cyl("caixa_c2", c_.x, c_.y, .3, c_.z + .48, c_.z + 1.05, tq, verts=28, r2=.32); K.cyl("caixa_c2", c_.x, c_.y, .33, c_.z + 1.05, c_.z + 1.1, tq, verts=28)
    # cadeiras de vime e mesinha branca da varanda
    vi = K.principled("vime", lin("#a48a5f"), rough=.8)
    for x, z, a in ((-2.75, 3.0, .3), (-2.7, 4.0, -.2), (-2.8, 7.6, .2)):
        ca = Matrix.Translation(v(x, .2, z)) @ Matrix.Rotation(-19.3 * DEG + math.pi + a, 4, "Z"); w3 = lambda p_: ca @ Vector(p_)
        arco = [(-.05, .3 * math.cos(k * math.pi / 8), .42 + .62 * math.sin(k * math.pi / 8)) for k in range(9)]
        tubo([w3(p_) for p_ in arco], .018, vi)
        for k in range(1, 8): tubo([w3((0.02, 0, .42)), w3((-.02, arco[k][1] * .55, (.42 + arco[k][2]) / 2)), w3(arco[k])], .007, vi)
        q_ = w3((.2, 0, 0)); K.cyl("vime", q_.x, q_.y, .27, q_.z + .38, q_.z + .44, vi, verts=20); K.cyl("vime", q_.x, q_.y, .2, q_.z, q_.z + .38, vi, verts=14, r2=.12)
    p_ = v(-2.75, .2, 2.35); bm_ = K.principled("mesa_branca", lin("#eceae4"), rough=.4)
    K.cyl("mesa_c2", p_.x, p_.y, .33, p_.z + .68, p_.z + .72, bm_, verts=28); K.cyl("mesa_c2", p_.x, p_.y, .03, p_.z, p_.z + .68, bm_, verts=10); K.cyl("mesa_c2", p_.x, p_.y, .24, p_.z, p_.z + .03, bm_, verts=16)


def churrasqueira():
    """Churrasqueira pelas fotos 0593 e 0594: bloco cinza a leste, meia parede ao norte, telha laranja ondulada, chaminé a noroeste e sombrite ao sul."""
    x0, z0, x1, z1 = -14.6, -36.0, -9.2, -31.4
    for o in list(bpy.data.objects):
        c = o.matrix_world.translation + (sum((Vector(b) for b in o.bound_box), Vector()) / 8 if o.type == "MESH" else Vector())
        if o.type == "MESH" and -15.6 < c.x < -8.3 and 26.4 < c.y < 37 and not o.name.startswith(("terreno", "entorno")): bpy.data.objects.remove(o)
    y = ground(-12, -33.6); ci = detail("bloco_cinza", "gravel_concrete", lin("#b9b6ae"), .5, .6, .9); tor = K.textured("tora_c2", T("palm_tree_bark"), .8, value=.9, sat=.5) if "tora_c2" not in bpy.data.materials else bpy.data.materials["tora_c2"]
    B = lambda n, a, b, c, d, e, f, m, bv=.008: K.box(n, a, b, -d, -c, y + e, y + f, m, bevel=bv)
    B("piso", x0 - .2, x1 + .3, z0 - .1, z1 + .2, -.3, .08, ci)
    for a, b, c, d in ((x1 - 1.6, x1, z0, z0 + .14), (x1 - .14, x1, z0, z0 + 2.4), (x1 - 1.6, x1 - 1.46, z0, z0 + 2.4), (x1 - .6, x1, z0 + 2.26, z0 + 2.4), (x1 - 1.6, x1 - 1.35, z0 + 2.26, z0 + 2.4)): B("bloco_churr", a, b, c, d, 0, 2.45, ci)
    B("janelinha", x1 - 1.05, x1 - .55, z0 - .03, z0 + .02, 1.45, 1.95, M["frame"]); B("vidro_churr", x1 - 1.0, x1 - .6, z0 - .035, z0 + .0, 1.5, 1.9, bpy.data.materials["vidro_escuro"], 0)
    B("bloco_churr", x0 + .5, x1 - 1.6, z0, z0 + .14, 0, 1.05, ci); B("tampo_churr", x0 + .45, x1 - 1.6, z0 - .06, z0 + .6, 1.05, 1.1, M["stone"])
    B("chamine", x0 - .62, x0 - .1, z0 + .35, z0 + .87, 0, 3.7, M["brickface"]); B("chamine", x0 - .68, x0 - .04, z0 + .29, z0 + .93, 3.7, 3.8, ci)
    for x, z in ((x0 + .15, z1), (x1 - .15, z1), (x0 + .15, z0 + .15), ((x0 + x1) / 2, z1)): K.tube("esteio_ferro", (x, -z, y), (x, -z, y + 2.5), .045, M["lattice"], 12)
    g = group((x0 + x1) / 2, (z0 + z1) / 2, 0, y)
    mesh_from_tris("telhado_churrasqueira", roof_tris("shed", x1 - x0 + .5, z1 - z0 + .4, "x", .07)[0], M["orange"], g, 2.48, .05)
    for x in (x0 - .1, (x0 + x1) / 2, x1 - .4):
        K.tube("tora", (x, 27.6, y - .1), (x, 27.6, y + 2.25), .07, tor, 12)
    mesh_from_tris("sombrite", [((x0, 2.45, -31.3), (x1 - .2, 2.45, -31.3), (x1 - .2, 2.2, -27.4)), ((x0, 2.45, -31.3), (x1 - .2, 2.2, -27.4), (x0, 2.2, -27.4))], M["shade"], group(0, 0, 0, y), 0, .015)
    me_ = K.principled("mesa_churr", lin("#3b332d"), rough=.5)
    K.cyl("mesa_churr", -12.6, 33.2, .6, y + .76, y + .8, me_, verts=28); K.cyl("mesa_churr", -12.6, 33.2, .05, y, y + .76, me_, verts=10)
    for k in range(5):
        a = k * 1.257; x, z = -12.6 + 1.0 * math.cos(a), 33.2 + 1.0 * math.sin(a); K.obox("cadeira_churr", (x, z, y + .5), (.42, .42, .04), (0, 0, a), me_); K.obox("cadeira_churr", (x + .2 * math.cos(a), z + .2 * math.sin(a), y + .78), (.03, .42, .5), (0, 0, a), me_)
        for s1 in (-.18, .18):
            for s2 in (-.18, .18): K.obox("cadeira_churr", (x + s1 * math.cos(a) - s2 * math.sin(a), z + s1 * math.sin(a) + s2 * math.cos(a), y + .29), (.03, .03, .42), (0, 0, a), me_, bevel=0)
    # caminho de pedras soltas até a casa 3 (ortofoto)
    r = random.Random(8); pe = PEDRA_CACOS
    for k in range(26):
        f = k / 25; x, z = -8.6 + 3.6 * f + r.uniform(-.28, .28), -33.4 + 6.0 * f + r.uniform(-.25, .25); n = 6; h = ground(x, z)
        q = [(x + r.uniform(.14, .27) * math.cos(6.283 * i / n), -z + r.uniform(.14, .27) * math.sin(6.283 * i / n)) for i in range(n)]
        poe("lajes_caminho", malha("lajes_caminho", [(a, b, h + .03) for a, b in q] + [(a, b, h - .05) for a, b in q], [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], [pe]), Matrix())


def casa4():
    """Casa 4 pelas fotos 0591, 0595 e 0596 e pela ortofoto: cumeeira norte-sul em x = 20,7; água comprida a leste cobrindo a
    lavanderia aberta (três esteios de ferro) e água curta a oeste sobre a varandinha de mureta baixa."""
    cx, cz = 22.2, -18.75; g = _g(cx, cz, 0); GR["c4"] = g; RX = -1.5; E0 = 3.05
    alt = lambda x: 4.0 - (x - RX) * .175 if x > RX else 4.0 - (RX - x) * .2
    def plano(nome, x0, x1, mat, sobe, esp, z0=-4.05, z1=4.05):
        q = [(x0, alt(x0) + sobe, z0), (x0, alt(x0) + sobe, z1), (x1, alt(x1) + sobe, z1), (x1, alt(x1) + sobe, z0)]
        return mesh_from_tris(nome, [(q[0], q[1], q[2]), (q[0], q[2], q[3])], mat, g, 0, esp)
    plano("telhado_c4o", -6.5, RX, M["fibro"], 0, .05); plano("telhado_c4l", RX, 6.7, M["fibro"], 0, .05)
    plano("forro", -6.4, RX, M["soffit"], -.09, 0, -3.95, 3.95); plano("forro", RX, 6.6, M["soffit"], -.09, 0, -3.95, 3.95)
    w0, w1, d = -4.0, 3.2, 3.35; m = M["mint"]
    lbox(g, "embasamento", w1 - w0 + .1, .9, 2 * d + .1, M["plinth"], (w0 + w1) / 2, -.3, 0)
    lbox(g, "parede", w1 - w0, E0 - .15, 2 * d, m, (w0 + w1) / 2, (E0 + .15) / 2, 0)
    for s in (-1, 1):
        q = [(w0, E0, s * (d - .07)), (w1, E0, s * (d - .07)), (w1, alt(w1) - .06, s * (d - .07)), (RX, alt(RX) - .06, s * (d - .07)), (w0, alt(w0) - .06, s * (d - .07))]
        mesh_from_tris("oitao", [(q[0], q[i], q[i + 1]) for i in range(1, 4)], m, g, 0, .14)
    openings(g, w1 - w0, 2 * d, (w0 + w1) / 2, 0, 3, 0, "wood")
    ci = detail("cimento_velho", "gravel_concrete", lin("#7f756a"), .6) if "cimento_velho" not in bpy.data.materials else bpy.data.materials["cimento_velho"]
    lbox(g, "calcada", 13.6, .3, 8.4, ci, .1, .02, 0, bevel=.02)
    for z in (-3.7, 0, 3.7): lbox(g, "esteio_ferro", .1, alt(6.3) - .2, .1, M["lattice"], 6.3, (alt(6.3) - .2) / 2 + .1, z, bevel=0)
    for z in (-3.7, 3.7): lbox(g, "esteio_ferro", .1, alt(-6.2) - .2, .1, M["lattice"], -6.2, (alt(-6.2) - .2) / 2 + .1, z, bevel=0)
    # varandinha oeste: mureta baixa e porta
    lbox(g, "mureta_c4", .13, .62, 5.4, m, -6.2, .48, -1.0); lbox(g, "mureta_c4", 2.1, .62, .13, m, -5.1, .48, -3.65)
    lbox(g, "porta", .06, 2.1, .9, M["post"], w0 - .02, 1.22, 2.2, bevel=.01); lbox(g, "porta", .06, 2.1, .9, M["post"], w1 + .02, 1.22, 2.6, bevel=.01)
    # lavanderia (foto 0596): máquina, tanque, balde, varal com roupa
    br = K.principled("eletro_branco", lin("#e8e8e4"), rough=.35); pv = K.principled("balde_escuro", lin("#22302e"), rough=.5)
    lbox(g, "maquina", .6, .95, .62, br, w1 + .45, .66, -2.5, bevel=.03); lbox(g, "maquina_tampa", .5, .03, .5, pv, w1 + .47, 1.15, -2.5, bevel=.01)
    lbox(g, "tanquinho", .55, .85, .7, br, w1 + .42, .6, 1.4, bevel=.03); lbox(g, "tanque", .5, .3, .7, br, w1 + .35, 1.15, -1.25, bevel=.03)
    q_ = LW(g, w1 + .5, .18, -.3, ); K.cyl("balde", q_.x, q_.y, .2, q_.z, q_.z + .5, pv, verts=18, r2=.25)
    cs = [K.principled("roupa_%d" % i, lin(c), rough=.95) for i, c in enumerate(("#dcdad2", "#8f98a6", "#c9b7a0"))]
    K.beam("varal", LW(g, w1 + .6, 2.0, -.9), LW(g, w1 + .6, 2.0, 1.9), .012, .012, br, bevel=0)
    for i in range(6): lbox(g, "roupa", .02, .42 + .1 * (i % 3), .3, cs[i % 3], w1 + .6, 1.77 - .05 * (i % 3), -.6 + i * .42, bevel=0)
    K.beam("cume_c4", LW(g, RX, alt(RX) + .13, -4.1), LW(g, RX, alt(RX) + .13, 4.1), .3, .07, K.principled("cume_ferrugem", lin("#9c6a55"), rough=.9), bevel=.02)
    return g


def folhas_mesh(nome, L, mat):
    """L: lista de tiras [(centro, metade_da_largura)] -> malha única de folhas."""
    V, F = [], []
    for tira in L:
        k = len(V)
        for c, w in tira: V += [tuple(c - w), tuple(c + w)]
        F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(len(tira) - 1)]
    return poe(nome, malha(nome, V, F, [mat], smooth=True), Matrix())


def casa3_frente():
    """Canteiro de espadas com borda caiada na frente oeste e cumeeira remendada (fotos 0591 e 0602)."""
    r = random.Random(31); te = K.textured("terra_canteiro3", T("red_laterite_soil_stones"), 1, tint=lin("#a07a60"), value=.7); cal = K.principled("pedra_caiada", lin("#d8d5cc"), rough=.9)
    ye = K.principled("folha_espada", lin("#4d6b3a"), rough=.55); L = []
    z = -27.0
    while z < -17.6:
        y = ground(-8.9, z); s = r.uniform(.3, .55); K.obox("pedra_caiada", (-8.95 + r.uniform(-.05, .05), -z - s / 2, y + .06), (.22, s, .22), (0, r.uniform(-.1, .1), r.uniform(-.15, .15)), cal, bevel=.05); z += s + .06
    for i in range(3): K.obox("pedra_caiada", (-8.6 + .4 * i, 27.1, ground(-8.6, -27.1) + .06), (.36, .2, .22), (0, 0, r.uniform(-.1, .1)), cal, bevel=.05)
    y = ground(-8.3, -22.4); K.box("terra_canteiro3", -8.9, -7.6, 17.7, 27.1, y - .25, y + .07, te, bevel=.02)
    for _ in range(62):
        x, z, h = r.uniform(-8.7, -7.8), r.uniform(-26.9, -17.9), r.uniform(.35, .85); y = ground(x, z) + .05
        for k in range(6):
            a = r.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-d.y, d.x, 0)) * .035; b = Vector((x, -z, y)) + d * .05; hh = h * r.uniform(.7, 1.1)
            L.append([(b, w), (b + d * .06 * h + Vector((0, 0, hh * .55)), w * 1.1), (b + d * .2 * h + Vector((0, 0, hh)), w * .1)])
    folhas_mesh("espada", L, ye)
    c3 = next(h for h in D["HOUSES"] if h["id"] == "c3"); g = GR["c3"]; tri, rise = roof_tris("gable", 16.5, 15.4, "z", c3["pitch"])[:2]; yc = c3["h"] + .15 + rise + .14
    ve, br = K.principled("cume_ferrugem3", lin("#8d4a3a"), rough=.9), K.principled("cume_branca", lin("#d9d6ce"), rough=.8)
    for a, b, m in ((-7.7, -4.3, ve), (-4.3, .7, br), (.7, 7.7, ve)): K.beam("cume_c3", LW(g, 0, yc, a), LW(g, 0, yc, b), .34, .07, m, bevel=.02)


def caseiro_detalhes():
    """Lona azul rasgada na cumeeira do caseiro (ortofoto e foto 0599), portas do lado do terreiro, frente aberta do depósito e bananeiras."""
    s = next(h for h in D["HOUSES"] if h["id"] == "s5-long"); g = GR["s5-long"]; rise = roof_tris("gable", 27, 12, "x", s["pitch"])[1]; f = lambda c: s["h"] + .15 + rise * (1 - abs(c) / 6) + .15
    for a0, a1, c0, c1, sem in ((-2.9, 6.4, -1.15, 1.5, 3), (-6.9, -3.1, .15, 1.75, 9)):
        nx, nz = int((a1 - a0) / .07), int((c1 - c0) / .07); V, F = [], []
        for i in range(nx + 1):
            for j in range(nz + 1):
                a, c = a0 + (a1 - a0) * i / nx, c0 + (c1 - c0) * j / nz; V.append((a, -c, f(c) + .03 * noise.noise(Vector((a * 2, c * 2, sem)))))
        for i in range(nx):
            for j in range(nz):
                a, c = i / nx, j / nz; e = min(a, 1 - a) * 6, min(c, 1 - c) * 3
                if noise.noise(Vector((a * 14, c * 3.2, sem))) + .5 * noise.noise(Vector((a * 40, c * 9, sem))) < min(.34, -.25 + min(e)): F.append((i * (nz + 1) + j, i * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j))
        o = poe("lona_rasgada", malha("lona_rasgada", V, F, [M["tarp"]], smooth=True), Matrix()); o.parent = g; o.location = (0, 0, 0)
    for x in (-8, -1.5, 5.5): lbox(g, "porta", .9, 2.1, .06, M["post"], x, 1.2, -5.57, bevel=.01)
    # depósito: metade da frente aberta e escura (fotos 0599 e 0600)
    y = ground(51, 68); es = K.principled("vao_escuro", lin("#17130f"), rough=1)
    K.box("vao_dep", 47.9, 47.98, -68.6, -67.0, y + .5, y + 2.2, es, bevel=0)
    # bananeiras
    r = random.Random(5); fo = K.principled("folha_banana", lin("#5f8a3a"), rough=.5); ca = K.principled("casca_banana", lin("#8a8258"), rough=.85); L = []
    for x, z in ((59.4, 35.6), (61.2, 34.6), (63, 36), (64.6, 34.8), (75.9, 32.3), (77.2, 34), (76.2, 36.6), (77.5, 38.6), (75.6, 40.2), (77.4, 42.4), (75.8, 44), (77.3, 29.8)):
        y = ground(x, z); h = r.uniform(1.7, 2.8); K.tube("tronco_banana", (x, -z, y - .1), (x + r.uniform(-.2, .2), -z + r.uniform(-.2, .2), y + h), .12, ca, 10)
        for k in range(9):
            a = k * 2.4 + r.uniform(-.3, .3); d = Vector((math.cos(a), math.sin(a), 0)); lado = Vector((-d.y, d.x, 0)); C = r.uniform(1.7, 2.5); an = r.uniform(.75, 1.35); p_ = Vector((x, -z, y + h - .1)); tira = []
            for i in range(11):
                u = i / 10; w = .02 if i < 2 else .33 * math.sin(math.pi * min(1, .12 + .88 * u)) ** .6 + .01
                tira.append((p_.copy(), lado * w + Vector((0, 0, .06 * math.sin(i * 2.1 + k))) * (i > 1))); p_ += (d * math.cos(an) + Vector((0, 0, math.sin(an)))) * C / 10; an -= .19 + .05 * u
            L.append(tira)
    folhas_mesh("bananeira", L, fo)


def detalhes_finais():
    """Toras claras e gastas (foto 0594), escada e cintas da caixa-d'água, plataforma e escada do cata-vento, capa e mão-francesa do portão 2."""
    tor = bpy.data.materials.get("tora_c2") or K.textured("tora_c2", T("palm_tree_bark"), .8, value=.9, sat=.5)
    for o in bpy.data.objects:
        if o.name.split(".")[0] == "tronco" and o.type == "MESH": o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(tor)
    fe, tr = M["iron"], M["lattice"]
    def escada(x, z, y0, y1, dx, dz, mat, larg=.36):
        n = max(2, int((y1 - y0) / .32)); L = lambda s, h: (x + dz * s * larg / 2 + dx * 0, -(z - dx * s * larg / 2), h)
        for s in (-1, 1): K.tube("escada", L(s, y0), L(s, y1), .02, mat, 8)
        for i in range(1, n): h = y0 + (y1 - y0) * i / n; K.tube("escada", L(-1, h), L(1, h), .013, mat, 6)
    x, z = D["WATER_TOWER"]["c"]; y = ground(x, z)
    for h in (1.2, 2.6, 4.0): K.cyl("cinta", x, -z, .575, y + h, y + h + .07, fe, bevel=.005)
    K.cyl("cinta", x, -z, 1.15, y + 5.08, y + 5.2, fe, bevel=.01); escada(x, z + .68, y, y + 5.2, 0, 1, fe); K.tube("cano", (x + .62, -z, y), (x + .62, -z, y + 5.6), .035, M["tank"], 10)
    K.box("sapata", x - .8, x + .8, -z - .8, -z + .8, y - .2, y + .12, M["concrete"], bevel=.02)
    x, z = D["WINDMILL"]["c"]; y = ground(x, z); h = D["WINDMILL"]["h"]
    K.box("plataforma", x - .62, x + .62, -z - .62, -z + .62, y + h - 1.5, y + h - 1.44, M["plank"], bevel=.005); K.tube("eixo", (x, -z, y + h - 1.5), (x, -z, y + h + .25), .05, tr, 10)
    for k in range(6):      # contraventamento em X nas quatro faces
        t0, t1 = k / 6.5, (k + 1) / 6.5; s0, s1 = 1.7 - 1.45 * t0, 1.7 - 1.45 * t1; Q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            a, b = Q[i], Q[(i + 1) % 4]; K.tube("travessa", (x + a[0] * s0, -z - a[1] * s0, y + h * t0), (x + b[0] * s1, -z - b[1] * s1, y + h * t1), .014, tr, 5); K.tube("travessa", (x + b[0] * s0, -z - b[1] * s0, y + h * t0), (x + a[0] * s1, -z - a[1] * s1, y + h * t1), .014, tr, 5)
    for sx in (-1, 1):
        for sz in (-1, 1): K.box("sapata", x + sx * 1.7 - .22, x + sx * 1.7 + .22, -z - sz * 1.7 - .22, -z - sz * 1.7 + .22, y - .2, y + .14, M["concrete"], bevel=.015)
    gx, gz = D["GATE2"]["c"]; y = ground(gx, gz); hw, hh = D["GATE2"]["width"] / 2, D["GATE2"]["height"]
    for s in (-1, 1):
        px = gx + s * (hw + .2); K.box("capa_pilar", px - .26, px + .26, -gz - .26, -gz + .26, y + hh + .2, y + hh + .3, M["concrete"], bevel=.02)
        for q in (.6, hh / 2, hh - .5): K.box("dobradica", px - .2 if s > 0 else px + .1, px - .1 if s > 0 else px + .2, -gz - .07, -gz + .07, y + q, y + q + .16, fe, bevel=.01)
        a, b = gx + s * (hw - .1), gx + s * .12; K.tube("mao_francesa", (a, -gz - .05, y + .3), (b, -gz - .05, y + hh / 2), .022, M["green"], 8)
    K.box("soleira", gx - hw - .3, gx + hw + .3, -gz - .3, -gz + .3, y - .2, y + .05, M["concrete"], bevel=.02); K.box("trinco", gx - .12, gx + .12, -gz + .03, -gz + .09, y + 1.05, y + 1.25, fe, bevel=.01)


def casa2_cumes():
    g = C2["g"]; b_ = bpy.data.materials["t_barro"]; v = lambda *p: LW(g, *p)
    for a, b in (((1.4, 4.97, -9.45), (1.4, 4.97, 6.5)), ((2.75, 4.56, -1.9), (11.5, 4.56, -1.9))):
        a, b = v(*a), v(*b); n = int((b - a).length / .38)
        for k in range(n): K.tube("cume_c2", a.lerp(b, k / n) + Vector((0, 0, .015)), a.lerp(b, (k + 1.08) / n), .105, b_, 14)
    muro = detail("muro_quintal", "gravel_concrete", lin("#b3a894"), .55)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is None and o.name.startswith("muro") and o.data.materials and o.data.materials[0] == M["concrete"]: o.data.materials[0] = muro


def casa2_janelas(g):
    """Janelas da madeira: moldura branca e folhas de veneziana marrom (foto 0588)."""
    ven = K.principled("veneziana_c2", lin("#46382d"), rough=.6)
    for z0, z1 in ((-7.5, -6.0), (-.6, 1.25)):
        for a, b, c, d in ((z0, z1, 1.0, 1.08), (z0, z1, 2.05, 2.13), (z0, z0 + .08, 1.0, 2.13), (z1 - .08, z1, 1.0, 2.13)): lbox(g, "moldura_c2", .07, d - c, b - a, M["frame"], -3.47, .15 + (c + d) / 2, (a + b) / 2)
        n = 4; w = (z1 - z0 - .16) / n
        for k in range(n):
            zc = z0 + .08 + (k + .5) * w; lbox(g, "folha_c2", .03, .97, w - .012, ven, -3.455, 1.71, zc)
            for q in range(9): lbox(g, "palheta_c2", .02, .06, w - .1, ven, -3.478, 1.33 + q * .095, zc, bevel=0)


# ================================================================ montagem
import time
_t0 = time.time()


def tempo(n):
    print("TEMPO", n, round(time.time() - _t0, 1), flush=True)


agua()
PEDRA_CACOS = pedra_irregular()
GR = {}
_b, _g, _p = building, group, pool


TAB = {"c1": tabuas_deitadas("tabua_c1", lin("#7a3b28"), lin("#935037"), .14, .45), "c2": tabuas_deitadas("tabua_c2", lin("#5d4d40"), lin("#75614f"), .14, .4)}
PISO_VAR = detail("piso_varanda", "concrete_tiles", lin("#a87c62"), .4)


def building(h):
    if h["id"] == "c4": return casa4()
    guarda = M["woodwall"], M["redfloor"], M["stone"]; pav = M["paving"]
    if h["id"] in ("c3", "s5-long", "c34-laundry"): M["paving"] = TERRA_CIM
    if h["id"][:2] in TAB: M["woodwall"] = TAB[h["id"][:2]]
    if h["id"].startswith("c1"): M["stone"] = PEDRA_CACOS
    if h["id"] == "c2-a":
        M["redfloor"] = PISO_VAR; h = json.loads(json.dumps(h)); P = h["plan"]; h["patches"] = []
        P["walls"][0]["ops"] = [o for o in P["walls"][0]["ops"] if o["a0"] != -3.7]      # na foto 0588 só há duas janelas neste lado
        for w in P["walls"]:
            w["ops"] = [o for o in w.get("ops", []) if o["a0"] != -9.25]      # só há um ar-condicionado, na ponta norte (foto 0587)
            for o in w.get("ops", []): o.pop("aw", None)
        P["posts"] = [q for q in P["posts"] if q[0] < 5]; P["curtains"] = [c for c in P["curtains"] if c["m"] != "plastic"]
    g = _b(h); GR[h["id"]] = g
    if h["id"] in ("c2-a", "c2-b", "c2-c"):
        for o in list(g.children):
            if h["id"] != "c2-a" or o.name.startswith(("telhado", "forro", "oitao", "lona", "testeira", "cumeeira", "espigao", "rufo", "calha")): bpy.data.objects.remove(o)
        if h["id"] == "c2-a":
            for o in g.children:            # puxadinho sul é mais baixo: paredes e esteios param embaixo do telhado dele
                if o.type == "MESH" and -o.location.y > 6.6:
                    for v_ in o.data.vertices:
                        if v_.co.z + o.location.z > 2.62: v_.co.z = 2.62 - o.location.z
            casa2(g); casa2_janelas(g)
    M["woodwall"], M["redfloor"], M["stone"] = guarda; M["paving"] = pav
    if h["id"].startswith("c1-"):
        g.location.z = PISO_CASA
    return g


def group(cx, cz, rot, y=None):
    g = _g(cx, cz, rot, y)
    if y is None and (-52 < cx < -44 and -70 < cz < -60):   # garagem da casa 1, no patamar
        g.location.z = PISO_CASA
    return g


pool = lambda: None
_gt = gates


def gates():
    global M
    ped = M['stone']; M['stone'] = pedra_irregular(); _gt(); M['stone'] = ped
    pl = next(o for o in bpy.data.objects if o.name.split(".")[0] == "placa").parent     # placa entre o meio-fio e a cerca, à direita (foto 0586)
    pl.location = W(-117.9, .15)
    # casa 3: janela no oitão sul (foto 0591)
    y3 = ground(1, -19.5) + .15; esc = K.principled("caixilho_c3", lin("#1f1c1a"), rough=.4); vi = K.principled("vidro_c3", lin("#0d1214"), rough=.04)
    K.box("vidro_c3", 5.6, 7.2, 12.2, 12.27, y3 + 1.1, y3 + 2.2, vi, bevel=0)
    for a, b, c, d in ((5.55, 5.62, 1.05, 2.25), (6.37, 6.43, 1.05, 2.25), (7.18, 7.25, 1.05, 2.25), (5.55, 7.25, 1.05, 1.12), (5.55, 7.25, 2.18, 2.25), (5.55, 7.25, 1.78, 1.82)):
        K.box("caixilho_c3", a, b, 12.15, 12.3, y3 + c, y3 + d, esc, bevel=.004)
    gx, gz = D["GATE1"]["c"]; y = ground(gx, gz); hw = D["GATE1"]["width"] / 2
    for dx in (-.8, .8):      # quatro pilares de madeira e vigas do telhadinho (foto 0586)
        for sg in (-1, 1):
            K.box("pilar_madeira", gx + dx - .12, gx + dx + .12, -(gz + sg * hw) - .12, -(gz + sg * hw) + .12, y, y + 3.1, M["post"], bevel=.01)
        K.box("viga", gx + dx - .08, gx + dx + .08, -(gz + hw + .5), -(gz - hw - .5), y + 2.85, y + 3.08, M["post"], bevel=.01)


D['GARDEN_WALL'][0] = [-16.24, 14.69]      # o muro do norte começa na ponta da garagem (ortofoto e foto 0601)
D['CARPORTS'] = [c for c in D['CARPORTS'] if c['mat'] != 'shade']      # o sombrite da casa 2 vai com ela
M["orange"] = tmat("telha_laranja", "corrugated_iron", tint=lin("#cf8a5e"), value=1.1)
TERRA_CIM = detail("cimento_terra", "gravel_concrete", lin("#a5866c"), .6)
M["olive"] = detail("reboco_olive", "clay_plaster", lin("#ccd29c"), .18, .5, .9); M["cinzaverde"] = detail("reboco_cinza", "clay_plaster", lin("#949c90"), .18, .5, .9)
for _k in ("olive", "cinzaverde"): sujeira(M[_k], .8)
M["lonacinza"] = K.principled("lona_telhado", lin("#9db0b6"), rough=.55)
for _h in D["HOUSES"]:
    if _h["id"] == "s5-long": _h.pop("base", None); _h.update(patches=[], doors=0, pitch=.32, sideMats={"-x": "cinzaverde", "+x": "white"})
    if _h["id"] == "casinhola-1": _h["roofMat"] = "fibro"
    if _h["id"] == "casinhola-2": _h.update(roofMat="lonacinza", wall="beige", h=1.9)
_nivel = {}
construcoes()
for o in list(bpy.data.objects):      # esteios que não existem nas fotos (0596): beiral leste da casa 3 e sul da casa 4
    if o.name.split(".")[0] == "pilar" and o.parent is None and o.type == "MESH":
        c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
        if 8.5 < c.x < 29.5 and 12 < c.y < 26: bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.startswith("piso") and o.parent is None and o.type == "MESH":
        c = sum((Vector(v) for v in o.bound_box), Vector()) / 8 + o.location
        if -61 < c.x < -34 and 54 < c.y < 73:
            o.location.z += PISO_CASA - .1 - (_g0(c.x, -c.y))
            o.data.materials.clear(); o.data.materials.append(M["stone"])
bpy.context.view_layer.update()
piscina()
CHURR = 1
tempo("casas"); chao(); tempo("chao"); deck_pedra(); fachada(); churrasqueira(); casa3_frente(); caseiro_detalhes(); detalhes_finais(); bpy.context.view_layer.update(); tempo("deck"); telhados(); tempo("telhas"); M["woodwall"] = TAB["c1"]; casa2_cumes(); lanternim(); canteiro(); moveis(); tempo("moveis")
_t = grid
def grid(name, *a, **k):
    if name == "entorno":
        return _t(name, *a, **k)
_gn, ground = ground, (lambda x, z: _g0(x, z))
terrain()
ground = _gn
bpy.data.objects["entorno"].location.z -= .8
if not OPTS.get("rapido"):
    morros(); vegetacao(); tempo("arvores"); cerca_viva(); tempo("cerca"); grama(); tempo("grama")
palms(); touceira(-32.3, 4.3); touceira(-30.6, 3.3, 7, 2.0); touceira(-5.6, -8.6, 12, 2.7); touceira(-3.9, -7.8, 6, 1.9); ceu()
az, el = float(OPTS.get("solaz", 222)) * DEG, float(OPTS.get("solel", 31)) * DEG
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = float(OPTS.get("sol", 5.5)); sol.angle = .0095; sol.color = lin(OPTS.get("solcor", "#ffe6c4"))
so = bpy.data.objects.new("sol", sol); scene.collection.objects.link(so)
so.rotation_euler = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).to_track_quat("Z", "Y").to_euler()

scene.view_settings.view_transform = "AgX"
scene.view_settings.look = OPTS.get("look", "AgX - Medium High Contrast")
scene.view_settings.exposure = float(OPTS.get("exposure", -.05))
c_ = scene.cycles
c_.max_bounces = 10; c_.diffuse_bounces = 4; c_.glossy_bounces = 4; c_.transmission_bounces = 8; c_.transparent_max_bounces = 32
c_.sample_clamp_indirect = 8; c_.adaptive_threshold = .02; c_.denoiser = "OPENIMAGEDENOISE"; c_.denoising_input_passes = "RGB_ALBEDO_NORMAL"
scene.render.use_persistent_data = True
json.dump(dict([("foto604", CAM)] + [(n, cam_de(v)) for n, v in VISTAS.items()]), open(os.path.join(OUT, "cams.json"), "w"))
if OPTS.get("blend"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "chacara.blend"))
    if OPTS.get("sofoto"):     # as fotos saem depois, por realista_fotos.py
        sys.exit(0)
for nome, cm in CAMS:
    cam = K.camera(nome, tuple(cm["C"]), (0, 0, 0), cm["lens"])
    cam.matrix_world = Matrix.Translation(cm["C"]) @ (Matrix(cm["R"]).transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4()
    cam.data.clip_end = 3000; scene.camera = cam
    scene.render.filepath = os.path.join(OUT, OPTS.get("name", "r") + "_" + nome + ".png")
    bpy.ops.render.render(write_still=True)
    print("PRONTO", scene.render.filepath, flush=True)
