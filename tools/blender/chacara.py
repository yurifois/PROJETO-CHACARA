"""Chácara Fênix em Blender/Cycles: a mesma maquete da web (src/data.js + ortofoto), com árvores 3D reais,
cerca viva de arbustos, materiais PBR e céu HDRI, para stills e o filme de drone.

Uso (Blender 4.2+; usa o kit da skill blueprint e os assets de tools/blender/baixar_assets.py):
  node tools/blender/exportar_cena.mjs E:/Claude/chacara-film/cena.json
  blender -b --factory-startup -P tools/blender/chacara.py -- --stills 0,240,480 --res 1280x720 --samples 32
  blender -b --factory-startup -P tools/blender/chacara.py -- --film --res 1920x1080 --samples 48
Coordenadas: a maquete usa x = direita da foto, z = para baixo, y = cima; aqui X = x, Y = -z, Z = y.
"""
import json
import math
import os
import random
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SKILL = os.path.join(os.path.expanduser("~"), ".claude", "skills", "blueprint", "kit")
os.environ.setdefault("BLUEPRINT_ASSETS", r"E:\Claude\blueprint\polyhaven")
sys.path.insert(0, SKILL)
import bkit as K  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
WORK = os.environ.get("CHACARA_FILM", r"E:\Claude\chacara-film")
OPTS, _ = K.args()
scene = K.setup(OPTS, samples=48, res="1920x1080")
D = json.load(open(os.path.join(WORK, "cena.json"), encoding="utf8"))
GEO = D["site"]["geo"]
OX, OZ, OW, OD = GEO["orthoRect"]
LOT, SLOPE = D["LOT"], D["SLOPE"]
DEG = math.pi / 180
random.seed(20261214)
rnd = random.uniform
FPS, SECONDS = 24, 22


def clamp(x, a, b):
    return min(b, max(a, x))


def slope_y(x, z):
    return SLOPE["top"] + (SLOPE["bottom"] - SLOPE["top"]) * (z - LOT["z0"]) / (LOT["z1"] - LOT["z0"])


def ground(x, z):
    fx = clamp(min(x - OX, OX + OW - x) / 25, 0, 1)
    fz = clamp(min(z - OZ, OZ + OD - z) / 25, 0, 1)
    bump = .22 * math.sin(x * .029 + .6) * math.sin(z * .024 + 1.1) + .09 * math.sin(x * .071 + z * .052)
    return slope_y(x, z) + bump * fx * fz


def W(x, z, y=0.0):
    """Ponto da maquete (x, z, altura acima do chão) em coordenadas do Blender."""
    return Vector((x, -z, ground(x, z) + y))


# ---------------------------------------------------------------- materiais
def tex_size(name, default=2.0):
    d = K.ASSETS.get(name, {})
    dims = d.get("dims_mm") if isinstance(d, dict) else None
    return (dims[0] / 1000) if dims else default


def tmat(name, tex, tint=None, value=1.0, sat=1.0, normal=1.0, rough=(1.0, 0.0), size=None):
    return K.textured(name, tex, size or tex_size(tex), tint=tint, value=value, sat=sat, normal=normal, rough=rough)


def detail(name, tex, color, contrast=.45, normal=.8, rough=.85, size=None):
    """Cor exata do projeto; a textura PBR só entra como variação de brilho, relevo e rugosidade."""
    m, N, L, b = K.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    col, ro, nor = K.tex_maps(N, L, tex, size or tex_size(tex), K.ocoord(N, L, tc))
    bw = N.new("ShaderNodeRGBToBW")
    L.new(col, bw.inputs[0])
    k = K.math_node(N, L, "MULTIPLY_ADD", bw.outputs[0], 2 * contrast, 1 - contrast)
    sc = N.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs[0].default_value = color
    L.new(k, sc.inputs["Scale"])
    L.new(sc.outputs[0], b.inputs["Base Color"])
    K.inp(b, "Roughness", rough)
    if nor is not None:
        nm = N.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal
        L.new(nor, nm.inputs["Color"])
        L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def lin(hexstr):
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c)


M = {
    "tile": tmat("telha", "clay_roof_tiles_02", value=1.0),
    "fadedtile": tmat("telha_desbotada", "clay_roof_tiles_02", tint=lin("#f0dcd0"), sat=.6, value=1.15),
    "rust": tmat("zinco_ferrugem", "corrugated_iron", tint=lin("#8a5a48"), value=.75),
    "fibro": tmat("fibrocimento", "asbestos_sheet"),
    "bluemetal": tmat("zinco_azul", "corrugated_iron", tint=lin("#7fa3c4")),
    "metallight": tmat("zinco_claro", "corrugated_iron", value=1.25, sat=.3),
    "tarp": K.principled("lona_azul", lin("#3a74b0"), rough=.6),
    "wood": tmat("madeira", "brown_planks_03"),
    "plank": tmat("tabuas", "brown_planks_03", value=.9),
    "post": tmat("esteio", "brown_planks_03", value=.7),
    "door": tmat("porta", "brown_planks_03", value=.6),
    "woodwall": tmat("parede_madeira", "brown_planks_03", value=.85),
    "concrete": detail("concreto", "gravel_concrete", lin("#a9a59c")),
    "plinth": detail("embasamento", "gravel_concrete", lin("#8f8a80")),
    "paving": detail("piso", "concrete_tiles", lin("#b8b0a2"), .35),
    "deck": detail("deck_piscina", "concrete_tiles", lin("#e9dcc6"), .3),
    "glass": K.glass("vidro"),
    "frame": K.principled("caixilho", lin("#efece4"), rough=.5),
    "iron": K.principled("ferro", lin("#2b2e30"), rough=.45, metal=.8),
    "green": K.principled("portao_verde", lin("#2f6b3d"), rough=.45, metal=.6),
    "tank": K.principled("caixa_dagua", lin("#eef0ee"), rough=.4),
    "tankBlue": K.principled("tanque_azul", lin("#2f6fb5"), rough=.4),
    "brickChimney": tmat("chamine", "clay_plaster", tint=lin("#b3603c")),
    "lattice": K.principled("trelica", lin("#8f9496"), rough=.4, metal=.85),
    "soffit": K.principled("forro", lin("#d9d3c7"), rough=.9),
}
for key, col in [("white", "#f1eee6"), ("beige", "#e6d6b8"), ("mint", "#d2e6d2"), ("olive", "#a3a57a"), ("brick", "#c47552")]:
    M[key] = detail("reboco_" + key, "clay_plaster", lin(col), .18, .5, .9)
M["none"] = M["white"]
M["brickface"] = tmat("tijolo", "clay_plaster", tint=lin("#c0683f"), value=.95)      # tijolo aparente
M["redfloor"] = detail("piso_ceramico", "square_tiles", lin("#9c4a35"), .3)           # piso de varanda vermelho
M["redsoil"] = K.principled("terra_vermelha", lin("#7d3519"), rough=.95)
M["stone"] = detail("pedra_goias", "concrete_tiles", lin("#c9b08c"), .45)             # pedra goiás
M["veranda"] = K.glass("vidro_varanda")
M["trinco"] = K.principled("inox", lin("#b9bcbe"), rough=.3, metal=1)
M["interior"] = K.principled("interior", lin("#1a1c1d"), rough=1)
M["aluminio"] = K.principled("aluminio_escuro", lin("#2a2623"), rough=.4, metal=.6)
M["cortina"] = K.principled("cortina", lin("#e6dfd0"), rough=.95)
M["granito"] = detail("granito", "gravel_concrete", lin("#8d8781"), .5)
M["shutter"] = tmat("veneziana", "brown_planks_03", value=.55)


def water_mat():
    m, N, L, b = K.new_mat("agua")
    K.inp(b, "Base Color", (*lin("#7fd6e6"), 1))
    K.inp(b, "Roughness", .02)
    K.inp(b, ["Transmission Weight", "Transmission"], 1.0)
    K.inp(b, "IOR", 1.333)
    nz = K.noise_tex(N, L, N.new("ShaderNodeTexCoord").outputs["Object"], 3.0, 3, .5)
    K.bump_into(N, L, b, nz, .12, .02)
    return m


def alpha_mat(name, img_path, tint=(1, 1, 1), rough=.6, translucent=.25):
    m, N, L, b = K.new_mat(name)
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(img_path, check_existing=True)
    col = K.mix_rgb(N, L, 1.0, t.outputs["Color"], (*tint, 1), "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    K.inp(b, "Roughness", rough)
    K.inp(b, ["Subsurface Weight", "Subsurface"], 0.0)
    try:
        K.inp(b, ["Transmission Weight", "Transmission"], 0.0)
        tr = N.new("ShaderNodeBsdfTranslucent")
        L.new(col, tr.inputs["Color"])
        mix = N.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = translucent
        out = N["Material Output"]
        L.new(b.outputs[0], mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
        tp = N.new("ShaderNodeBsdfTransparent")
        mx2 = N.new("ShaderNodeMixShader")
        L.new(t.outputs["Alpha"], mx2.inputs[0])
        L.new(tp.outputs[0], mx2.inputs[1])
        L.new(mix.outputs[0], mx2.inputs[2])
        L.new(mx2.outputs[0], out.inputs["Surface"])
    except Exception:
        pass
    return m


M["water"] = water_mat()
M["poolTile"] = K.principled("azulejo_piscina", lin("#5ec8de"), rough=.25)
M["poolRim"] = K.principled("borda_piscina", lin("#9fdcea"), rough=.3)
M["inox"] = K.principled("inox", lin("#d8dcdf"), rough=.2, metal=1.0)
M["plastic"] = K.principled("plastico_estufa", lin("#eef0ea"), rough=.35)
K.inp(M["plastic"].node_tree.nodes["Principled BSDF"], ["Transmission Weight", "Transmission"], .7)
M["shade"] = K.principled("sombrite", lin("#26292b"), rough=.95)
M["hedgecore"] = K.principled("miolo_cerca_viva", lin("#1c2e17"), rough=1)
M["mesh"] = K.principled("tela", lin("#9da3a0"), rough=.5, metal=.6)
K.inp(M["mesh"].node_tree.nodes["Principled BSDF"], "Alpha", .35)


# ---------------------------------------------------------------- terreno
def image(path):
    return bpy.data.images.load(path, check_existing=True)


def grid(name, x0, z0, w, d, nx, nz, ymap, mat, uvfit=True):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    vs = [[bm.verts.new((x0 + w * i / nx, -(z0 + d * j / nz), ymap(x0 + w * i / nx, z0 + d * j / nz))) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = ((co.x - x0) / w, 1 - ((-co.y) - z0) / d)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
        f.smooth = True
    return K._obj(name, bm, [mat])


def terrain():
    m, N, L, b = K.new_mat("ortofoto")
    t = N.new("ShaderNodeTexImage")
    t.image = image(os.path.join(REPO, "src", "assets", "site", "ortho.jpg"))
    t.interpolation = "Cubic"
    # cor = ortofoto; detalhe de grama em escala real só modula o brilho (0,8 a 1,2) e dá relevo pelo normal map
    tc = N.new("ShaderNodeTexCoord")
    col, ro, nor = K.tex_maps(N, L, "grass_path_2", tex_size("grass_path_2", 1.0), tc.outputs["Object"], box=False)
    bw = N.new("ShaderNodeRGBToBW")
    L.new(col, bw.inputs[0])
    det = K.math_node(N, L, "MULTIPLY_ADD", bw.outputs[0], .8, .72)
    gam = N.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = float(OPTS.get("orthogamma", 1.15))
    L.new(t.outputs["Color"], gam.inputs["Color"])
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    L.new(gam.outputs["Color"], mul.inputs[0])
    L.new(det, mul.inputs["Scale"])
    L.new(mul.outputs[0], b.inputs["Base Color"])
    K.inp(b, "Roughness", .95)
    K.inp(b, ["Specular IOR Level", "Specular"], .25)
    nm = N.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = .7
    L.new(nor, nm.inputs["Color"])
    L.new(nm.outputs["Normal"], b.inputs["Normal"])
    grid("terreno", OX, OZ, OW, OD, 360, 200, ground, m)
    # entorno: satélite (Esri) num plano grande, um pouco abaixo
    cm = K.principled("entorno", (1, 1, 1), rough=1)
    N2, L2 = cm.node_tree.nodes, cm.node_tree.links
    t2 = N2.new("ShaderNodeTexImage")
    t2.image = image(os.path.join(REPO, "src", "assets", "site", "context.jpg"))
    hs2 = N2.new("ShaderNodeHueSaturation")
    hs2.inputs["Value"].default_value = .8
    L2.new(t2.outputs["Color"], hs2.inputs["Color"])
    L2.new(hs2.outputs["Color"], N2["Principled BSDF"].inputs["Base Color"])
    H = GEO["contextHalf"]
    grid("entorno", -H, -H, 2 * H, 2 * H, 40, 40, lambda x, z: slope_y(x, z) - .6, cm)


# ---------------------------------------------------------------- construções
def rect_of(s):
    if "r" in s:
        x0, z0, x1, z1 = s["r"]
        return (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.0
    return s["c"][0], s["c"][1], s["w"], s["d"], s.get("rot", 0.0)


def group(cx, cz, rot, y=None):
    e = bpy.data.objects.new("grupo", None)
    K.link(e)
    e.location = W(cx, cz) if y is None else Vector((cx, -cz, y))
    e.rotation_euler = (0, 0, rot * DEG)
    return e


def child(o, parent):
    o.parent = parent
    return o


def lbox(parent, name, w, h, d, mat, x, y, z, bevel=.01):
    """Caixa local (coordenadas da maquete) presa a um grupo."""
    o = K.box(name, x - w / 2, x + w / 2, -z - d / 2, -z + d / 2, y - h / 2, y + h / 2, mat, bevel=bevel)
    return child(o, parent)


def roof_tris(kind, w, d, axis, pitch):
    """Mesma geometria de telhado da web: lista de triângulos (x, y, z) locais e a altura do cume."""
    swap = axis == "z"
    Ln, S = (d, w) if swap else (w, d)
    hw, hd = Ln / 2, S / 2
    pt = (lambda a, y, c: (c, y, a)) if swap else (lambda a, y, c: (a, y, c))
    T = []

    def quad(a, b, c, e):
        T.extend([(a, b, c), (a, c, e)])
    if kind == "shed":
        rise = S * pitch
        quad(pt(-hw, rise, -hd), pt(-hw, 0, hd), pt(hw, 0, hd), pt(hw, rise, -hd))
    elif kind == "gable":
        rise = hd * pitch
        quad(pt(-hw, rise, 0), pt(-hw, 0, hd), pt(hw, 0, hd), pt(hw, rise, 0))
        quad(pt(hw, rise, 0), pt(hw, 0, -hd), pt(-hw, 0, -hd), pt(-hw, rise, 0))
    else:
        rise = hd * pitch
        r = max(0, hw - hd)
        quad(pt(-r, rise, 0), pt(-hw, 0, hd), pt(hw, 0, hd), pt(r, rise, 0))
        quad(pt(r, rise, 0), pt(hw, 0, -hd), pt(-hw, 0, -hd), pt(-r, rise, 0))
        T.append((pt(hw, 0, hd), pt(hw, 0, -hd), pt(r, rise, 0)))
        T.append((pt(-hw, 0, -hd), pt(-hw, 0, hd), pt(-r, rise, 0)))
    return T, rise, swap, Ln, S


def mesh_from_tris(name, tris, mat, parent, y0, thick=.06):
    bm = bmesh.new()
    for tri in tris:
        vs = [bm.verts.new((x, -z, y + y0)) for x, y, z in tri]
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    o = child(K._obj(name, bm, [mat]), parent)
    if thick:
        sm = o.modifiers.new("espessura", "SOLIDIFY")
        sm.thickness = thick
        sm.offset = -1
    return o


def cap_line(name, p0, p1, mat, parent, y0, pitch, half=.15):
    """Cumeeira/espigão: perfil em V invertido de telha capa sobre a linha do cume (pontos locais x, y, z)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    hz = Vector((d.x, 0, d.z))
    if hz.length < 1e-4:
        return
    n = Vector((-hz.z, 0, hz.x)).normalized() * half
    up, dn = .07, -half * pitch * .9 + .02
    A, B = a + Vector((0, up, 0)), b + Vector((0, up, 0))
    tris = []
    for sg in (1, -1):
        Ae, Be = a + n * sg + Vector((0, dn, 0)), b + n * sg + Vector((0, dn, 0))
        tris += [(tuple(A), tuple(Ae), tuple(Be)), (tuple(A), tuple(Be), tuple(B))]
    mesh_from_tris(name, tris, mat, parent, y0, .04)


def roof_trim(g, s, w, d, tris, rise, swap, Ln, S):
    """Volume do telhado: testeira (tábua branca na borda do beiral) e cumeeira/espigões em telha capa."""
    y_eave = s["h"] + .15
    kind, pitch = s["roof"], s["pitch"]
    hw, hd = Ln / 2, S / 2
    pt = (lambda a, y, c: (c, y, a)) if swap else (lambda a, y, c: (a, y, c))
    fh, ft = .2, .035
    edges = []   # (centro ao longo, centro através, comprimento, ao longo do eixo?)
    if kind in ("gable", "hip"):
        edges += [(0, hd, Ln, True), (0, -hd, Ln, True)]
    if kind == "hip":
        edges += [(hw, 0, S, False), (-hw, 0, S, False)]
    if kind == "shed":
        edges += [(0, hd, Ln, True)]
    for a, c, L, along in edges:
        x, _, z = pt(a, 0, c)
        lx = (L if along else ft) if not swap else (ft if along else L)
        lz = (ft if along else L) if not swap else (L if along else ft)
        x += (0 if lx > ft * 2 else (ft / 2 if x > 0 else -ft / 2))
        z += (0 if lz > ft * 2 else (ft / 2 if z > 0 else -ft / 2))
        lbox(g, "testeira", lx, fh, lz, M["frame"], x, y_eave - fh / 2 - .005, z, bevel=.004)  # abaixo da telha: a onda aparece na beirada
    mat = M[s["roofMat"]]
    if kind == "gable":
        cap_line("cumeeira", pt(-hw, rise, 0), pt(hw, rise, 0), mat, g, y_eave, pitch)
    elif kind == "hip":
        r = max(0, hw - hd)
        if r > .05:
            cap_line("cumeeira", pt(-r, rise, 0), pt(r, rise, 0), mat, g, y_eave, pitch)
        for sa in (1, -1):
            for sc in (1, -1):
                cap_line("espigao", pt(sa * r, rise, 0), pt(sa * hw, 0, sc * hd), mat, g, y_eave, pitch * .7, .12)


def quadro(F, a0, a1, y0, y1, n0, n1, m, larg, altt=None, base=True):
    """Moldura de 4 peças; F(nome, a0, a1, y0, y1, n0, n1, mat): a = ao longo da parede, n = para fora dela."""
    al = altt or larg
    F("quadro", a0, a0 + larg, y0, y1, n0, n1, m)
    F("quadro", a1 - larg, a1, y0, y1, n0, n1, m)
    F("quadro", a0 + larg, a1 - larg, y1 - al, y1, n0, n1, m)
    if base:
        F("quadro", a0 + larg, a1 - larg, y0, y0 + al, n0, n1, m)


def janela(F, a0, a1, y0, y1, madeira=False, vao=False, basculante=False, escura=False):
    """Janela completa: guarnição, folhas de correr em dois trilhos (ou venezianas de abrir), vidro e cortina.
    vao=True: a parede tem o buraco de verdade (casa 2); senão um fundo escuro faz o papel do cômodo."""
    fr = M["aluminio" if escura else "frame"]     # casa 3: alumínio escuro (fotos 0593, 0602)
    if not vao:
        g_ = .035 if escura else .07
        quadro(F, a0 - g_, a1 + g_, y0 - g_, y1 + g_, 0, .034, fr, g_)
        F("fundo", a0, a1, y0, y1, -.02, .004, M["interior"])
    w, h = a1 - a0, y1 - y0
    if madeira:     # venezianas: duas folhas com palhetas, montantes e travessa
        n = 2 if w < 1.7 else 4
        for i in range(n):
            f0, f1 = a0 + w * i / n + .004, a0 + w * (i + 1) / n - .004
            quadro(F, f0, f1, y0 + .005, y1 - .005, .008, .04, M["shutter"], .055, .07)
            ym = y0 + h * .5
            F("quadro", f0 + .05, f1 - .05, ym - .03, ym + .03, .008, .038, M["shutter"])
            y = y0 + .085
            while y < y1 - .09:
                if abs(y + .018 - ym) > .045:
                    F("palheta", f0 + .05, f1 - .05, y, y + .034, .008, .03, M["shutter"])
                y += .05
        for sg in (-1, 1):
            F("puxador", (a0 + a1) / 2 + sg * .03 - .008, (a0 + a1) / 2 + sg * .03 + .008, y0 + h * .44, y0 + h * .56, .04, .052, M["iron"])
        return
    if basculante:
        n = max(2, round(h / .17))
        quadro(F, a0, a1, y0, y1, .0, .03, fr, .03)
        for i in range(n):
            q0, q1 = y0 + .03 + (h - .06) * i / n, y0 + .03 + (h - .06) * (i + 1) / n
            F("vidro", a0 + .03, a1 - .03, q0, q1 - .012, .014, .018, M["glass"])
            F("quadro", a0 + .03, a1 - .03, q1 - .012, q1, .008, .03, fr)
        return
    if not vao:     # cortinas em pregas, abertas para os lados
        for lado in (0, 1):
            L = w * (.2 + .13 * rnd(0, 1))
            k = max(3, int(L / .06))
            for i in range(k):
                c = (a0 + L * i / k) if lado == 0 else (a1 - L * (i + 1) / k)
                F("cortina", c, c + L / k, y0 + .03, y1 - .02, .004, .008 + .004 * (i % 2), M["cortina"])
    n = 2 if w < 1.7 else 4
    for i in range(n):
        tr = .014 if (i in (0, 3) if n == 4 else i == 0) else .03
        f0, f1 = a0 + w * i / n - (.02 if i else 0), a0 + w * (i + 1) / n + (.02 if i < n - 1 else 0)
        quadro(F, f0, f1, y0, y1, tr, tr + .015, fr, .042, .05)
        F("vidro", f0 + .04, f1 - .04, y0 + .045, y1 - .045, tr + .005, tr + .009, M["glass"])
        if h > .8:
            F("quadro", f0 + .04, f1 - .04, y0 + h * .66 - .012, y0 + h * .66 + .012, tr + .002, tr + .014, fr)
    F("fecho", (a0 + a1) / 2 - .012, (a0 + a1) / 2 + .012, y0 + h * .4, y0 + h * .52, .045, .056, M["iron"])


def porta_almofadada(F, a0, a1, y0, y1, vao=False, dois_lados=False):
    """Porta de madeira com montantes, travessas, almofadas em relevo, maçaneta com espelho e soleira."""
    if not vao:
        quadro(F, a0 - .08, a1 + .08, y0, y1 + .08, 0, .036, M["frame"], .08, base=False)
        F("soleira", a0 - .04, a1 + .04, y0 - .03, y0 + .012, 0, .12, M["granito"])
    d = M["door"]
    F("porta", a0, a1, y0 + .012, y1, -.018, .018, d)
    lados = ((1,), (1, -1))[dois_lados]
    for sg in lados:
        def G(nm, x0, x1, q0, q1, n0, n1, m):
            F(nm, x0, x1, q0, q1, *sorted((sg * n0, sg * n1)), m)
        m_, H = .1, y1 - y0
        for x0, x1 in ((a0, a0 + m_), (a1 - m_, a1)):
            G("montante", x0, x1, y0 + .012, y1, .018, .034, d)
        niveis = [0, .2 / H, .46, .52, .9, 1]
        for q0, q1 in ((.012, .2), (H * .44, H * .52), (H - .12, H)):
            G("travessa", a0 + m_, a1 - m_, y0 + q0, y0 + q1, .018, .034, d)
        am = (a0 + a1) / 2
        G("montante", am - .045, am + .045, y0 + .2, y1 - .12, .018, .034, d)
        for x0, x1 in ((a0 + m_, am - .045), (am + .045, a1 - m_)):
            for q0, q1 in ((.2, H * .44), (H * .52, H - .12)):
                G("almofada", x0 + .035, x1 - .035, y0 + q0 + .035, y0 + q1 - .035, .018, .028, d)
        xm = a1 - .055
        G("espelho", xm - .018, xm + .018, y0 + .95, y0 + 1.17, .034, .04, M["trinco"])
        G("macaneta", xm - .125, xm + .01, y0 + 1.09, y0 + 1.11, .06, .078, M["trinco"])
        G("macaneta", xm - .01, xm + .01, y0 + 1.09, y0 + 1.11, .04, .07, M["trinco"])


def condensadora(F, am, ym, w, h):
    """Unidade externa do ar-condicionado: gabinete, grade redonda com hélice, suporte e tubo."""
    a0, a1, y0, y1 = am - w / 2, am + w / 2, ym - h / 2, ym + h / 2
    F("ar_condicionado", a0, a1, y0, y1, .06, .34, M["white"])
    c, R = a0 + h * .5 + .02, h * .42
    F("grade_fundo", c - R * .72, c + R * .72, ym - R * .72, ym + R * .72, .34, .343, M["interior"])
    for i in range(9):
        t = -1 + 2 * (i + .5) / 9
        L = R * math.sqrt(max(0, 1 - t * t))
        F("grade", c - L, c + L, ym + t * R - .006, ym + t * R + .006, .343, .352, M["white"])
    for i in range(4):
        x = c + R * (-.6 + .4 * i)
        F("grade", x - .005, x + .005, ym - R * .85, ym + R * .85, .343, .35, M["iron"])
    F("tampa", a1 - w * .26, a1 - .015, y0 + .03, y1 - .03, .34, .346, M["white"])
    for x in (a0 + .1, a1 - .14):
        F("suporte", x, x + .035, y0 - .035, y0, 0, .36, M["iron"])
        F("suporte", x, x + .035, y0 - .25, y0, 0, .03, M["iron"])
    F("tubo", a1 - .08, a1 - .04, .1, y0 + .1, .0, .04, M["white"])


def sill(F, a0, a1, y):
    """Pingadeira de granito embaixo da janela, um pouco mais larga que o vão."""
    F("peitoril", a0 - .11, a1 + .11, y - .035, y, 0, .085, M["granito"])
    F("peitoril", a0 - .11, a1 + .11, y - .05, y - .035, .07, .085, M["granito"])


def openings(parent, w, d, cx, cz, count=None, doors=1, style=None, lift=0):
    long = w >= d
    ln, depth = (w, d) if long else (d, w)
    n = max(1, count or int(ln / 3.4))
    left = doors
    for side in (1, -1):
        for i in range(n):
            t = -ln / 2 + ln * (i + .5) / n
            is_door = side == 1 and left > 0 and i % max(1, math.ceil(n / max(1, doors))) == 0
            if is_door:
                left -= 1
            ww, hh, yy = (.95, 2.1, 1.05 + .15) if is_door else (1.25, 1.05, 1.55 + .15)

            def F(nm, a0, a1, y0, y1, n0, n1, m, side=side):
                q = side * (depth / 2 + lift + (n0 + n1) / 2)
                A = (a0 + a1) / 2
                if long:
                    lbox(parent, nm, a1 - a0, y1 - y0, n1 - n0, m, cx + A, (y0 + y1) / 2, cz + q, bevel=0)
                else:
                    lbox(parent, nm, n1 - n0, y1 - y0, a1 - a0, m, cx + q, (y0 + y1) / 2, cz + A, bevel=0)
            a0, a1, y0, y1 = t - ww / 2, t + ww / 2, yy - hh / 2, yy + hh / 2
            if is_door:
                porta_almofadada(F, a0, a1, y0, y1)
            else:
                janela(F, a0, a1, y0, y1, madeira=style == "wood")
                sill(F, a0, a1, y0 - .07)


def custom_openings(g, s, ww, dd):
    """Portas, janelas, toldos e aparelhos medidos nas fotos, lado a lado (levantamento 14/12/2026).
    o = {side: '+x'|'-x'|'+z'|'-z', at: posição ao longo do lado (local), k: 'w' janela | 'd' porta | 'ac' ar-condicionado,
         w, h, y (centro da janela acima do piso), off (distância do centro até a parede, quando não é a do retângulo),
         awning: fundo do toldo/cobertura, aw: largura do toldo, awMat, style: 'wood' (veneziana)}."""
    lift = .06 if s.get("sideMats") else .03
    for o in s["ops"]:
        ax, sg = o["side"][1], (1 if o["side"][0] == "+" else -1)
        plane = sg * (o.get("off", (ww if ax == "x" else dd) / 2) + lift)
        k = o.get("k", "w")
        w_ = o.get("w", .95 if k == "d" else .8 if k == "ac" else 1.25)
        h_ = o.get("h", 2.1 if k == "d" else .55 if k == "ac" else 1.05)
        y = .15 + (h_ / 2 if k == "d" else o.get("y", 1.55))
        a = o["at"]

        def pos(n):
            return (plane + sg * n, a) if ax == "x" else (a, plane + sg * n)

        def F(nm, a0, a1, y0, y1, n0, n1, m):
            q = plane + sg * ((n0 + n1) / 2 - .012)
            if ax == "x":
                lbox(g, nm, n1 - n0, y1 - y0, a1 - a0, m, q, (y0 + y1) / 2, (a0 + a1) / 2, bevel=0)
            else:
                lbox(g, nm, a1 - a0, y1 - y0, n1 - n0, m, (a0 + a1) / 2, (y0 + y1) / 2, q, bevel=0)
        if k == "ac":
            condensadora(F, a, y, w_, h_)
            continue
        if k == "d":
            porta_almofadada(F, a - w_ / 2, a + w_ / 2, y - h_ / 2, y + h_ / 2)
        else:
            janela(F, a - w_ / 2, a + w_ / 2, y - h_ / 2, y + h_ / 2, madeira=o.get("style", s.get("winStyle")) == "wood", escura=s["id"] == "c3")
            sill(F, a - w_ / 2, a + w_ / 2, y - h_ / 2 - .07)
        if o.get("awning"):
            dep, aw = o["awning"], o.get("aw", w_ + .5)
            cx_, cz_ = pos(dep / 2)
            lbox(g, "toldo", dep if ax == "x" else aw, .06, aw if ax == "x" else dep, M[o.get("awMat", "fibro")],
                 cx_, y + h_ / 2 + .3, cz_, bevel=.005)
        if o.get("rail"):   # cercadinho de grade branca na frente (foto 0602)
            a0, a1, dep = o["rail"]
            for t in (a0, a1):
                for n in (0, dep):
                    x_, z_ = (plane + sg * n, t) if ax == "x" else (t, plane + sg * n)
                    lbox(g, "grade_pilar", .05, 1.2, .05, M["white"], x_, .75, z_, bevel=0)
            x_, z_ = pos(dep)
            L = a1 - a0
            cx_, cz_ = (x_, (a0 + a1) / 2) if ax == "x" else ((a0 + a1) / 2, z_)
            lbox(g, "grade", .04 if ax == "x" else L, 1.1, L if ax == "x" else .04, M["mesh"], cx_, .75, cz_, bevel=0)
            lbox(g, "grade_topo", .05 if ax == "x" else L, .05, L if ax == "x" else .05, M["white"], cx_, 1.33, cz_, bevel=0)


def glazed(g, ww, dd, h):
    """Varanda envidraçada: vidro do chão ao forro com montantes e travessa do caixilho."""
    lbox(g, "mureta", ww, .13, dd, M["white"], 0, .15 + .065, 0)
    lbox(g, "vidro", ww - .1, h - .2, dd - .1, M["veranda"], 0, .28 + (h - .2) / 2, 0, bevel=0)
    for long_, ln, dep in ((True, ww, dd), (False, dd, ww)):
        n = max(2, int(ln / 1.1))
        for sg in (-1, 1):
            for i in range(n + 1):
                t = -ln / 2 + ln * i / n
                x, z = (t, sg * dep / 2) if long_ else (sg * dep / 2, t)
                lbox(g, "montante", .08, h - .13, .08, M["post"], x, .28 + (h - .13) / 2, z, bevel=.005)
            x, z = (0, sg * dep / 2) if long_ else (sg * dep / 2, 0)
            lbox(g, "travessa", ln if long_ else .07, .07, .07 if long_ else ln, M["post"], x, 1.15, z, bevel=.005)


def porch(g, s, w, d, v):
    """Varanda coberta num lado da casa: piso, esteios e o telhado prolongado em água mais baixa.
    v = {side: '+x'|'-x'|'+z'|'-z', a0, a1 (trecho ao longo do lado, local), depth, floor, post, roof}."""
    ax, sg = v["side"][1], (1 if v["side"][0] == "+" else -1)
    dep, a0, a1 = v.get("depth", 2.4), v.get("a0"), v.get("a1")
    half = (w if ax == "x" else d) / 2
    along = d if ax == "x" else w
    a0 = -along / 2 if a0 is None else a0
    a1 = along / 2 if a1 is None else a1
    am, al = (a0 + a1) / 2, a1 - a0
    y_eave = s["h"] + .15
    drop = dep * .25

    def P(n, a):   # n: distância para fora da parede; a: posição ao longo
        return (sg * (half + n), a) if ax == "x" else (a, sg * (half + n))
    cx, cz = P(dep / 2 - .2, am)
    fx, fz = (dep + .2, al) if ax == "x" else (al, dep + .2)
    lbox(g, "piso_varanda", fx, .18, fz, M[v.get("floor", "redfloor")], cx, .2, cz, bevel=.01)
    n = max(2, int(al / 2.6) + 1)
    for i in range(n):
        a = a0 + .15 + (al - .3) * i / (n - 1)
        px, pz = P(dep - .25, a)
        lbox(g, "esteio", .14, y_eave - drop, .14, M[v.get("post", "post")], px, (y_eave - drop) / 2 + .15, pz)
    # água do telhado da varanda: sai do beiral e desce até a frente
    q = lambda n_, a, y: ((P(n_, a)[0], y, P(n_, a)[1]))
    tri = [q(-.3, a0, y_eave), q(dep, a0, y_eave - drop), q(dep, a1, y_eave - drop),
           q(-.3, a0, y_eave), q(dep, a1, y_eave - drop), q(-.3, a1, y_eave)]
    mesh_from_tris("telhado_varanda", [tuple(tri[:3]), tuple(tri[3:])], M[v.get("roof", s["roofMat"])], g, .02, .07)


def planta(g, P):
    """Casa pela planta baixa: paredes com vãos de verdade (portas, janelas, basculantes), pisos por cômodo,
    esteios dos vãos abertos e cortinas. P = CASA2_PLAN de data.js (coordenadas locais do grupo)."""
    h = P["h"]
    for f in P["floors"]:
        x0, z0, x1, z1 = f["r"]
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        lbox(g, "embasamento", x1 - x0 + .1, .9, z1 - z0 + .1, M["plinth"], cx, -.3, cz)
        lbox(g, "piso_comodo", x1 - x0, .04, z1 - z0, M[f["m"]], cx, .17, cz, bevel=0)
    for wl in P["walls"]:
        (ax_, az_), (bx_, bz_) = wl["a"], wl["b"]
        along_z = abs(ax_ - bx_) < 1e-6
        lo, hi = sorted((az_, bz_) if along_z else (ax_, bx_))
        c = ax_ if along_z else az_
        ext = "in" in wl
        t = .18 if ext else .12
        mat = M.get(wl["m"], M["white"])
        liner = ext and wl["m"] != "white"

        def box(name, a0, a1, y0, y1, m, off=0.0, th=None):
            th = th or t
            L, H = a1 - a0, y1 - y0
            if L <= .005 or H <= .005:
                return
            am, ym = (a0 + a1) / 2, .15 + (y0 + y1) / 2
            if along_z:
                lbox(g, name, th, H, L, m, c + off, ym, am, bevel=0)
            else:
                lbox(g, name, L, H, th, m, am, ym, c + off, bevel=0)

        def piece(a0, a1, y0, y1):
            box("parede", a0, a1, y0, y1, mat)
            if liner:   # reboco branco do lado de dentro de uma parede de madeira
                box("reboco_interno", a0, a1, y0, y1, M["white"], wl["in"] * (t / 2 + .006), .012)
        ops = sorted([o for o in wl.get("ops", []) if o["k"] != "ac"], key=lambda o: o["a0"])
        cur = lo - t / 2
        for o in ops:
            a0, a1, k = o["a0"], o["a1"], o["k"]
            piece(cur, a0, 0, h)
            cur = a1
            if k == "v":
                continue
            y0, y1 = {"d": (0, 2.1), "w": (1.0, 2.1), "b": (1.75, 2.25)}[k]
            piece(a0, a1, 0, y0)
            piece(a0, a1, y1, h)
            # batentes e caixilho em volta do vão
            for (b0, b1, c0, c1) in ((a0, a0 + .05, y0, y1), (a1 - .05, a1, y0, y1), (a0, a1, y1 - .05, y1)) + \
                    (((a0, a1, y0, y0 + .05),) if k != "d" else ()):
                box("batente", b0, b1, c0, c1, M["frame"], 0, t + .02)

            fora = -wl.get("in", 1)

            def F(nm, p0, p1, q0, q1, n0, n1, m):    # n = 0 no meio da espessura da parede
                box(nm, p0, p1, q0, q1, m, fora * (n0 + n1) / 2, n1 - n0)
            if k == "d":
                porta_almofadada(F, a0 + .05, a1 - .05, 0, y1 - .05, vao=True, dois_lados=True)
            else:
                janela(F, a0 + .05, a1 - .05, y0 + .05, y1 - .05, vao=True, basculante=k == "b")
                sill(lambda nm, p0, p1, q0, q1, n0, n1, m: F(nm, p0, p1, q0, q1, n0 + t / 2, n1 + t / 2, m), a0, a1, y0)
            if o.get("aw"):   # toldo de concreto sobre a janela, do lado de fora
                out = -wl["in"]
                box("toldo", a0 - .25, a1 + .25, y1 + .25, y1 + .31, M["concrete"], out * (t / 2 + o["aw"] / 2), o["aw"])
        piece(cur, hi + t / 2, 0, h)
        for o in wl.get("ops", []):
            if o["k"] == "ac":
                out = -wl.get("in", 1)
                condensadora(lambda nm, p0, p1, q0, q1, n0, n1, m: box(nm, p0, p1, q0, q1, m, out * (t / 2 + (n0 + n1) / 2), n1 - n0),
                             (o["a0"] + o["a1"]) / 2, 2.02, o["a1"] - o["a0"], .55)
    for x, z in P.get("posts", []):
        lbox(g, "esteio", .14, h, .14, M["post"], x, h / 2 + .15, z)
    for cu in P.get("curtains", []):
        (ax_, az_), (bx_, bz_) = cu["a"], cu["b"]
        lbox(g, "cortina", max(abs(bx_ - ax_), .03), h, max(abs(bz_ - az_), .03), M[cu["m"]],
             (ax_ + bx_) / 2, h / 2 + .15, (az_ + bz_) / 2, bevel=0)


def roof_only(s, g, w, d):
    """Água de telhado ligada a outra (ala da garagem, sala a sudeste): sem paredes próprias; oitão opcional."""
    axis = s.get("axis") or ("x" if w >= d else "z")
    tris, rise, swap, Ln, S = roof_tris(s["roof"], w, d, axis, s["pitch"])
    mesh_from_tris("telhado_" + s["id"], tris, M[s["roofMat"]], g, s["h"] + .15, .07)
    mesh_from_tris("forro", tris, M["soffit"], g, s["h"] + .04, 0)
    e = s.get("end")
    if e and s["roof"] == "gable" and not swap:
        hd = S / 2
        r = lambda z: rise * (1 - abs(z) / hd)
        x, z0, z1 = e["at"], e["z0"], e["z1"]
        pts = [(x, 0, z0), (x, r(z0), z0), (x, rise, 0), (x, r(z1), z1), (x, 0, z1)]
        mesh_from_tris("oitao", [(pts[0], pts[i], pts[i + 1]) for i in range(1, 4)], M[e["mat"]], g, s["h"] + .15, .15)


def parabolica(g, x, y, z, ang):
    """Antena parabólica no telhado (fotos 0581 e 0593): prato, haste do LNB e mastro."""
    lbox(g, "mastro", .04, .7, .04, M["lattice"], x, y - .3, z, bevel=0)
    R, nr, na = .36, 4, 20
    d = Vector((math.cos(ang) * .8, .6, math.sin(ang) * .8)).normalized()
    u = Vector((-math.sin(ang), 0, math.cos(ang)))
    v = d.cross(u)
    c = Vector((x, y + .1, z))

    def p(i, k):
        q = R * i / nr
        t = 2 * math.pi * k / na
        return tuple(c + u * (q * math.cos(t)) + v * (q * math.sin(t)) + d * (.55 * q * q))
    tr = []
    for i in range(nr):
        for k in range(na):
            a, b, e, f = p(i, k), p(i + 1, k), p(i + 1, k + 1), p(i, k + 1)
            tr += [(a, b, e), (a, e, f)] if i else [(a, b, e)]
    mesh_from_tris("antena", tr, M["frame"], g, 0, .012)
    q = c + d * .36
    lbox(g, "lnb", .06, .06, .06, M["lattice"], q.x, q.y, q.z, bevel=0)
    for t in (0, 2.1, 4.2):
        e0 = Vector(p(nr, int(na * t / 6.28)))
        for i in range(6):
            w = e0.lerp(q, (i + .5) / 6)
            lbox(g, "haste", .012, .045, .012, M["lattice"], w.x, w.y, w.z, bevel=0)


def building(s):
    cx, cz, w, d, rot = rect_of(s)
    g = group(cx, cz, rot)
    g["topo"] = s["h"] + .15
    if s.get("roofOnly"):
        roof_only(s, g, w, d)
        return g
    ov = .15 if s.get("open") else .45
    ww, dd = w - 2 * ov, d - 2 * ov
    if not s.get("plan"):
        lbox(g, "embasamento", w - .1, .9, d - .1, M["plinth"], 0, -.3, 0)
    wall = M.get(s.get("wall"), M["white"])
    if s.get("plan"):
        planta(g, s["plan"])
    elif s.get("walls"):
        for i, (x0, z0, x1, z1) in enumerate(s["walls"]):
            lbox(g, "parede", x1 - x0, s["h"], z1 - z0, wall, (x0 + x1) / 2, s["h"] / 2 + .15, (z0 + z1) / 2)
            if i != 1 and not s.get("ops"):
                openings(g, x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2, None, 1 if i == 0 else 0)
        if s.get("garage"):
            x0, z0, x1, z1 = s["garage"]
            lbox(g, "piso_garagem", x1 - x0, .12, z1 - z0, M["concrete"], (x0 + x1) / 2, .2, (z0 + z1) / 2)
            for zz in (z0 + .1, z1 - .1):
                lbox(g, "pilar", .2, s["h"], .2, wall, x0 + .1, s["h"] / 2 + .15, zz)
    elif s.get("wall") == "glass":
        glazed(g, ww, dd, s["h"])
    elif not s.get("open"):
        end = M.get(s.get("endMat")) if s.get("endMat") else None
        if end:   # pontas (lados curtos) em outro material, ex.: oitão de alvenaria branca numa casa de madeira
            t = .2
            if ww >= dd:
                lbox(g, "parede", ww - 2 * t, s["h"], dd, wall, 0, s["h"] / 2 + .15, 0)
                for sg in (-1, 1):
                    lbox(g, "parede_ponta", t, s["h"], dd, end, sg * (ww / 2 - t / 2), s["h"] / 2 + .15, 0)
            else:
                lbox(g, "parede", ww, s["h"], dd - 2 * t, wall, 0, s["h"] / 2 + .15, 0)
                for sg in (-1, 1):
                    lbox(g, "parede_ponta", ww, s["h"], t, end, 0, s["h"] / 2 + .15, sg * (dd / 2 - t / 2))
        else:
            lbox(g, "parede", ww, s["h"], dd, wall, 0, s["h"] / 2 + .15, 0)
        if s.get("base"):   # barrado (tijolo, cinza) na parte de baixo das paredes
            b = s["base"]
            lbox(g, "barrado", ww + .05, b["h"], dd + .05, M[b["mat"]], 0, b["h"] / 2 + .15, 0)
        small = s["id"].startswith("casinhola") or "tools" in s["id"] or "coop" in s["id"]
        if not s.get("ops"):
            openings(g, ww, dd, 0, 0, 1 if small else None, 1 if small else s.get("doors", 1), s.get("winStyle"), .026 if s.get("base") else 0)
    else:
        for px, pz in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            lbox(g, "esteio", .14, s["h"], .14, M["post"], px * (w / 2 - .3), s["h"] / 2 + .15, pz * (d / 2 - .3))
    # lados com outro acabamento: casa 2 de madeira com o lado leste e a ponta norte rebocados de branco;
    # num telheiro aberto, lona ou cortina pendurada do beiral até o chão
    for lado, mat in ({} if s.get("plan") else s.get("sideMats", {})).items():
        sg = 1 if lado[0] == "+" else -1
        if lado[1] == "x":
            lbox(g, "parede_lado", .03, s["h"], dd - .02, M[mat], sg * (ww / 2 + .015), s["h"] / 2 + .15, 0, bevel=0)
        else:
            lbox(g, "parede_lado", ww - .02, s["h"], .03, M[mat], 0, s["h"] / 2 + .15, sg * (dd / 2 + .015), bevel=0)
    if s.get("ops"):
        custom_openings(g, s, ww, dd)
    if s.get("dish"):
        parabolica(g, *s["dish"])
    axis = s.get("axis") or ("x" if w >= d else "z")
    tris, rise, swap, Ln, S = roof_tris(s["roof"], w, d, axis, s["pitch"])
    mesh_from_tris("telhado_" + s["id"], tris, M[s["roofMat"]], g, s["h"] + .15, .1)
    mesh_from_tris("forro", tris, M["soffit"], g, s["h"] + .04, 0)
    small = s["id"].startswith("casinhola") or "tools" in s["id"] or "coop" in s["id"]
    if not s.get("open") and s["roofMat"] in ("tile", "fadedtile", "fibro"):
        roof_trim(g, s, w, d, tris, rise, swap, Ln, S)
    if not s.get("open") and not s.get("plan") and not small and s.get("wall") != "glass":
        # calçada de concreto de 90 cm em volta da casa (protege a parede da água do beiral)
        c1 = s["id"].startswith("c1")
        lbox(g, "calcada", ww + 1.8, .3, dd + 1.8, M["stone" if c1 else "paving"], 0, .02, 0, bevel=.02)
        if c1:   # rodapé branco embaixo do tijolo e da madeira (fotos 0581, 0603)
            lbox(g, "rodape", ww + .08, .14, dd + .08, M["white"], 0, .22, 0, bevel=0)
    if s["roof"] == "gable" and not s.get("open"):
        for sg in (-1, 1):
            a = ww / 2 if not swap else ww / 2
            if swap:
                tri = [(-ww / 2, 0, sg * dd / 2), (ww / 2, 0, sg * dd / 2), (0, rise, sg * dd / 2)]
            else:
                tri = [(sg * ww / 2, 0, -dd / 2), (sg * ww / 2, 0, dd / 2), (sg * ww / 2, rise, 0)]
            lado = ("+" if sg > 0 else "-") + ("z" if swap else "x")
            mat_o = s.get("sideMats", {}).get(lado) or s.get("endMat") or s.get("wall")
            mesh_from_tris("oitao", [tri], M.get(mat_o, M["white"]) if s.get("wall") != "glass" else M["frame"], g, s["h"] + .15, .15)
    for v in s.get("porches", []):
        porch(g, s, w, d, v)
    for p in s.get("patches", []):
        hd = S / 2
        for sd in ([p["side"]] if p.get("side") else [1, -1]):
            c0, c1 = sd * p.get("c0", .05), sd * p.get("c1", hd - .15)

            def q(a, c):
                y = rise * (1 - abs(c) / hd) + .125   # por cima da onda das telhas
                return (c, y, a) if swap else (a, y, c)
            a0, a1 = p["from"], p["to"]
            mesh_from_tris("lona", [(q(a0, c0), q(a0, c1), q(a1, c1)), (q(a0, c0), q(a1, c1), q(a1, c0))], M[p["mat"]], g, s["h"] + .15, .02)
    return g


def construcoes():
    cut = OPTS.get("cutaway")   # ex.: --cutaway c2 tira os telhados da casa 2 para ver a planta por dentro
    for s in D["HOUSES"]:
        g = building(s)
        if s.get("plan") or s["id"].startswith("c2-"):   # telhado da casa 2 vai em separado no GLB (o site tira para mostrar a planta)
            for o in g.children:
                if o.name.startswith(("telhado", "forro", "oitao", "lona", "testeira", "cumeeira", "espigao")):
                    o["corte"] = 1
        if cut and s["id"].startswith(str(cut)):
            for o in list(g.children):
                if o.name.startswith(("telhado", "forro", "oitao", "lona", "testeira", "cumeeira", "espigao")):
                    bpy.data.objects.remove(o)
    # tanque azul na lavanderia entre as casas 3 e 4; varandas
    for x, z in [(9.0, -25.5), (9.0, -19), (9.0, -12.5), (16, -14.8), (22, -14.8), (28.5, -14.8)]:
        p = W(x, z)
        K.box("pilar", p.x - .08, p.x + .08, p.y - .08, p.y + .08, p.z, p.z + 2.7, M["post"])
    for c in D["CARPORTS"]:
        cx, cz, w, d, rot = rect_of(c)
        g = group(cx, cz, rot)
        for px, pz in [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1)]:
            lbox(g, "pilar", .14, c["h"], .14, M["iron"], px * (w / 2 - .25), c["h"] / 2, pz * (d / 2 - .25))
        tris = roof_tris("shed", w, d, "x", .06)[0]
        mesh_from_tris("cobertura", tris, M[c["mat"]], g, c["h"], .05)
    for x0, z0, x1, z1 in D["PAVED"]:
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        y = ground(cx, cz)
        K.box("piso", x0, x1, -z1, -z0, y - .3, y + .1, M["paving"], bevel=.02)
    pool()
    canteiros_redondos()
    torre_caixa_casa3()
    greenhouse()
    pergola()
    tower_windmill_bbq()
    walls_fences_kennel()
    gates()
    extras_levantamento()


def extras_levantamento():
    """O que o levantamento de 14/12/2026 achou na ortofoto e nas fotos e faltava na maquete."""
    E = D["EXTRAS"]
    # armações de madeira (latada/estrutura de canteiro) no gramado a nordeste: postes em grade e travessas no alto
    for f in E["frames"]:
        g = group(f["c"][0], f["c"][1], f.get("rot", 0))
        w, d, h, st = f["w"], f["d"], f["h"], f.get("step", 1.5)
        nx, nz = max(1, round(w / st)), max(1, round(d / st))
        xs = [-w / 2 + w * i / nx for i in range(nx + 1)]
        zs = [-d / 2 + d * j / nz for j in range(nz + 1)]
        for x in xs:
            for z in zs:
                lbox(g, "poste_armacao", .09, h, .09, M["post"], x, h / 2, z, bevel=0)
            lbox(g, "travessa_armacao", .06, .06, d, M["post"], x, h - .05, 0, bevel=0)
        for z in zs:
            lbox(g, "travessa_armacao", w, .06, .06, M["post"], 0, h - .12, z, bevel=0)
            lbox(g, "travessa_armacao", w, .05, .05, M["post"], 0, .55, z, bevel=0)
    # caixas: cisterna de concreto, casinha de telha, pilha coberta de lona
    for b in E["boxes"]:
        x0, z0, x1, z1 = b["r"]
        y = ground((x0 + x1) / 2, (z0 + z1) / 2)
        K.box(b["id"], x0, x1, -z1, -z0, y - .1, y + b["h"], M[b["mat"]], bevel=.03)
        if b.get("roof"):
            g = group((x0 + x1) / 2, (z0 + z1) / 2, 0, y)
            mesh_from_tris("telhado_" + b["id"], roof_tris("gable", x1 - x0 + .3, z1 - z0 + .3, b.get("axis", "z"), .5)[0],
                           M[b["roof"]], g, b["h"], .05)
    # troncos deitados no gramado (fotos 0594 e 0576)
    for (ax, az), (bx, bz), r in E["logs"]:
        K.tube("tronco", W(ax, az, r), W(bx, bz, r), r, M["post"], 10)
    # antena e parabólica da casa 2 (fotos 0601 e 0589)
    for x, z, h in E["antennas"]:
        K.tube("antena", W(x, z, 2.5), W(x, z, h), .03, M["iron"], 6)
        for k in range(3):
            yy = h - .3 - k * .45
            L = .9 - k * .2
            K.tube("antena_haste", W(x - L / 2, z, yy), W(x + L / 2, z, yy), .012, M["iron"], 4)
    for x, z, y in E["dishes"]:
        K.cyl("parabolica", x, -z, .32, ground(x, z) + y, ground(x, z) + y + .12, M["white"], r2=.05, bevel=.01)


def rounded(x0, z0, x1, z1, r, inset=0.0, n=8):
    """Retângulo de cantos arredondados (piscina de fibra), em coordenadas do Blender (x, -z)."""
    x0, z0, x1, z1, r = x0 + inset, z0 + inset, x1 - inset, z1 - inset, max(.05, r - inset)
    pts = []
    for cx, cz, a0 in [(x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)]:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), -(cz + r * math.sin(a))))
    return pts[::-1]


def cut(obj, cutter):
    """Aplica o recorte booleano na hora e apaga o cortador (o cortador escondido não pode ir para o FBX/GLB)."""
    mod = obj.modifiers.new("recorte", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)


def pool():
    """Piscina de fibra (fotos 0583, 0585, 0603): cantos arredondados, borda clara, água 8 cm abaixo do deck,
    escadinha de inox, chuveirinho no deck e duas espreguiçadeiras brancas."""
    P = D["POOL"]
    wx0, wz0, wx1, wz1 = P["water"]
    y0 = ground(-53, -41) + .08
    top = y0 + .1
    poly = [(x, -z) for x, z in P["deck"]]
    deck = K.prism("deck", poly, lambda x, y: top, .45, M["deck"])
    R = .75
    cut(deck, K.prism("cortador", rounded(wx0, wz0, wx1, wz1, R), lambda x, y: top + .5, 2.5, M["deck"]))
    casco = K.prism("casco", rounded(wx0, wz0, wx1, wz1, R), lambda x, y: top - .01, 1.55, M["poolTile"])
    cut(casco, K.prism("cortador", rounded(wx0, wz0, wx1, wz1, R, .07), lambda x, y: top + .5, 1.98, M["poolTile"]))
    borda = K.prism("borda", rounded(wx0, wz0, wx1, wz1, R, -.14), lambda x, y: top + .025, .05, M["poolRim"])
    cut(borda, K.prism("cortador", rounded(wx0, wz0, wx1, wz1, R, .02), lambda x, y: top + .5, 1.0, M["poolRim"]))
    K.prism("agua", rounded(wx0, wz0, wx1, wz1, R, .07), lambda x, y: top - .08, 1.38, M["water"])
    # escadinha de inox no canto oeste: dois corrimãos em arco e três degraus
    ex, ez = wx0 + .9, wz1 - .07
    for dx in (-.28, .28):
        pts = [(ex + dx, ez + .55, top), (ex + dx, ez + .55, top + .85), (ex + dx, ez + .1, top + .95), (ex + dx, ez - .15, top + .6), (ex + dx, ez - .15, top - .9)]
        for (ax, az, ay), (bx, bz, by) in zip(pts, pts[1:]):
            L = math.dist((ax, az, ay), (bx, bz, by))
            c = ((ax + bx) / 2, -(az + bz) / 2, (ay + by) / 2)
            tilt = math.atan2(math.hypot(bx - ax, bz - az), by - ay)
            K.obox("inox", c, (.04, .04, L + .03), (tilt, 0, 0) if bz <= az else (-tilt, 0, 0), M["inox"], bevel=.012)
    for k in range(3):
        K.box("degrau", ex - .26, ex + .26, -(ez - .12) - .04, -(ez - .12) + .04, top - .3 - k * .3, top - .27 - k * .3, M["inox"], bevel=.005)
    # chuveirinho de inox no deck, na ponta leste
    sx, sz = -45.4, -44.9
    K.cyl("chuveiro", sx, -sz, .035, top, top + 2.25, M["inox"], verts=12)
    K.obox("chuveiro", (sx - .2, -sz, top + 2.22), (.42, .035, .035), (0, 0, 0), M["inox"], bevel=.01)
    K.cyl("chuveiro", sx - .4, -sz, .09, top + 2.12, top + 2.2, M["inox"], verts=16)
    K.box("ralo", sx - .35, sx + .35, -sz - .35, -sz + .35, top, top + .01, M["inox"], bevel=0)
    # espreguiçadeiras brancas: assento inclinado, encosto e pés
    for dz in (-.8, .8):
        z = -39.9 + dz * 1.1
        K.box("espreguicadeira", -50.6, -49.0, -z - .33, -z + .33, top + .28, top + .34, M["frame"], bevel=.03)
        K.obox("espreguicadeira", (-48.65, -z, top + .5), (.75, .66, .06), (0, math.radians(-50), 0), M["frame"], bevel=.03)
        for px in (-50.45, -49.15):
            for pz in (-.27, .27):
                K.box("espreguicadeira", px - .03, px + .03, -z + pz - .03, -z + pz + .03, top, top + .3, M["frame"], bevel=.01)
    fx0, fz0, fx1, fz1 = D["FLOWERBED"]
    for zz in (fz0, fz1):
        K.box("mureta", fx0, fx1, -zz - .06, -zz + .06, ground(fx0, zz) - .1, ground(fx0, zz) + .45, M["white"], bevel=.01)
    for i in range(60):
        x, z = rnd(fx0 + .4, fx1 - .4), rnd(fz0 + .3, fz1 - .3)
        K.place_variant("flower_gazania", x, -z, ground(x, z), rnd(0, 360), height=rnd(.25, .4))


def canteiros_redondos():
    """Canteiros redondos de terra vermelha com pedras na borda, no gramado da casa 1 (ortofoto e foto 0581)."""
    for x, z, r in [(-64.2, -53.7, .9), (-63.8, -50.7, .8), (-69.3, -58.2, .8), (-66.8, -45.5, .9)]:
        y = ground(x, z)
        K.cyl("canteiro_redondo", x, -z, r, y - .1, y + .07, M["redsoil"], bevel=.03)
        n = int(2 * math.pi * r / .28)
        for k in range(n):
            a = 2 * math.pi * k / n
            K.obox("pedra_borda", (x + math.cos(a) * r, -z + math.sin(a) * r, y + .05), (.24, .18, .14), (0, 0, a), M["stone"], bevel=.04)


def torre_caixa_casa3():
    """Caixa d'água azul (Fortlev) sobre torre de alvenaria entre as casas 3 e 4 (fotos 0591, 0596)."""
    x, z = 14.6, -24.4
    y = ground(x, z)
    K.box("torre_caixa", x - .9, x + .9, -z - .9, -z + .9, y, y + 4.6, M["white"])
    K.box("laje_caixa", x - 1.05, x + 1.05, -z - 1.05, -z + 1.05, y + 4.6, y + 4.75, M["concrete"])
    K.cyl("caixa_azul", x, -z, .78, y + 4.75, y + 5.75, M["tankBlue"], r2=.9, bevel=.03)
    K.cyl("tampa_azul", x, -z, .95, y + 5.75, y + 5.85, M["tankBlue"], bevel=.02)


def greenhouse():
    x0, z0, x1, z1 = D["GREENHOUSE"]["r"]
    w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    y = ground(cx, cz)
    # túnel de arco (fotos 0584/0603): lona plástica translúcida sobre arcos de ferro, as duas pontas fechadas
    r, H = d / 2 - .1, D["GREENHOUSE"]["h"]
    N, xa, xb = 32, x0 + .2, x1 - .2
    prof = [(cz + r * math.cos(math.pi * k / N), y + .35 + (H - .35) * math.sin(math.pi * k / N)) for k in range(N + 1)]
    prof = [(prof[0][0], y)] + prof + [(prof[-1][0], y)]
    bm = bmesh.new()
    rows = []
    steps = 24
    for i in range(steps + 1):
        xx = xa + (xb - xa) * i / steps
        rows.append([bm.verts.new((xx, -zz, yy)) for zz, yy in prof])
    for i in range(steps):
        for k in range(len(prof) - 1):
            bm.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
    for row in (rows[0], rows[-1]):  # pontas fechadas com plástico
        bm.faces.new(row)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = K._obj("estufa", bm, [M["plastic"]])
    for p in o.data.polygons:
        p.use_smooth = True
    for i in range(11):
        xx = xa + (xb - xa) * i / 10
        pts = [(xx, -zz, yy) for zz, yy in prof]
        for a1, b1 in zip(pts, pts[1:]):
            K.tube("arco", a1, b1, .03, M["lattice"], 8)
    for zz in (cz - r, cz + r):  # baldrame de madeira nas laterais
        K.box("baldrame", xa, xb, -zz - .08, -zz + .08, y, y + .35, M["wood"])
    for zz in (-2.3, 0, 2.3):
        K.box("bancada", x0 + 1, x1 - 1, -cz - zz - .45, -cz - zz + .45, y, y + .8, M["wood"])
        for k in range(int((w - 2) / .5)):
            xx = x0 + 1.2 + k * .5
            K.place_variant("periwinkle_plant", xx, -cz - zz, y + .8, rnd(0, 360), height=.25)


def pergola():
    x0, z0, x1, z1 = D["PERGOLA"]["r"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    y, hh = ground(cx, cz), D["PERGOLA"]["h"]
    for px in (x0 + .3, cx, x1 - .3):
        for pz in (z0 + .3, z1 - .3):
            K.box("pilar", px - .1, px + .1, -pz - .1, -pz + .1, y, y + hh, M["post"])
    for pz in (z0 + .3, z1 - .3):
        K.box("viga", x0, x1, -pz - .07, -pz + .07, y + hh - .11, y + hh + .11, M["post"])
    x = x0 + .2
    while x < x1:
        K.box("caibro", x - .04, x + .04, -z1 - .25, -z0 + .25, y + hh + .1, y + hh + .26, M["post"])
        x += .55


def tower_windmill_bbq():
    x, z = D["WATER_TOWER"]["c"]
    y, R, h = ground(x, z), D["WATER_TOWER"]["radius"], D["WATER_TOWER"]["h"]
    # foto 0581: caixa branca no alto de uma coluna escura de ~5 m
    K.cyl("coluna_caixa", x, -z, .55, y, y + 5.2, M["post"], bevel=.02)
    K.cyl("caixa", x, -z, R, y + 5.2, y + 5.2 + h * .55, M["tank"], bevel=.03)
    K.cyl("tampa", x, -z, R + .05, y + 5.2 + h * .55, y + 5.8 + h * .55, M["tank"], r2=.2, bevel=.02)
    # cata-vento: torre treliçada, rotor de 14 pás e leme
    x, z = D["WINDMILL"]["c"]
    y, hh = ground(x, z), D["WINDMILL"]["h"]
    base, top = 1.7, .25
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sz in corners:
        K.tube("perna", (x + sx * base, -z - sz * base, y), (x + sx * top, -z - sz * top, y + hh), .06, M["lattice"], 8)
    for k in range(1, 7):
        t = k / 6.5
        s = base + (top - base) * t
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            K.tube("travessa", (x + a[0] * s, -z - a[1] * s, y + hh * t), (x + b[0] * s, -z - b[1] * s, y + hh * t), .025, M["lattice"], 6)
    # o rotor de 14 pás é montado e gira no site (scene.js); aqui ficam só o eixo e o leme
    K.tube("eixo", (x, -z + .3, y + hh + .2), (x, -z + 2.2, y + hh + .2), .06, M["lattice"])
    K.obox("leme", (x, -z + 2.3, y + hh + .35), (.05, 1.2, 1.0), (0, 0, 0), M["lattice"], bevel=0)
    # churrasqueira
    B = D["BBQ"]
    x0, z0, x1, z1 = B["r"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    y = ground(cx, cz)
    K.box("piso_churrasqueira", x0, x1, -z1, -z0, y - .1, y + .12, M["concrete"])
    K.box("bancada", cx - 1.3, cx + 1.3, -z0 - 1.15, -z0 - .25, y, y + 1.0, M["concrete"])
    for px, pz in [(x0 + .2, z0 + .2), (x1 - .2, z0 + .2), (x0 + .2, z1 - .2), (x1 - .2, z1 - .2)]:
        K.box("esteio", px - .08, px + .08, -pz - .08, -pz + .08, y, y + 2.5, M["post"])
    g = group(cx, cz, 0, y)
    mesh_from_tris("telhado_churrasqueira", roof_tris("gable", x1 - x0, z1 - z0, "x", .5)[0], M["tile"], g, 2.5, .06)
    chx, chz = B["chimney"]
    K.box("chamine", chx - .35, chx + .35, -chz - .35, -chz + .35, y, y + 4.3, M["brickChimney"])


def wall_line(points, hh, th, mat):
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        L = math.hypot(bx - ax, bz - az)
        c = (W(ax, az) + W(bx, bz)) / 2
        o = K.obox("muro", (c.x, c.y, c.z + hh / 2 - .05), (L, th, hh), (0, 0, math.atan2(-(bz - az), bx - ax)), mat, bevel=.01)


def fence(points, hh=1.8):
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, round(L / 2.6))
        for k in range(n + 1):
            p = W(ax + (bx - ax) * k / n, az + (bz - az) * k / n)
            K.box("mourao", p.x - .06, p.x + .06, p.y - .06, p.y + .06, p.z - .05, p.z + hh, M["post"])
        c = (W(ax, az) + W(bx, bz)) / 2
        K.obox("tela", (c.x, c.y, c.z + hh / 2), (L, .01, hh), (0, 0, math.atan2(-(bz - az), bx - ax)), M["mesh"], bevel=0)


def walls_fences_kennel():
    wall_line(D["GARDEN_WALL"], 1.55, .16, M["concrete"])
    fence(D["FENCE_S6"])
    fence(D["FENCE_S7"], 2.0)
    x0, z0, x1, z1 = D["KENNEL"]["r"]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    y, w, n, rowD = ground(cx, cz), x1 - x0, D["KENNEL"]["cells"], 3.5
    K.box("piso_canil", x0, x1, -z1, -z0, y - .1, y + .12, M["concrete"])
    for side in (-1, 1):
        back = z0 + .1 if side < 0 else z1 - .1
        front = z0 + rowD if side < 0 else z1 - rowD
        rc = (back + front) / 2
        K.box("fundo_baia", x0, x1, -back - .075, -back + .075, y, y + 1.9, M["white"])
        for k in range(n + 1):
            xx = clamp(x0 + w * k / n, x0 + .08, x1 - .08)
            K.box("divisoria", xx - .075, xx + .075, -max(back, front), -min(back, front), y, y + 1.9, M["white"])
        K.obox("grade", (cx, -front, y + .95), (w, .01, 1.6), (0, 0, 0), M["mesh"], bevel=0)
        K.obox("telhado_baia", (cx, -rc, y + 2.15), (w + .3, rowD + .5, .06), (side * .16, 0, 0), M["tile"], bevel=0)


def gates():
    gx, gz = D["GATE1"]["c"]
    y, hw = ground(gx, gz), D["GATE1"]["width"] / 2
    for s in (-1, 1):
        K.box("pilar_portao", gx - .14, gx + .14, -(gz + s * hw) - .14, -(gz + s * hw) + .14, y, y + 3.1, M["post"])
    g = group(gx, gz, 0, y)
    # foto 0586: telhadinho de quatro águas, pouco maior que o vão do portão
    mesh_from_tris("telhado_portao", roof_tris("hip", 2.0, D["GATE1"]["width"] + .7, "z", .62)[0], M["tile"], g, 3.1, .06)
    for i in range(27):
        zz = gz - hw + .2 + i * (D["GATE1"]["width"] - .4) / 26
        K.box("grade", gx + .03, gx + .07, -zz - .02, -zz + .02, y + .1, y + 2.0, M["iron"], bevel=0)
    for hy in (.2, 2.0):
        K.box("travessa", gx + .01, gx + .09, -(gz + hw - .15), -(gz - hw + .15), y + hy - .05, y + hy + .05, M["iron"], bevel=0)
    entrada()
    meio_fios()
    gx, gz = D["GATE2"]["c"]
    y, hw, hh = ground(gx, gz), D["GATE2"]["width"] / 2, D["GATE2"]["height"]
    for s in (-1, 1):
        K.box("pilar_portao2", gx + s * (hw + .2) - .18, gx + s * (hw + .2) + .18, -gz - .18, -gz + .18, y, y + hh + .2, M["concrete"])
    for i in range(31):
        xx = gx - hw + i * D["GATE2"]["width"] / 30
        K.box("grade2", xx - .025, xx + .025, -gz - .025, -gz + .025, y + .15, y + hh - .15, M["green"], bevel=0)
    for hy in (.25, hh / 2, hh - .25):
        K.box("travessa2", gx - hw, gx + hw, -gz - .04, -gz + .04, y + hy - .06, y + hy + .06, M["green"], bevel=0)


def meio_fios():
    """Meio-fios brancos de 14 × 16 cm ao longo das linhas CURBS (tiradas da ortofoto)."""
    for linha in D.get("CURBS", []):
        for (x0, z0), (x1, z1) in zip(linha, linha[1:]):
            L = math.hypot(x1 - x0, z1 - z0)
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            ang = math.atan2(-(z1 - z0), x1 - x0)
            K.obox("meio_fio", (mx, -mz, ground(mx, mz) + .05), (L + .12, .14, .2), (0, 0, ang), M["white"], bevel=.02)


def entrada():
    """Acesso do portão 1 como na foto DJI_0586: pedra goiás irregular com meio-fio branco da estrada ao
    portão, cerca de tábuas horizontais marrons à frente da cerca viva e a placa "Chácara Fênix"."""
    gx, gz = D["GATE1"]["c"]
    norte = [(-104.0, -3.2), (-109.8, -2.9), (-113, -1.9), (-116.4, -1.0), (-119.2, .3), (-120.9, 1.6), (-124.8, 2.2)]
    sul = [(-124.8, -15.4), (-121.0, -14.4), (-118.2, -12.8), (-114.6, -11.2), (-111.8, -10.0), (-109.8, -9.1), (-104.0, -8.8)]
    poly = [(x, -z) for x, z in norte + sul]
    K.prism("pedra_entrada", poly, lambda x, y: ground(x, -y) + .06, .3, M["stone"])
    for linha in (norte, sul):
        for (x0, z0), (x1, z1) in zip(linha, linha[1:]):
            if max(x0, x1) > -109.5:
                continue
            L = math.hypot(x1 - x0, z1 - z0)
            g = group((x0 + x1) / 2, (z0 + z1) / 2, -math.degrees(math.atan2(z1 - z0, x1 - x0)))
            lbox(g, "meio_fio", L + .1, .16, .14, M["white"], 0, .1, 0)
            # cerca de tábuas a 0,9 m para fora do meio-fio (lado da cerca viva)
            # +z local do grupo aponta para o centro do caminho nos dois lados: negativo = para fora,
            # entre o meio-fio e a cerca viva, saindo do pilar do portão (foto 0586)
            fora = -.75
            n = max(1, int(L / 2.2))
            for i in range(n + 1):
                lbox(g, "mourao", .14, 1.45, .14, M["post"], -L / 2 + L * i / n, .72, fora)
            for k in range(4):
                lbox(g, "tabua_cerca", L + .14, .13, .04, M["post"], 0, .32 + k * .3, fora - .08)
    # placa
    mp, N, Ln, b = K.new_mat("placa_fenix")
    t = N.new("ShaderNodeTexImage")
    t.image = image(os.path.join(REPO, "src", "assets", "site", "placa_fenix.png"))
    Ln.new(t.outputs["Color"], b.inputs["Base Color"])
    K.inp(b, "Roughness", .5)
    # do lado de fora do portão, à direita de quem chega pela estrada, na beira da estrada e na frente da cerca viva, virada para a
    # estrada (foto 0586). Rotação +90: a frente da placa (+y local do Blender) olha para o oeste, para a estrada.
    px, pz = -123.7, 4.6   # direita de quem olha da estrada para o portão (para o +x) é o +z
    g = group(px, pz, 90)
    for sx in (-.75, .75):
        lbox(g, "poste_placa", .06, 1.6, .06, M["white"], sx, .8, 0)
    pl = lbox(g, "placa", 1.6, .9, .04, mp, 0, 1.35, -.04, bevel=0)
    # UV da frente da placa = imagem inteira
    me = pl.data
    uv = me.uv_layers.active or me.uv_layers.new()
    for poly in me.polygons:
        frente = poly.normal.y > .5
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            # frente: imagem inteira, sem espelhar (a direita de quem olha é o -x local); verso e bordas: chapa lisa
            uv.data[li].uv = ((.8 - v.x) / 1.6, (v.z + .45) / .9) if frente else (.5, .02)   # a caixa tem a origem no centro


# ---------------------------------------------------------------- vegetação
TREES = {  # modelo: (fração, faixa de raio da copa em m)
    "small": ["shrub_02", "searsia_lucida", "island_tree_02"],
    "medium": ["island_tree_02", "searsia_lucida", "tree_small_02", "jacaranda_tree"],
    "large": ["island_tree_01", "jacaranda_tree", "island_tree_02"],
}


def leaf_tint(objs):
    K.recolor_leaves(objs, hue=.5, sat=1.05, value=.85)


def trees():
    wx, wz = D["WINDMILL"]["c"]
    for i, (x, z, r, *_rgb) in enumerate(D["site"]["trees"]):
        if math.hypot(x - wx, z - wz) < 2.4:
            continue
        r = max(1.3, r)
        cls = "small" if r < 2.3 else "medium" if r < 4.6 else "large"
        mid = TREES[cls][(i * 7 + int(x * 3)) % len(TREES[cls])]
        if mid in ("searsia_lucida", "shrub_02"):
            vs = K.model_variants(mid, leaf_tint)
            src, mn, mx = vs[i % len(vs)]
        else:
            src, mn, mx = K.model_src(mid, leaf_tint)
        width = max(mx.x - mn.x, mx.y - mn.y)
        s = 2 * r * float(OPTS.get("treescale", 1.4)) / width
        h = (mx.z - mn.z) * s
        top = clamp(r * 1.6 + 3.5, 3, 19)
        if h > top * 1.25:  # árvore larga e baixa: achata um pouco
            s = s * (top * 1.25 / h) ** .5
        e = K._instance(mid, src, mn, mx, x, -z, ground(x, z) - .05, rnd(0, 360), s)


def hedge():
    H, Wd = D["HEDGE"]["h"], D["HEDGE"]["w"]
    names = ["shrub_02", "searsia_lucida"]
    for path in D["HEDGE"]["paths"]:
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            L = math.hypot(bx - ax, bz - az)
            dx, dz = (bx - ax) / L, (bz - az) / L
            nx, nz = -dz, dx
            # miolo escuro (sem buracos de luz) e arbustos por fora, em duas fileiras
            c = (W(ax, az) + W(bx, bz)) / 2
            K.obox("miolo", (c.x, c.y, c.z + H * .36), (L + .6, Wd * .4, H * .72), (0, 0, math.atan2(-dz, dx)), M["hedgecore"], bevel=0)
            t = 0.0
            while t < L:
                for row in (-1, 1):
                    off = row * Wd * .26 + rnd(-.1, .1)
                    x, z = ax + dx * t + nx * off, az + dz * t + nz * off
                    mid = random.choice(names)
                    vs = K.model_variants(mid, leaf_tint)
                    k = random.randrange(len(vs))
                    src, mn, mx = vs[k]
                    hgt = H * rnd(.92, 1.08)
                    s = hgt / (mx.z - mn.z)
                    e = K._instance(mid, src, mn, mx, x, -z, ground(x, z) - .1, rnd(0, 360), s)
                    wid = max(mx.x - mn.x, mx.y - mn.y) * s
                    k2 = (Wd * 1.15) / max(wid, .1)
                    e.scale = (s * k2, s * k2, s)
                t += .8


def palms():
    img = os.path.join(REPO, "src", "assets", "site", "palma.webp")
    fm = alpha_mat("folha_coqueiro", img, tint=(.85, .95, .75), translucent=.35)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    segs, Ln, Wd = 12, 3.6, 1.05

    def f(t):
        return Vector((t * Ln, 0, .55 * t * Ln * (1 - t) - .55 * t * t * Ln * .55))
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a, b = f(t0), f(t1)
        for sd in (-1, 1):
            ea, eb = a + Vector((0, sd * Wd / 2, -.22 * Wd)), b + Vector((0, sd * Wd / 2, -.22 * Wd))
            v = 0 if sd < 0 else 1
            vs = [bm.verts.new(p) for p in (a, b, eb, ea)]
            fc = bm.faces.new(vs)
            for lp, uv in zip(fc.loops, [(t0, .5), (t1, .5), (t1, v), (t0, v)]):
                lp[uvl].uv = uv
    me = bpy.data.meshes.new("folha")
    bm.to_mesh(me)
    me.materials.append(fm)
    bark = tmat("tronco_coqueiro", "brown_planks_03", tint=lin("#a99b85"), sat=.4)
    for i, (x, z) in enumerate(D["PALMS"]):
        y, h = ground(x, z), rnd(4.5, 7.0)
        lean = Vector((rnd(-.4, .4), rnd(-.4, .4), 0))
        top = Vector((x, -z, y + h)) + lean
        K.tube("estipe", Vector((x, -z, y)), top, .19, bark, 10)
        for k in range(16):
            up = k < 4
            o = bpy.data.objects.new("folha", me)
            K.link(o)
            o.location = top
            o.rotation_euler = (0, -(rnd(.7, 1.05) if up else rnd(-.05, .45)), k / 16 * 2 * math.pi * 3.1 + rnd(-.2, .2))
            o.rotation_mode = "XYZ"
            sc = 1.35 * (rnd(.6, .8) if up else rnd(.85, 1.15))
            o.scale = (sc, sc, sc)


# ---------------------------------------------------------------- céu, câmera
def world():
    w = bpy.data.worlds.new("ceu")
    scene.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    env = N.new("ShaderNodeTexEnvironment")
    env.image = image(K.ASSETS["kloofendal_48d_partly_cloudy_puresky"])
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, float(OPTS.get("skyrot", 200)) * DEG)
    L.new(N.new("ShaderNodeTexCoord").outputs["Generated"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = N["Background"]
    bg.inputs["Strength"].default_value = float(OPTS.get("sky", 1.0))
    L.new(env.outputs["Color"], bg.inputs["Color"])


# voo do drone: (segundo, posição da câmera, alvo, lente) em coordenadas da maquete (x, z, altura acima do chão)
FLIGHT = [
    (0.0, (-195, -2, 58), (-110, -6, 2), 30),
    (5.0, (-128, -6, 34), (-62, -40, 3), 30),
    (9.0, (-92, -16, 36), (-53, -50, 2), 34),
    (13.0, (-42, -6, 44), (-8, -42, 3), 32),
    (16.5, (12, -4, 58), (-24, 46, 0), 30),
    (19.5, (36, 22, 72), (60, 40, 0), 30),
    (22.0, (95, 150, 165), (0, -10, 0), 26),
]


def flight_camera():
    cam = K.camera("drone", (0, 0, 50), (0, 0, 0), 30)
    tgt = bpy.data.objects.new("alvo", None)
    K.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    cam.rotation_euler = (0, 0, 0)
    for t, p, a, lens in FLIGHT:
        f = 1 + round(t * FPS)
        cam.location = W(p[0], p[1], p[2])
        tgt.location = W(a[0], a[1], a[2])
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    for ob in (cam, tgt, cam.data):
        ad = ob.animation_data
        if ad and ad.action:
            for fc in getattr(ad.action, "fcurves", []):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    scene.camera = cam
    scene.frame_start, scene.frame_end = 1, 1 + SECONDS * FPS
    scene.render.fps = FPS
    cam.data.dof.use_dof = False
    return cam


# ---------------------------------------------------------------- montagem e render
terrain()
construcoes()
if OPTS.get("glb"):
    # Para o site (Three.js): as construções num GLB, uma malha por material, sem terreno nem vegetação.
    # O site aplica as texturas por projeção triplanar em metros (como na Unreal), então não vão UVs nem imagens.
    dest = os.path.join(REPO, "public", "modelo")
    os.makedirs(dest, exist_ok=True)
    for ob in list(bpy.data.objects):
        if ob.type != "MESH" and ob.type != "CURVE":
            continue
        if ob.name.startswith(("terreno", "entorno")) or "gazania" in ob.name.lower() or not ob.visible_get():
            bpy.data.objects.remove(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in list(bpy.context.view_layer.objects):
        if ob.type in {"CURVE", "MESH"}:
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    # tira hierarquia (grupos) mantendo a posição, e separa objetos de vários materiais
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            mw = ob.matrix_world.copy()
            pai = ob.parent
            if pai and "topo" in pai:      # UV = altura acima do piso e distância do beiral (÷ 8): sujeira e sombra da parede
                z0 = pai.matrix_world.translation.z + .15
                uv = ob.data.uv_layers[0] if ob.data.uv_layers else ob.data.uv_layers.new(name="UVMap")
                for lp in ob.data.loops:
                    z = (mw @ ob.data.vertices[lp.vertex_index].co).z - z0
                    uv.data[lp.index].uv = (min(1, max(.001, z / 8)), 1 - min(1, max(.001, (pai["topo"] - .15 - z) / 8)))
                ob["alt"] = 1
            ob.parent = None
            ob.matrix_world = mw
    for ob in [o for o in bpy.data.objects if o.type != "MESH"]:
        bpy.data.objects.remove(ob)
    for ob in list(bpy.data.objects):
        if len(ob.data.materials) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.separate(type="MATERIAL")
            bpy.ops.object.mode_set(mode="OBJECT")
    grupos = {}
    for ob in list(bpy.data.objects):
        if ob.type != "MESH" or not ob.data.polygons:
            bpy.data.objects.remove(ob)
            continue
        mat = ob.data.materials[0] if ob.data.materials else None
        grupos.setdefault((mat.name if mat else "sem_material") + ("__c2" if ob.get("corte") else ""), []).append(ob)
    for nome, obs in grupos.items():
        bpy.ops.object.select_all(action="DESELECT")
        for ob in obs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if nome.startswith(("reboco", "tijolo", "parede_madeira")):   # peças fora das casas (muros, canil): UV zerado
            for ob in obs:
                if "alt" not in ob:
                    uv = ob.data.uv_layers[0] if ob.data.uv_layers else ob.data.uv_layers.new(name="UVMap")
                    uv.data.foreach_set("uv", [0.0, 1.0] * len(uv.data))
                ob.data.uv_layers[0].name = "UVMap"
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        ob.name = ob.data.name = re.sub(r"\.\d+$", "", nome)
        # só a placa usa UV de imagem; nas paredes o UV leva as alturas (ver acima); o resto vai sem
        while len(ob.data.uv_layers) and not nome.startswith(("placa", "reboco", "tijolo", "parede_madeira")):
            ob.data.uv_layers.remove(ob.data.uv_layers[0])
        for a in list(ob.data.color_attributes):
            ob.data.color_attributes.remove(a)
    # materiais simples com o mesmo nome: o site troca cada um pelo material PBR dele
    for m in list(bpy.data.materials):
        if m.users:
            m.use_nodes = False
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print("GLB", len(grupos), "materiais", tris, "faces", flush=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(dest, "construcoes.glb"), export_format="GLB",
                              export_texcoords=True, export_normals=True, export_materials="EXPORT",
                              export_apply=True, export_yup=True, export_cameras=False, export_lights=False,
                              export_image_format="NONE")
    sys.exit(0)
if OPTS.get("fbx"):
    # Para o Unreal: só a estrutura (terreno, casas, muros, portões) em FBX; vegetação vai como posições,
    # para o Unreal plantar com assets Megascans (cerca viva, árvores, palmeiras).
    dest = os.path.join(WORK, "unreal")
    os.makedirs(dest, exist_ok=True)
    # curvas e malhas com modificadores viram malha de verdade; o Unreal recusa malhas sem polígonos
    bpy.ops.object.select_all(action="DESELECT")
    for ob in list(bpy.context.view_layer.objects):
        if ob.type in {"CURVE", "MESH"} and ob.visible_get():
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    for ob in list(bpy.data.objects):
        if ob.type == "MESH" and not ob.data.polygons:
            bpy.data.objects.remove(ob)
    print("OBJETOS", len([o for o in bpy.data.objects if o.type == "MESH"]), flush=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(dest, "chacara_estrutura.fbx"), object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE",
                             use_mesh_modifiers=True, path_mode="COPY", embed_textures=False)

    def pt(x, z, y=0.0):
        p = W(x, z, y)
        return [round(p.x, 3), round(p.y, 3), round(p.z, 3)]

    hedge_pts = []
    for path in D["HEDGE"]["paths"]:
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            n = max(1, int(math.hypot(bx - ax, bz - az) / 1.2))
            hedge_pts += [pt(ax + (bx - ax) * i / n, az + (bz - az) * i / n) + [round(math.atan2(-(bz - az), bx - ax), 4)]
                          for i in range(n)]
    veg = {"units": "m, eixos do Blender (X=x, Y=-z, Z=cima)",
           "trees": [pt(t[0], t[1]) + [t[2]] for t in D["site"]["trees"]],
           "palms": [pt(x, z) for x, z in D["PALMS"]],
           "hedge": {"h": D["HEDGE"]["h"], "w": D["HEDGE"]["w"], "points": hedge_pts},
           "lot": LOT}
    json.dump(veg, open(os.path.join(dest, "vegetacao.json"), "w"), separators=(",", ":"))
    print("FBX", dest, len(veg["trees"]), "arvores", len(hedge_pts), "pontos de cerca", flush=True)
    sys.exit(0)
if not OPTS.get("notrees"):
    trees()
hedge()
palms()
world()
flight_camera()
scene.render.film_transparent = False
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 16
scene.render.use_persistent_data = True
out = os.path.join(WORK, OPTS.get("out", "frames"))
os.makedirs(out, exist_ok=True)
if OPTS.get("blend"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "chacara.blend"))
if OPTS.get("cam"):   # --cam x,y,z,tx,ty,tz,lens em coordenadas da maquete (y acima do chão); um quadro só
    v = [float(a) for a in str(OPTS["cam"]).split(",")]
    cam = scene.camera
    for c_ in list(cam.constraints):
        cam.constraints.remove(c_)
    cam.animation_data_clear()
    cam.location = W(v[0], v[2], v[1])
    d_ = W(v[3], v[5], v[4]) - cam.location
    cam.rotation_euler = d_.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = v[6]
    scene.render.filepath = os.path.join(out, OPTS.get("name", "cam") + ".png")
    bpy.ops.render.render(write_still=True)
    print("STILL", scene.render.filepath, flush=True)
elif OPTS.get("stills"):
    for fr in [int(v) for v in str(OPTS["stills"]).split(",")]:
        scene.frame_set(fr)
        scene.render.filepath = os.path.join(out, f"still_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("STILL", scene.render.filepath, flush=True)
elif OPTS.get("film"):
    step = int(OPTS.get("step", 1))
    for fr in range(scene.frame_start, scene.frame_end + 1, step):
        path = os.path.join(out, f"f_{fr:04d}.png")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        scene.frame_set(fr)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", fr, flush=True)
