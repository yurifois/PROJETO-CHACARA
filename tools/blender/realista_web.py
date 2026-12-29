"""Leva um pedaço da cena realista (chacara.blend) para a maquete ao vivo: malha leve, cor e luz ambiente gravadas em textura.
  blender -b chacara.blend -P tools/blender/realista_web.py -- --nome casa1 --caixa -90,-98,-28,-22 --fora <pasta>
Sai em <pasta>: <nome>.glb, <nome>_{casa,piso}_{cor,luz}.png, <nome>_chao_luz.png, <nome>.json (relevo, coqueiros, plantas)
O sol direto NÃO é gravado: fica ao vivo, com sombra; o que se grava é a luz do céu e a que rebate nas superfícies."""
import base64, json, math, os, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]
O = {a[i][2:]: a[i + 1] for i in range(0, len(a), 2)}
NOME, FORA = O["nome"], O["fora"]; os.makedirs(FORA, exist_ok=True)
X0, Z0, X1, Z1 = [float(v) for v in O["caixa"].split(",")]            # relevo, coqueiros e plantas
A0, B0, A1, B1 = [float(v) for v in O["objetos"].split(",")]           # construções: caixa menor, sem cortar nada ao meio
s = bpy.context.scene; T0 = time.time()
def diz(*t): print("WEB", round(time.time() - T0), *t, flush=True)
base = lambda n: n.split(".")[0]
SOLTO = {"vidro", "vidro_escuro", "vidro_varanda", "agua_real", "inox", "telha", "telha_desbotada", "zinco_claro", "zinco_ferrugem", "fibrocimento", "zinco_azul", "telha_laranja", "plastico_estufa", "tela", "tela_sombra"}
PLANTAS = {"periwinkle_plant", "flower_heliophila", "flower_ursinia", "dandelion_01", "searsia_lucida", "shrub_03", "shrub_02"}
FORA_MALHA = {"grama", "telha", "terreno_perto", "morros", "entorno", "fronde", "cumeeira", "espigao", "miolo"}
PISO = {"muro_massa", "muro_capa", "lajes", "rejunte", "casco", "pedra_borda", "arrimo", "lajes_caminho", "meio_fio", "terra", "canteiro_redondo", "calcada", "piso", "soleira", "tampa", "espreg", "esteio_chuveiro"}
if O.get("fase") not in ("assa", "glb"):
    # ---- separa os objetos da área
    grupos = {"casa": [], "piso": [], "solto": []}; coco = {"estipe": [], "coco": []}; frondes = []; plantas = {}
    def centro(o): return o.matrix_world @ (sum((Vector(b) for b in o.bound_box), Vector()) / 8)
    for o in list(s.objects):
        n = base(o.name)
        if n in PLANTAS or any(n.startswith(p) for p in PLANTAS):
            c = o.matrix_world.translation
            if X0 < c.x < X1 and max(Z0, -92) < -c.y < Z1 and o.parent is None: plantas.setdefault(n, []).append(o)
            continue
        if o.type not in ("MESH", "CURVE") or n.startswith("src_"): continue      # canos (escadinha) são curvas
        c = centro(o)
        if not (X0 < c.x < X1 and Z0 < -c.y < Z1): continue
        if n == "fronde": frondes.append(o); continue
        if n in coco: coco[n].append(o); continue
        if not (A0 < c.x < A1 and B0 < -c.y < B1): continue
        if n in FORA_MALHA or not o.data.materials or "tree" in n or "jacaranda" in n: continue
        mats = {base(m.name) for m in o.data.materials if m}
        if o.hide_render and not n.startswith(("telhado", "cobertura")): continue
        grupos["solto" if mats <= SOLTO else "piso" if n in PISO else "casa"].append(o)
    diz({k: len(v) for k, v in grupos.items()}, {k: len(v) for k, v in plantas.items()}, len(frondes))
    for o in s.objects:
        for m in o.modifiers:
            if m.type == "BEVEL": m.segments = 1
    dg = bpy.context.evaluated_depsgraph_get()
    def junta(nome, objs, dec=None):
        """Uma malha só, no mundo, com os materiais remapeados (sem ligar peça por peça na cena, que é lento)."""
        mats, partes = [], []
        for o in objs:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
            if o.matrix_world.determinant() < 0: me.flip_normals()
            if base(o.name) == "casco": me.flip_normals()          # a face de fora da fibra estava virada para dentro
            ms = [m for m in me.materials if m]
            for m in ms:
                if m not in mats: mats.append(m)
            ix = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", ix)
            mp = np.array([mats.index(m) if m else 0 for m in me.materials] or [0]); me.polygons.foreach_set("material_index", mp[np.minimum(ix, len(mp) - 1)].astype(np.int32))
            partes.append((dec or {}).get(base(o.name), 1)); partes[-1] = (partes[-1], me)
        bm = bmesh.new()
        for r in sorted({r for r, _ in partes}):
            b2 = bmesh.new()
            for r_, me in partes:
                if r_ == r: b2.from_mesh(me)
            m2 = bpy.data.meshes.new("p"); b2.to_mesh(m2); b2.free()
            for m in mats: m2.materials.append(m)
            if r < 1:
                c_ = bpy.data.scenes.get("dec") or bpy.data.scenes.new("dec"); t_ = bpy.data.objects.new("tmp", m2); c_.collection.objects.link(t_); d_ = t_.modifiers.new("d", "DECIMATE"); d_.ratio = r

                with bpy.context.temp_override(scene=c_, view_layer=c_.view_layers[0]): m2 = bpy.data.meshes.new_from_object(t_.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                bpy.data.objects.remove(t_)
            bm.from_mesh(m2)
        me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
        for m in mats: 
            if m.name not in me.materials: me.materials.append(m)
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name="UVMap")
        n = bpy.data.objects.new("web_" + nome, me); s.collection.objects.link(n); return n
    J = {k: junta(k, v, {"arrimo": .3}) for k, v in grupos.items() if v}
    if frondes: J["coqueiro"] = junta("coqueiro", coco["estipe"] + coco["coco"], {"estipe": .22, "coco": .2}) if coco["estipe"] else None
    J = {k: v for k, v in J.items() if v}
    for k, v in grupos.items():
        for o in v: o.hide_render = True          # as juntas entram no lugar
    for v in coco.values():
        for o in v: o.hide_render = True
    for o in s.objects:
        if base(o.name) in ("grama", "gramal"): o.hide_render = True
    if "solto" in J: J["solto"].hide_render = True
    for o in grupos["solto"]:                       # vidro e água continuam na luz; telhado liso continua escondido (há telhas)
        if not base(o.name).startswith(("telhado", "cobertura")): o.hide_render = False
    diz("juntas", {k: len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in J.items()})
    # ---- relevo: recorta o terreno na área e refaz com UV plano
    t = bpy.data.objects["terreno_perto"]; nv = len(t.data.vertices)
    co = np.empty(nv * 3, np.float32); t.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    nx = int(np.argmax(np.abs(np.diff(co[:, 1])) > .01)) + 1; nz = nv // nx; G = co.reshape(nz, nx, 3)
    i0, i1 = np.searchsorted(G[0, :, 0], (X0, X1)); j0, j1 = np.searchsorted(-G[:, 0, 1], (Z0, Z1)); R = G[j0:j1 + 1, i0:i1 + 1]
    rz, rx = R.shape[:2]; V = R.reshape(-1, 3)
    F = [(j * rx + i, (j + 1) * rx + i, (j + 1) * rx + i + 1, j * rx + i + 1) for j in range(rz - 1) for i in range(rx - 1)]
    me = bpy.data.meshes.new("chao_web"); me.from_pydata(V.tolist(), [], F); me.materials.append(t.data.materials[0])
    u = me.uv_layers.new(name="UVMap"); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    uv = np.stack(((vi % rx) / (rx - 1), 1 - (vi // rx) / (rz - 1)), 1).astype(np.float32); u.data.foreach_set("uv", uv.ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
    ch = bpy.data.objects.new("web_chao", me); s.collection.objects.link(ch); J["chao"] = ch
    bm = bmesh.new(); bm.from_mesh(t.data)
    ax, bx, ay, by = R[0, 0, 0] + .01, R[0, -1, 0] - .01, -Z1, -Z0
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if ax < f.calc_center_median().x < bx and R[-1, 0, 1] < f.calc_center_median().y < R[0, 0, 1]], context="FACES"); bm.to_mesh(t.data); bm.free()
    diz("chao", rx, rz)
    # ---- tira as faces que ninguém vê (dentro das paredes, embaixo do piso): sobra textura para o que aparece
    from mathutils.bvhtree import BVHTree
    import random
    def oculta(alvos, tampas):
        VV, FF = [], []
        for o in tampas:
            k0 = len(VV); VV += [tuple(v.co) for v in o.data.vertices]; FF += [tuple(k0 + i for i in p.vertices) for p in o.data.polygons]
        B = BVHTree.FromPolygons(VV, FF); r = random.Random(1); D_ = []
        while len(D_) < 40:
            v = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.15, 1)))
            if .1 < v.length < 1: D_.append(v.normalized())
        for o in alvos:
            bm = bmesh.new(); bm.from_mesh(o.data); lixo = []
            for f in bm.faces:
                n, c_ = f.normal, f.calc_center_median(); pts = [c_] + [c_.lerp(v.co, .85) for v in f.verts]
                if not any(n.dot(d) > .04 and B.ray_cast(q + n * .004, d, 7)[0] is None for d in D_ for q in pts): lixo.append(f)
            n0 = len(bm.faces); bmesh.ops.delete(bm, geom=lixo, context="FACES"); bm.to_mesh(o.data); bm.free(); diz("visiveis", o.name, n0, "->", len(o.data.polygons))
    tl = [o for o in grupos["solto"] if base(o.name).startswith(("telhado", "cobertura"))]
    tampa_ = []
    for o in tl:
        m_ = o.data.copy(); m_.transform(o.matrix_world); tampa_.append(bpy.data.objects.new("tampa_", m_))
    oculta([J[k] for k in ("casa", "piso") if k in J], [J[k] for k in ("casa", "piso") if k in J] + [ch] + tampa_)
    # ---- UV das juntas
    for k in [q for q in ("casa", "piso") if q in J]:
        o = J[k]; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0012, area_weight=.0, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT"); diz("uv", k)
    M4 = lambda m: [round(float(m[i][j]), 4) for j in range(4) for i in range(3)]
    pl = {}
    for k, L in plantas.items():
        pl[k] = []
        for o in L:
            t_ = o.matrix_world.translation; objs = [o] if o.type == "MESH" else (list(o.instance_collection.all_objects) if o.instance_collection else [])
            hs = [(o.matrix_world @ (Matrix() if o.type == "MESH" else x.matrix_world) @ Vector(b)).z for x in objs if x.type == "MESH" for b in x.bound_box]
            pl[k].append([round(t_.x, 2), round(-t_.y, 2), round(t_.z, 2), round((max(hs) - t_.z) if hs else 0, 2)])
    json.dump({"caixa": [float(R[0, 0, 0]), float(-R[0, 0, 1]), float(R[0, -1, 0]), float(-R[-1, 0, 1])], "nx": rx, "nz": rz,
        "y": base64.b64encode(np.round(R[:, :, 2] * 1000).astype("<i2").tobytes()).decode(), 
        "frondes": [[int(base(o.data.name).replace("fronde", "") or 0), *M4(o.matrix_world)] for o in frondes], "plantas": pl}, open(os.path.join(FORA, NOME + "_dados.json"), "w"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FORA, NOME + "_prep.blend"), compress=False); diz("preparado"); sys.exit(0)
J = {k: bpy.data.objects["web_" + k] for k in ("casa", "piso", "solto", "coqueiro", "chao") if "web_" + k in bpy.data.objects}
if O["fase"] == "assa":
    for m in {sl.material for o in J.values() for sl in o.material_slots if sl.material}:   # metal grava preto na cor difusa: vira pintura fosca
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and not n.inputs["Metallic"].is_linked: n.inputs["Metallic"].default_value = 0
    # ---- luz igual à do site: mesma direção do sol; céu sem o disco do sol
    so = bpy.data.objects["sol"]
    W_, L_ = s.world.node_tree.nodes, s.world.node_tree.links; bg = W_["Background"]; src = bg.inputs["Color"].links[0].from_socket
    mn = W_.new("ShaderNodeVectorMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = (3, 3, 3); L_.new(src, mn.inputs[0]); L_.new(mn.outputs[0], bg.inputs["Color"])
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    c = s.cycles; s.render.engine = "CYCLES"; c.device = "GPU"; c.use_adaptive_sampling = False; s.render.use_persistent_data = True
    s.render.use_simplify = True; c.texture_limit_render = "1024"; s.render.bake.margin = 12; s.render.bake.margin_type = "EXTEND"
    def alvo(o, im):
        for sl in o.material_slots:
            if not sl.material: continue
            N = sl.material.node_tree.nodes; q = N.get("ALVO") or N.new("ShaderNodeTexImage"); q.name = "ALVO"; q.image = im; N.active = q
            for x in N: x.select = x == q
    def assa(k, tipo, px, sm, passes, sol=True):
        o = J[k]; im = bpy.data.images.new(f"{k}_{tipo}", px, px, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; alvo(o, im)
        c.samples = sm; so.hide_render = not sol
        bpy.ops.object.select_all(action="DESELECT"); o.hide_render = False; o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, use_clear=True)
        v = np.empty(px * px * 4, np.float32); im.pixels.foreach_get(v); bpy.data.images.remove(im); diz("assou", k, tipo); return v.reshape(px, px, 4)[:, :, :3]
    def grava(nome, v):
        h, w = v.shape[:2]; im = bpy.data.images.new(nome, w, h, float_buffer=False); im.colorspace_settings.name = "Non-Color"
        v = np.clip(v, 0, 1); v = np.where(v < .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
        im.pixels.foreach_set(np.concatenate((v, np.ones((h, w, 1), np.float32)), 2).astype(np.float32).ravel())
        im.filepath_raw = os.path.join(FORA, nome + ".png"); im.file_format = "PNG"; im.save()
    q = float(O.get("q", 1)); LUZ = {}
    for k, pc, pl in (("casa", int(O.get("px", 4096)), 1024), ("piso", int(O.get("px", 4096)), 1024), ("chao", 0, 1024)):
        if k not in J: continue
        if pc: grava(f"{NOME}_{k}_cor", assa(k, "cor", pc, 24, {"COLOR"}))
        v = assa(k, "ind", pl, int(384 * q), {"INDIRECT"}) + assa(k, "ceu", pl, int(384 * q), {"DIRECT"}, sol=False)
        np.save(os.path.join(FORA, f"{NOME}_{k}_luz.npy"), v); LUZ[k] = [float(np.percentile(v, x)) for x in (5, 50, 95, 99.5)]; diz("luz", k, LUZ[k])
        grava(f"{NOME}_{k}_luz", v / 2.0)              # escala: 1.0 na textura = 2.0 de luz
    json.dump(LUZ, open(os.path.join(FORA, NOME + "_luz.json"), "w"))
# ---- malhas
bpy.ops.object.select_all(action="DESELECT")
CAT = {**dict.fromkeys(("parede_madeira", "esteio", "esteio_velho", "porta", "ripa_solta", "madeira", "tabuas"), "madeira"), **dict.fromkeys(("reboco_white", "persiana", "embasamento", "concreto", "granito", "massa_muro", "capa_muro", "meio_fio_caiado", "piso"), "reboco"),
       "tijolinho": "tijolo", **dict.fromkeys(("arenito", "laje_caminho", "muro_pedra", "pedra_arrimo", "pedra_goias"), "pedra"), **dict.fromkeys(("rejunte", "terra_canteiro", "terra_vermelha"), "terra"),
       **dict.fromkeys(("fibra", "borda_piscina"), "fibra"), "cortina": "fino", "forro": "fino",
       **dict.fromkeys(("tabua_c1", "tabua_c2", "veneziana_c2", "sarrafo_c2", "tora_c2", "t_portao"), "madeira"), **dict.fromkeys(("cimento_velho", "cal_velha", "muro_quintal", "bloco_cinza", "reboco_beige", "reboco_mint", "reboco_olive", "piso_varanda", "toldo_lona", "cimento_terra", "reboco_cinza", "pedra_caiada"), "reboco"),
       **dict.fromkeys(("sombrite", "cortina_clara", "lona_azul", "lona_telhado", "folha_espada", "folha_banana", "roupa_0", "roupa_1", "roupa_2"), "fino"), "terra_canteiro3": "terra", "pedra_cacos": "pedra", "vime": "madeira"}
for k in [q for q in ("casa", "piso", "solto", "coqueiro") if q in J]:
    o = J[k]; o.hide_render = False; o.select_set(True); me = o.data; slots = [base(m.name) if m else "liso" for m in me.materials]
    nomes = [CAT.get(n, "liso") if k in ("casa", "piso") else n for n in slots]; uni = sorted(set(nomes))
    ix = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", ix); ix = np.array([uni.index(n) for n in nomes], np.int32)[ix]
    me.materials.clear()
    for n in uni: me.materials.append(bpy.data.materials.get("W_" + n) or bpy.data.materials.new("W_" + n))
    me.polygons.foreach_set("material_index", ix); me.update()
bpy.ops.export_scene.gltf(filepath=os.path.join(FORA, NOME + "_cru.glb"), use_selection=True, export_format="GLB", export_yup=True, export_apply=False, export_materials="EXPORT", export_image_format="NONE", export_extras=False, export_normals=True, export_attributes=False)
# plantas: centro, pé e altura reais de cada uma (a origem da variação fica deslocada no catálogo)
pl = {}
for o in s.objects:
    k = next((p_ for p_ in PLANTAS if base(o.name).startswith(p_)), None)
    if not k or o.parent: continue
    objs = [(o.matrix_world, o)] if o.type == "MESH" else [(o.matrix_world @ x.matrix_world, x) for x in (o.instance_collection.all_objects if o.instance_collection else []) if x.type == "MESH"]
    P = [mw @ Vector(b) for mw, x in objs for b in x.bound_box]
    if not P: continue
    a_, b_ = [min(q[i] for q in P) for i in range(3)], [max(q[i] for q in P) for i in range(3)]; x, z = (a_[0] + b_[0]) / 2, -(a_[1] + b_[1]) / 2
    if X0 < x < X1 and max(Z0, -92) < z < Z1: pl.setdefault(k, []).append([round(x, 2), round(z, 2), round(a_[2], 2), round(b_[2] - a_[2], 2)])
json.dump(pl, open(os.path.join(FORA, NOME + "_plantas.json"), "w")); diz("FIM", {k: (len(v), v[0]) for k, v in pl.items()})
