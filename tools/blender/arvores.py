"""Árvores da maquete a partir de árvores ESCANEADAS (Poly Haven, CC0).

Cada árvore real tem 1 a 4 milhões de triângulos. Aqui: tronco e galhos viram malha reduzida; as folhas são agrupadas em
ramos e cada ramo vira 2 cartões cruzados com a FOTO (render) de um ramo da própria árvore.

blender -b --factory-startup -P tools/blender/arvores.py -- <pasta polyhaven/modelos> <saida> <especie>
Saída: <especie>.npz (cartões), <especie>_galhos.npz (malha) e <especie>_ramo{0..3}.png
"""
import sys, os, math
import bpy
import numpy as np
from mathutils import Matrix, Vector

SRC, OUT, NOME = sys.argv[sys.argv.index("--") + 1:][:3]
ESPECIES = {"tree_small_02": dict(k=190, galhos=2400, corte=.13), "island_tree_02": dict(k=200, galhos=2400),
            "island_tree_01": dict(k=230, galhos=2600)}
CFG = ESPECIES[NOME]
rng = np.random.default_rng(7)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, NOME, f"{NOME}_2k.gltf"))
ob = next(o for o in bpy.data.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
nv, nf = len(me.vertices), len(me.polygons)
co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
mi = np.empty(nf, np.int32); me.polygons.foreach_get("material_index", mi)
nl = len(me.loops)
lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
ls = np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", ls)
folha = next(i for i, m in enumerate(me.materials) if "leaves" in m.name)

# ilhas (folhas soltas) por propagação do menor índice
ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
par = np.arange(nv)
for _ in range(200):
    a = np.minimum(par[ev[:, 0]], par[ev[:, 1]])
    b = par.copy()
    np.minimum.at(par, ev[:, 0], a); np.minimum.at(par, ev[:, 1], a)
    par = par[par]
    if (b == par).all():
        break
vf = lv[ls]                      # um vértice de cada face
fi = par[vf]                     # ilha da face
_, inv = np.unique(fi, return_inverse=True)
fc = co[vf]
eh = mi == folha
# pontos das folhas: centro de cada ilha; ilha grande demais (ramo inteiro) entra por faces
pts = fc[eh]
sub = pts[rng.choice(len(pts), min(60000, len(pts)), replace=False)]
K = CFG["k"]
c = sub[rng.choice(len(sub), K, replace=False)]
for _ in range(14):
    lab = np.concatenate([((s[:, None] - c[None]) ** 2).sum(2).argmin(1) for s in np.array_split(sub, 30)])
    for i in range(K):
        if (lab == i).any():
            c[i] = sub[lab == i].mean(0)
cheio = np.bincount(lab, minlength=K)
centro = np.array([*np.median(sub[:, :2], 0), np.percentile(sub[:, 2], 35)])
H = co[:, 2].max()
print("##", NOME, "clusters", K, "altura", H, flush=True)


def eixos(p, c0):
    """up = para fora da copa; n = eixo mais fino do ramo, perpendicular a up."""
    up = c0 - centro; up = up / np.linalg.norm(up)
    q = p - p.mean(0); q = q - np.outer(q @ up, up)
    w, v = np.linalg.eigh(q.T @ q)
    n = v[:, 1]                    # v[:,0] ~ up (variância nula)
    n = n - up * (n @ up); n /= np.linalg.norm(n)
    return up, n, np.cross(up, n)


card = []
for i in range(K):
    p = sub[lab == i]
    if len(p) < 12:
        continue
    up, n, r = eixos(p, c[i])
    d = p - c[i]
    hu, hr, hn = (np.percentile(np.abs(d @ e), 96) for e in (up, r, n))
    card.append([*c[i], *up, *n, *r, hu, hr, hn, cheio[i]])
card = np.array(card)
np.savez(os.path.join(OUT, NOME + ".npz"), card=card, centro=centro, H=H,
         raio=np.percentile(np.hypot(*(sub[:, :2] - centro[:2]).T), 97), base=np.percentile(sub[:, 2], 3), topo=np.percentile(sub[:, 2], 99.5))

# ---- fotos de 4 ramos cheios, com sombra suave entre as folhas ----
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.use_denoising = False
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception as e:
    print("cpu", e)
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = 640
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
for im in bpy.data.images:      # a borda preta em volta das folhas na foto vira a cor da folha vizinha
    if "leaves_diff" not in im.name or not im.size[0]:
        continue
    w = im.size[0]
    a = np.empty(w * w * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(w, w, 4)
    ok = (a[..., :3].max(2) > .13).astype(np.float32)
    # encolhe 2 px para não aproveitar a borda já misturada com preto
    for _ in range(2):
        ok = np.minimum.reduce([ok, np.roll(ok, 1, 0), np.roll(ok, -1, 0), np.roll(ok, 1, 1), np.roll(ok, -1, 1)])
    niv = [(a[..., :3] * ok[..., None], ok)]
    while niv[-1][1].shape[0] > 4:
        c0, k0 = niv[-1]; n2 = k0.shape[0] // 2
        niv.append((c0.reshape(n2, 2, n2, 2, 3).sum((1, 3)), k0.reshape(n2, 2, n2, 2).sum((1, 3))))
    cor = niv[-1][0] / np.maximum(niv[-1][1], 1e-6)[..., None]
    for c0, k0 in niv[-2::-1]:
        cor = cor.repeat(2, 0).repeat(2, 1)
        cor = np.where(k0[..., None] > 0, c0 / np.maximum(k0, 1e-6)[..., None], cor)
    a[..., :3] = cor; im.pixels.foreach_set(a.ravel()); im.update()
_u, _inv = np.unique(fi, return_inverse=True)
_mn = np.full((len(_u), 3), 1e9); _mx = -_mn
np.minimum.at(_mn, _inv, fc); np.maximum.at(_mx, _inv, fc)
extf = np.linalg.norm(_mx - _mn, axis=1)[_inv]
_cen = ((_mn + _mx) / 2)[_inv]          # centro da ilha (a folha entra ou sai inteira)
tronco = np.array(["branches" not in m.name and "leaves" not in m.name for m in me.materials])
for m in me.materials:
    nt = m.node_tree
    bs = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission"); ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .8
    ao.inputs["Distance"].default_value = H * .035
    src = bs.inputs["Base Color"].links
    if src:
        nt.links.new(src[0].from_socket, mx.inputs[6])
    nt.links.new(ao.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
# melhores: cheios e de tamanho parecido com a mediana, espalhados
tam = np.maximum(card[:, 12], card[:, 13])
nota = card[:, 15] / card[:, 15].max() - np.abs(tam / np.median(tam) - 1)
ordem = np.argsort(-nota)
esc = []
for i in ordem:
    if all(np.linalg.norm(card[i, :3] - card[j, :3]) > H * .16 for j in esc):
        esc.append(i)
    if len(esc) == 4:
        break
full = me
for j, i in enumerate(esc):
    p0, up, n, r = card[i, :3], card[i, 3:6], card[i, 6:9], card[i, 9:12]
    half = max(card[i, 12:14]) * 1.18
    # só as faces do ramo: ilhas cujo centro cai na elipse
    d = _cen - p0
    x, y = d @ r, d @ up
    ang = np.arctan2(y, x); fa = rng.uniform(0, 6.28, 4)
    # contorno irregular, com pontas de ramo saindo: nada de recorte redondo
    borda = .66 + .15 * np.sin(ang * 3 + fa[0]) + .1 * np.sin(ang * 5 + fa[1]) + .08 * np.sin(ang * 9 + fa[2])
    sorte = np.random.default_rng(j).random(len(_u))[_inv]
    dentro = (np.hypot(x, y) < half * (borda + .12 * sorte)) & (np.abs(d @ n) < half * .8)
    sel = np.where(dentro & (eh | (~tronco[mi] & (extf < half * .9))))[0]
    lt = np.empty(nf, np.int32); full.polygons.foreach_get("loop_total", lt)
    F = [lv[ls[f]:ls[f] + lt[f]].tolist() for f in sel]
    uvs = np.empty(nl * 2, np.float32); full.uv_layers[0].data.foreach_get("uv", uvs); uvs = uvs.reshape(-1, 2)
    used, idx = np.unique(np.concatenate(F), return_inverse=True)
    m2 = bpy.data.meshes.new("ramo"); k = 0; FF = []
    for f in F:
        FF.append(idx[k:k + len(f)].tolist()); k += len(f)
    m2.from_pydata(co[used].tolist(), [], FF)
    for m in full.materials:
        m2.materials.append(m)
    m2.polygons.foreach_set("material_index", mi[sel])
    ul = m2.uv_layers.new(name="UVMap")
    ul.data.foreach_set("uv", np.concatenate([uvs[ls[f]:ls[f] + lt[f]] for f in sel]).ravel())
    m2.update()
    o2 = bpy.data.objects.new("ramo", m2); sc.collection.objects.link(o2)
    ob.hide_render = True
    R = Matrix((r.tolist(), up.tolist(), np.cross(r, up).tolist())).transposed()
    cam.matrix_world = Matrix.Translation(Vector(p0) + R.col[2] * H) @ R.to_4x4()
    cam.data.ortho_scale = half * 2; cam.data.clip_end = H * 3; cam.data.clip_start = .001
    sc.render.filepath = os.path.join(OUT, f"{NOME}_ramo{j}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o2)
    print("## ramo", j, len(sel), flush=True)

# ---- tronco e galhos em malha reduzida ----
gal = np.where(~eh)[0]
# descarta gravetos: mantém as ilhas maiores até cobrir as que têm extensão > 5% da altura
ig = fi[gal]
u, inv = np.unique(ig, return_inverse=True)
mn = np.full((len(u), 3), 1e9); mx_ = np.full((len(u), 3), -1e9)
np.minimum.at(mn, inv, fc[gal]); np.maximum.at(mx_, inv, fc[gal])
ext = np.linalg.norm(mx_ - mn, axis=1)
gal = gal[(ext > H * CFG.get('corte', .06))[inv]]
lt = np.empty(nf, np.int32); full.polygons.foreach_get("loop_total", lt)
F = [lv[ls[f]:ls[f] + lt[f]].tolist() for f in gal]
used, idx = np.unique(np.concatenate(F), return_inverse=True)
FF = []; k = 0
for f in F:
    FF.append(idx[k:k + len(f)].tolist()); k += len(f)
m3 = bpy.data.meshes.new("galhos"); m3.from_pydata(co[used].tolist(), [], FF); m3.update()
g = bpy.data.objects.new("galhos", m3); sc.collection.objects.link(g)
bpy.ops.object.select_all(action="DESELECT"); g.select_set(True); bpy.context.view_layer.objects.active = g
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=H * .0004); bpy.ops.object.mode_set(mode="OBJECT")
res = {}
for nome, alvo in (("hi", CFG["galhos"]), ("lo", CFG["galhos"] // 4)):
    md = g.modifiers.new("d", "DECIMATE"); md.ratio = min(1, alvo / max(1, sum(len(p.vertices) - 2 for p in g.data.polygons))); md.use_collapse_triangulate = True
    ev_ = g.evaluated_get(bpy.context.evaluated_depsgraph_get()); mm = ev_.to_mesh(); mm.calc_loop_triangles()
    v = np.empty(len(mm.vertices) * 3, np.float32); mm.vertices.foreach_get("co", v)
    t = np.empty(len(mm.loop_triangles) * 3, np.int32); mm.loop_triangles.foreach_get("vertices", t)
    no = np.empty(len(mm.vertices) * 3, np.float32); mm.vertices.foreach_get("normal", no)
    res[nome + "_v"], res[nome + "_t"], res[nome + "_n"] = v.reshape(-1, 3), t.reshape(-1, 3), no.reshape(-1, 3)
    print("## galhos", nome, len(t) // 3, flush=True)
    ev_.to_mesh_clear(); g.modifiers.remove(md)
np.savez(os.path.join(OUT, NOME + "_galhos.npz"), **res)
