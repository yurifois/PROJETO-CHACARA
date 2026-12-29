"""Voos de câmera entre as paradas do passeio (usado por realista_fotos.py --voo) e ajustes comuns a fotos e voos."""
import bpy, math, os, random, time
from mathutils import Matrix, Vector, Quaternion
FPS = 24

def ajustes():
    """Grama em tufos some aos poucos com a distância (do alto vale a ortofoto), sem emenda visível; árvores que só existiam pintadas no chão."""
    m = bpy.data.materials["grama"]; N, L = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
    cd = N.new("ShaderNodeCameraData"); r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
    r.inputs[1].default_value = 30; r.inputs[2].default_value = 62; L.new(cd.outputs["View Distance"], r.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(r.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    me = bpy.data.objects["morros"].data; n = len(me.vertices) // 5         # pé do morro liso e mais longe: antes cortava o plano do satélite em dentes
    for i in range(n):
        a = 2 * math.pi * i / n; alt = me.vertices[5 * i + 3].co.z
        onda = 14 * math.sin(3 * a + 1) + 8 * math.sin(7 * a) + 4 * math.sin(17 * a + 2)
        for k, (r_, h) in enumerate(((395 + onda, -9), (425 + onda, 2.5), (600, alt * .42), (800, alt * 1.25), (940, -12))):
            me.vertices[5 * i + k].co = (r_ * math.cos(a), r_ * math.sin(a), h)
    me.update()
    sol = bpy.data.objects["sol"].data; ceu = bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value
    for nome, forca in (("entorno", .32), ("morros", .27)):                  # névoa seca do cerrado: o fundo clareia com a distância
        for m in {ms.material for ms in bpy.data.objects[nome].material_slots}:
            N, L = m.node_tree.nodes, m.node_tree.links; out = next(x for x in N if x.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
            b = next(x for x in N if x.type == "BSDF_PRINCIPLED")
            if nome == "entorno" and b.inputs["Base Color"].links:         # o satélite tem 1 pixel por metro: capim e moitas em volta quebram o borrão
                cor = b.inputs["Base Color"].links[0].from_socket; pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
                for esc, lo, hi in ((.35, .62, 1.3), (1.9, .7, 1.25)):
                    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = esc; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = .7; L.new(pos, nz.inputs["Vector"])
                    mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = .36; mr.inputs[2].default_value = .64; mr.inputs[3].default_value = lo; mr.inputs[4].default_value = hi; L.new(nz.outputs[0], mr.inputs[0])
                    vm = N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; L.new(cor, vm.inputs[0]); L.new(mr.outputs[0], vm.inputs["Scale"]); cor = vm.outputs[0]
                L.new(cor, b.inputs["Base Color"])
            cd = N.new("ShaderNodeCameraData"); r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = 90; r.inputs[2].default_value = 950; r.inputs[4].default_value = forca; L.new(cd.outputs["View Distance"], r.inputs[0])
            em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (.50, .60, .70, 1) if ceu > .9 else (.5, .42, .42, 1) if ceu > .3 else (.16, .27, .6, 1); em.inputs[1].default_value = .6 * ceu
            mx = N.new("ShaderNodeMixShader"); L.new(r.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs["Surface"])
    random.seed(4)
    modelo = next(o for o in bpy.data.objects if o.name.startswith("island_tree_02") and o.instance_collection)
    ref = [o for o in bpy.data.objects if o.name.startswith("island_tree_02") and o.instance_collection]
    med = sorted(o.scale.x for o in ref)[len(ref) // 2]
    for x, y, e in ((-49.5, -30.5, .62), (-53, -27, .5), (-46.5, -33.5, .45)):
        o = bpy.data.objects.new("arvore_extra", None); o.instance_type = "COLLECTION"; o.instance_collection = modelo.instance_collection
        o.location = (x, y, 1.55); o.rotation_euler.z = random.uniform(0, 6.3); o.scale = (med * e,) * 3; bpy.context.scene.collection.objects.link(o)

def chao(x, z):
    import numpy as np
    global _PT
    if "_PT" not in globals():
        me = bpy.data.objects["terreno_perto"].data; _PT = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", _PT); _PT = _PT.reshape(-1, 3)
    return float(_PT[((_PT[:, 0] - x) ** 2 + (_PT[:, 1] + z) ** 2).argmin(), 2])

def ypr(q):
    f = q @ Vector((0, 0, -1)); yaw = math.atan2(f.y, f.x); pitch = math.asin(max(-1, min(1, f.z)))
    base = f.to_track_quat("-Z", "Y"); d = base.inverted() @ q
    return yaw, pitch, 2 * math.atan2(d.z, d.w)

def suave(u): return u * u * u * (u * (6 * u - 15) + 10)

def caminho(A, B, la, lb):
    """Função u em [0,1] -> (posição, rotação, lente). Sobe em arco, passa por cima das copas e pousa olhando na direção da parada."""
    pa, pb = A.translation.copy(), B.translation.copy(); ya, ta, ra = ypr(A.to_quaternion()); yb, tb, rb = ypr(B.to_quaternion())
    ra = (ra + math.pi) % (2 * math.pi) - math.pi; rb = (rb + math.pi) % (2 * math.pi) - math.pi
    dy = (yb - ya + math.pi) % (2 * math.pi) - math.pi; dist = (pb.xy - pa.xy).length; alto = max(pa.z, pb.z) > 50
    def ctrl(p, y, k):
        if p.z > 50: return Vector((*p.xy.lerp((pb if k == 0 else pa).xy, .25), p.z * .92))
        rec = 14 if alto else 7
        return Vector((p.x - math.cos(y) * rec, p.y - math.sin(y) * rec, p.z + (17 if alto else 14 + dist * .22)))
    p1, p2 = ctrl(pa, ya, 0), ctrl(pb, yb, 1)
    def f(u):
        e = suave(u); i = 1 - e
        p = pa * i ** 3 + p1 * (3 * i * i * e) + p2 * (3 * i * e * e) + pb * e ** 3
        inc = ta + (tb - ta) * e - (0 if alto else .33 * math.sin(math.pi * e) ** 2); y = ya + dy * e
        d = Vector((math.cos(inc) * math.cos(y), math.cos(inc) * math.sin(y), math.sin(inc)))
        return p, d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), ra + (rb - ra) * e), la + (lb - la) * e
    return f, max(3.6, min(5.4, 2.6 + dist * .02 + (.8 if alto else 0)))

def caixas():
    """Caixa de cada objeto e de cada copa (peça por peça da coleção instanciada), para conferir o trajeto sem lançar raio em 61 mil objetos."""
    import numpy as np
    def cx(o, M): v = [M @ Vector(c) for c in o.bound_box]; return [min(p[k] for p in v) for k in range(3)] + [max(p[k] for p in v) for k in range(3)]
    n, b = [], []
    for o in bpy.context.scene.objects:
        if o.name.startswith(("grama", "telha", "terreno", "morro", "src_")) or o.hide_render: continue
        if o.type == "MESH": n.append(o.name); b.append(cx(o, o.matrix_world))
        elif o.instance_type == "COLLECTION" and o.instance_collection:
            for x in o.instance_collection.objects:
                if x.type == "MESH": n.append(o.name); b.append(cx(x, o.matrix_world @ x.matrix_world))
    return n, np.array(b)

def livre(f, cxs):
    n, b = cxs; ruim = {}
    for k in range(61):
        p = f(k / 60)[0]; d = ((b[:, :3] - .8 < tuple(p)) & (b[:, 3:] + .8 > tuple(p))).all(1)
        for i in d.nonzero()[0]:
            if (b[i, 3:] - b[i, :3]).max() < 60: ruim.setdefault(n[i], []).append((round(k / 60, 2), round(b[i, 5] - p.z, 1)))
    return {k: (v[0], v[-1]) for k, v in ruim.items()}

def voar(nomes, camera, pasta, O):
    s = bpy.context.scene; s.render.use_persistent_data = True; s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 96
    s.render.use_motion_blur = "blur" in O; s.render.motion_blur_shutter = float(O.get("blur", .4)); s.cycles.use_animated_seed = "semente" in O
    c = bpy.data.cameras.new("voo"); c.clip_end = 3000; cam = bpy.data.objects.new("voo", c); s.collection.objects.link(cam); cam.rotation_mode = "QUATERNION"; s.camera = cam
    passo = int(O.get("passo", 1)); fila = []; t = 0; cc = {}
    for n in {x for nome in nomes for x in nome.split("-") if not x.startswith("giro")}: cc[n] = camera(n)
    bpy.context.view_layer.update(); dg = caixas() if "conferir" in O else None
    planos = []
    for nome in nomes:
        if nome.startswith('giro'):                         # giroNN-aerea: volta completa com NN quadros em torno do ponto que a vista aérea olha
            M = cc['aerea'].matrix_world.copy(); n = int(nome[4:].split('-')[0]); d = M.to_quaternion() @ Vector((0, 0, -1)); piv = M.translation + d * ((M.translation.z - 3) / -d.z); L_ = cc['aerea'].data.lens
            def f(u, M=M, piv=piv, L_=L_):
                Q = Quaternion((0, 0, 1), 2 * math.pi * u); return piv + Q @ (M.translation - piv), Q @ M.to_quaternion(), L_
            planos.append((nome, f, n)); print('GIRO', n, tuple(piv), flush=True); continue
        a, b = nome.split("-")
        f, dur = caminho(cc[a].matrix_world, cc[b].matrix_world, cc[a].data.lens, cc[b].data.lens); n = round(dur * FPS); planos.append((nome, f, n))
        print("VOO", nome, n, "quadros; perto demais:", livre(f, dg) if "conferir" in O else "-", flush=True)
    del dg; X, val = [], [[] for _ in range(8)]
    for nome, f, n in planos:
        ult = None
        for i in range(n + 1):
            p, q, l = f(i / n)
            if ult and ult.dot(q) < 0: q.negate()
            ult = q.copy(); X.append(t + i)
            for k, v in enumerate((*p, *q, l)): val[k].append(v)
            if i % passo == 0 or i == n: fila.append((t + i, nome, i))
        t += n + 50
    def curva(bloco, caminho_, k0, qtd):                    # grava as curvas de uma vez (chave por chave refaz a cena a cada uma)
        ac = bpy.data.actions.new("voo_" + caminho_) if not bloco.animation_data or not bloco.animation_data.action else bloco.animation_data.action
        bloco.animation_data_create().action = ac
        for k in range(qtd):
            fc = ac.fcurve_ensure_for_datablock(bloco, caminho_, index=k); fc.keyframe_points.add(len(X))
            fc.keyframe_points.foreach_set("co", [v for par in zip(X, val[k0 + k]) for v in par])
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            fc.update()
    curva(cam, "location", 0, 3); curva(cam, "rotation_quaternion", 3, 4); curva(c, "lens", 7, 1)
    if "conferir" in O and O["conferir"] == "so": return
    for fr, nome, i in fila:
        arq = os.path.join(pasta, "voos" + O.get("name", ""), nome, "%04d.jpg" % i)
        if os.path.exists(arq): continue                      # retomável: não refaz o que já está pronto
        t0 = time.time(); s.frame_set(fr); s.render.filepath = arq; bpy.ops.render.render(write_still=True); print("QUADRO", nome, i, round(time.time() - t0, 1), flush=True)
