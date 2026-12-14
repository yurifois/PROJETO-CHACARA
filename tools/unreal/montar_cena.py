"""Monta o nível /Game/Chacara/L_Chacara no Unreal: céu e sol, estrutura importada, cerca viva,
árvores e grama, a partir de E:/Claude/chacara-film/unreal/vegetacao.json (gerado por
tools/blender/chacara.py --fbx). Rode com tools/unreal/ue_run.py. Refaz tudo a cada execução.

Eixos: Blender (X, Y, Z-cima, metros) -> Unreal (X, -Y, Z, centímetros), a conversão do FBX.
"""
import json, math, random, sys
import unreal

VEG = "E:/Claude/chacara-film/unreal/vegetacao.json"
LEVEL = "/Game/Chacara/L_Chacara"
PECAS = "/Game/Chacara/Pecas"  # tools/unreal/importar_estrutura.py
ARBUSTOS = [f"/Game/GV_FreeShrubsPack/Meshes/Shrubs/Wind/Shrub_{c}/GV_Vol7_Shrub_{c}_full_type1{s}"
            for c, s in [("A", ""), ("B", ""), ("C", ""), ("D", ""), ("I", "")]]
ARVORES = ["/Game/Nanite_Plants_Sample_Collection/Geometries/SM_3DGardenPlants_Acer_buergerianum_01_003_Free",
           "/Game/Nanite_Plants_Sample_Collection/Geometries/SM_3DGardenPlants_Acer_buergerianum_02_002_Free"]
GRAMA = [f"/Game/PN_GrassLibrary/Meshes/grassMesh/grass_0{a}_0{b}_mesh" for a in (1, 2, 3) for b in (1, 3, 5, 7)]
GRAMA_POR_M2 = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
random.seed(20261214)

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal = unreal.EditorAssetLibrary


def U(p):  # ponto do Blender (m) -> Unreal (cm)
    return unreal.Vector(p[0] * 100, -p[1] * 100, p[2] * 100)


def load(path):
    a = eal.load_asset(path)
    if not a:
        print("FALTA", path)
    return a


def setp(obj, name, val):
    try:
        obj.set_editor_property(name, val)
    except Exception as e:
        print("AVISO", name, e)


# ---------------------------------------------------------------- nível
if not eal.does_asset_exist(LEVEL):
    les.new_level(LEVEL)
else:
    les.load_level(LEVEL)
for a in eas.get_all_level_actors():
    if a.get_folder_path() and str(a.get_folder_path()).startswith("Chacara"):
        eas.destroy_actor(a)


def spawn(cls, name, loc=(0, 0, 0), rot=(0, 0, 0), folder="Chacara"):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    a.set_actor_label(name)
    a.set_folder_path(folder)
    return a


# céu, sol, névoa, nuvens: sol de fim de tarde, vindo de noroeste
sol = spawn(unreal.DirectionalLight, "Sol", rot=(0, -32, 215), folder="Chacara/Ceu")
lc = sol.get_component_by_class(unreal.DirectionalLightComponent)
lc.set_intensity(10.0)
setp(lc, "atmosphere_sun_light", True)
setp(lc, "light_source_angle", 0.6)
spawn(unreal.SkyAtmosphere, "Atmosfera", folder="Chacara/Ceu")
sky = spawn(unreal.SkyLight, "LuzCeu", folder="Chacara/Ceu")
sc = sky.get_component_by_class(unreal.SkyLightComponent)
setp(sc, "real_time_capture", True)
sc.set_mobility(unreal.ComponentMobility.MOVABLE)
spawn(unreal.VolumetricCloud, "Nuvens", folder="Chacara/Ceu")
fog = spawn(unreal.ExponentialHeightFog, "Neblina", folder="Chacara/Ceu")
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
setp(fc, "fog_density", 0.02)          # névoa de horizonte: esconde a borda do entorno plano (fotos: morros com mata na névoa)
setp(fc, "fog_height_falloff", 0.12)
setp(fc, "start_distance", 15000)
setp(fc, "fog_inscattering_luminance", unreal.LinearColor(.55, .62, .7, 1))
setp(fc, "enable_volumetric_fog", True)
pp = spawn(unreal.PostProcessVolume, "PosProcesso", folder="Chacara/Ceu")
setp(pp, "unbound", True)
s = pp.settings
s.set_editor_property("override_dynamic_global_illumination_method", True)
s.set_editor_property("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN)
s.set_editor_property("override_reflection_method", True)
s.set_editor_property("reflection_method", unreal.ReflectionMethod.LUMEN)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", -0.7)   # as fotos são de dia nublado; menos estourado
s.set_editor_property("override_lens_flare_intensity", True)
s.set_editor_property("lens_flare_intensity", 0.0)
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 0.3)
s.set_editor_property("override_vignette_intensity", True)
s.set_editor_property("vignette_intensity", 0.25)
setp(pp, "settings", s)

# ---------------------------------------------------------------- estrutura
for p in eal.list_assets(PECAS, recursive=True, include_folder=False):
    sm = eal.load_asset(p)
    if isinstance(sm, unreal.StaticMesh):
        a = spawn(unreal.StaticMeshActor, sm.get_name(), folder="Chacara/Estrutura")
        a.static_mesh_component.set_static_mesh(sm)

# ---------------------------------------------------------------- vegetação (instâncias)
V = json.load(open(VEG))


def hism(name, mesh_path, folder="Chacara/Vegetacao", cull=0):
    a = spawn(unreal.Actor, name, folder=folder)
    root = unreal.SceneComponent(a, "Raiz")
    a.set_editor_property("root_component", root)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    h = sds.k2_gather_subobject_data_for_instance(a)[0]
    data, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h,
                                    new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(data))
    comp.set_static_mesh(load(mesh_path))
    comp.set_editor_property("cast_shadow", True)
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)   # vegetação não atrapalha os traços até o chão
    if cull:
        comp.set_editor_property("instance_end_cull_distance", cull)
    return comp


def altura(mesh_path):
    b = load(mesh_path).get_bounding_box()
    return max(1.0, b.max.z - b.min.z), max(1.0, (b.max.x - b.min.x + b.max.y - b.min.y) / 2)


# cerca viva: arbustos sobrepostos ao longo dos pontos, ~3 m de altura
H = V["hedge"]
comps = [hism(f"CercaViva_{i}", p) for i, p in enumerate(ARBUSTOS)]
dims = [altura(p) for p in ARBUSTOS]
n_cerca = 0
for k, (x, y, z, ang) in enumerate(H["points"]):
    # funil do portão: na foto 0586 há ~1,8 m de terra e a cerca de tábuas entre o meio-fio e a cerca viva
    if -121.4 < x < -109 and abs(y - 6) < 12:
        y += -1.8 if y < 6 else 1.8
    for j in range(2):  # duas fileiras desencontradas, para fechar
        i = random.randrange(len(comps))
        h, w = dims[i]
        sc_ = H["h"] * 100 / h * random.uniform(.85, 1.15)
        off = (j - .5) * .55
        px, py = x - math.sin(ang) * off + random.uniform(-.3, .3), y + math.cos(ang) * off
        t = unreal.Transform(U((px, py, z - .05)), unreal.Rotator(0, 0, random.uniform(0, 360)),
                             unreal.Vector(sc_ * random.uniform(.9, 1.2), sc_ * random.uniform(.9, 1.2), sc_))
        comps[i].add_instance(t, world_space=True)
        n_cerca += 1

world = unreal.EditorLevelLibrary.get_editor_world()


def chao_cm(x, z):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x * 100, z * 100, 6000), unreal.Vector(x * 100, z * 100, -6000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    if not t or not t[0]:
        return None, None
    ator = t[9] if len(t) > 9 else None
    return t[4].z, (ator.get_actor_label() if ator else "")


# árvores: pontos e raios tirados da ortofoto (tools/unreal/pontos_arvores.py); modelos Poly Haven de copa larga
# (tools/unreal/importar_arvores.py + folhas.py). Copas amarelas da ortofoto = sibipirunas floridas.
A_ = "/Game/Chacara/Arvores"
ILHA1 = f"{A_}/island_tree_01/island_tree_01_1k/StaticMeshes/island_tree_01_1k"
ILHA2 = f"{A_}/island_tree_02/island_tree_02_1k/StaticMeshes/island_tree_02_1k"
PEQ = f"{A_}/tree_small_02/tree_small_02_1k/StaticMeshes/tree_small_02_1k"
JAC = f"{A_}/jacaranda_tree/jacaranda_tree_1k/StaticMeshes/jacaranda_tree_1k"
SEAR = [f"{A_}/searsia_lucida/searsia_lucida_1k/StaticMeshes/searsia_lucida_{c}_LOD0" for c in "abc"]
grupos = {"grande": [ILHA1, ILHA2], "media": [ILHA2, PEQ, ILHA1], "pequena": [PEQ, ILHA2]}
tc = {pth: hism("Arv_" + pth.split("/")[-1], pth) for pth in {ILHA1, ILHA2, PEQ, JAC, *SEAR}}
flor = hism("Arv_Sibipiruna", ILHA1)
for k_, sl in enumerate(load(ILHA1).static_materials):
    if "leaves" in str(sl.material_slot_name):
        flor.set_material(k_, load(f"{A_}/MI_Folha_island_tree_01_Flor"))
td = {pth: altura(pth) for pth in tc}
ARVS = json.load(open("E:/Claude/chacara-film/unreal/arvores.json"))
ROXA = (-70.6, -8.2)   # ipê/jacarandá roxo florido perto do portão (ortofoto)
n_arv = 0
for x, z, r, fl in ARVS:
    zc, quem = chao_cm(x, z)
    if zc is None or quem not in ("terreno", "entorno", ""):
        continue
    if math.hypot(x - ROXA[0], z - ROXA[1]) < 3:
        pth, comp = JAC, tc[JAC]
    elif fl:
        pth, comp = ILHA1, flor
    else:
        g_ = "grande" if r >= 4 else ("media" if r >= 2.2 else "pequena")
        pth = random.choice(grupos[g_]); comp = tc[pth]
    h, w = td[pth]
    sc_ = (2 * r * 100) / w * random.uniform(.95, 1.15)
    sz_ = min(sc_ * random.uniform(.9, 1.15), 1500 / h)      # copas largas, até ~15 m de altura
    yaw = random.uniform(0, 360)
    comp.add_instance(unreal.Transform(unreal.Vector(x * 100, z * 100, zc - 15), unreal.Rotator(0, 0, yaw),
                                       unreal.Vector(sc_, sc_, sz_)), world_space=True)
    # copa cheia como nas fotos: o modelo é ralo, então copas médias e grandes ganham uma segunda árvore girada
    if r >= 2.5 and pth != JAC:
        comp.add_instance(unreal.Transform(unreal.Vector(x * 100 + random.uniform(-60, 60), z * 100 + random.uniform(-60, 60), zc - 15),
                                           unreal.Rotator(0, 0, yaw + random.uniform(100, 160)), unreal.Vector(sc_ * .88, sc_ * .88, sz_ * .92)), world_space=True)
    n_arv += 1

# mata ao redor, fora da ortofoto: nas fotos o horizonte é mata fechada em morros, não campo aberto
OX0, OZ0, OX1, OZ1 = -203, -108, 198, 117
n_mata = 0
for gx in range(-560, 561, 17):
    for gz in range(-460, 461, 17):
        x, z = gx + random.uniform(-6, 6), gz + random.uniform(-6, 6)
        if OX0 + 4 < x < OX1 - 4 and OZ0 + 4 < z < OZ1 - 4:
            continue
        if math.hypot(x / 560, z / 460) > 1:
            continue
        zc, quem = chao_cm(x, z)
        if zc is None:
            continue
        pth = random.choice([ILHA1, ILHA2])
        h, w = td[pth]
        r = random.uniform(8, 12)
        sc_ = 2 * r * 100 / w
        tc[pth].add_instance(unreal.Transform(unreal.Vector(x * 100, z * 100, zc - 30), unreal.Rotator(0, 0, random.uniform(0, 360)),
                                              unreal.Vector(sc_, sc_, min(sc_, 1800 / h))), world_space=True)
        n_mata += 1
print("mata em volta", n_mata)

# palmeiras: coqueiros (Cocos nucifera, Fab) nos pontos de data.js; perto das casas 1, 2 e 3 as fotos
# mostram palmeiras-areca em touceira, feitas com a Alexandra Palm (Megascans) em grupos
CENA = json.load(open("E:/Claude/chacara-film/cena.json", encoding="utf8"))
COCO = "/Game/Fab/Coconut_Palm__Cocos_nucifera__\u2014_48_Blender_assets__every_life_stage/cocos_nucifera_mature/StaticMeshes/cocos_nucifera_mature"
ARECA = [f"/Game/Fab/Megascans/Plants/Alexandra_Palm_ukgkcilia/High/ukgkcilia_tier_1/StaticMeshes/SM_ukgkcilia_Var{c}" for c in "ABC"]
TOUCEIRAS = [(-27.5, -4.1), (-41.6, -50.5), (-40, -44.2), (-33.5, 9.5), (-2.5, -29.5)]
coco = hism("Coqueiros", COCO)
n_coco = 0
for x, z in CENA["PALMS"]:
    if any(abs(x - a) < 1 and abs(z - b) < 1 for a, b in TOUCEIRAS):
        continue
    zc, _ = chao_cm(x, z)
    s_ = random.uniform(.7, .95)
    coco.add_instance(unreal.Transform(unreal.Vector(x * 100, z * 100, (zc or 0) - 20), unreal.Rotator(random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(0, 360)),
                                       unreal.Vector(s_, s_, s_)), world_space=True)
    n_coco += 1
areca = [hism(f"Areca_{i}", p) for i, p in enumerate(ARECA)]
for x, z in TOUCEIRAS:
    for k in range(7):
        ang, dist = random.uniform(0, 6.28), random.uniform(0, .9)
        px, pz = x + math.cos(ang) * dist, z + math.sin(ang) * dist
        zc, _ = chao_cm(px, pz)
        s_ = random.uniform(2.2, 3.2)
        areca[k % 3].add_instance(unreal.Transform(unreal.Vector(px * 100, pz * 100, (zc or 0) - 5), unreal.Rotator(0, 0, random.uniform(0, 360)),
                                                   unreal.Vector(s_, s_, s_)), world_space=True)

# canteiro comprido da casa 1 (mureta branca): abélias floridas e grama-preta na borda
fx0, fz0, fx1, fz1 = CENA["FLOWERBED"]
abel = hism("Canteiro_Abelia", "/Game/Nanite_Plants_Sample_Collection/Geometries/SM_Abelia_x_grandiflora_Nanite_Free_Sample")
ofio = hism("Canteiro_Ofiopogo", "/Game/Nanite_Plants_Sample_Collection/Geometries/SM_Free_Ophiopogon_japonicus_3DGardenPlants")
ah = altura("/Game/Nanite_Plants_Sample_Collection/Geometries/SM_Abelia_x_grandiflora_Nanite_Free_Sample")[0]
x = fx0 + .5
while x < fx1 - .4:
    for zz, comp, alvo in ((fz0 + (fz1 - fz0) * .5, abel, 80), (fz0 + .35, ofio, 0), (fz1 - .35, ofio, 0)):
        zc, _ = chao_cm(x, zz)
        s_ = (alvo / ah * random.uniform(.8, 1.2)) if alvo else random.uniform(.8, 1.1)
        comp.add_instance(unreal.Transform(unreal.Vector(x * 100, zz * 100, (zc or 0)), unreal.Rotator(0, 0, random.uniform(0, 360)),
                                           unreal.Vector(s_, s_, s_)), world_space=True)
    x += random.uniform(.6, .9)

# grama 3D: pontos de tools/unreal/pontos_grama.py (só onde a ortofoto é gramado); só no chão do terreno
ng = 0
if GRAMA_POR_M2 > 0:
    gcomps = [hism(f"Grama_{i}", p, cull=7000) for i, p in enumerate(GRAMA)]
    for i, (x, z) in enumerate(json.load(open("E:/Claude/chacara-film/unreal/grama.json"))):
        if i % max(1, int(round(2.5 / GRAMA_POR_M2))) and GRAMA_POR_M2 < 2.5:
            continue
        zc, quem = chao_cm(x, z)
        if zc is None or quem != "terreno":
            continue
        # gramado roçado das fotos: tufos largos e baixos (a malha tem ~90 cm de altura; fica com ~8-14 cm)
        s_, h_ = random.uniform(1.2, 1.7), random.uniform(.09, .16)
        gcomps[random.randrange(len(gcomps))].add_instance(
            unreal.Transform(unreal.Vector(x * 100, z * 100, zc - 1), unreal.Rotator(0, 0, random.uniform(0, 360)), unreal.Vector(s_, s_, h_)),
            world_space=True)
        ng += 1

les.save_current_level()
print("nivel", LEVEL, "| cerca", n_cerca, "| arvores", n_arv, "| coqueiros", n_coco, "| grama", ng)
