"""Materiais realistas da Chácara no Unreal (refaz tudo a cada execução):
- chão do lote: cor da ortofoto do drone + detalhe de grama em escala real (textura Poly Haven, mapeada pelo mundo);
- entorno: imagem de satélite;
- telhados: telha de barro Poly Haven em mapeamento triplanar (não depende do UV do FBX).
Os slots da malha SM_Chacara_Estrutura são trocados pelos materiais novos.
"""
import os
import unreal

REPO = "E:/projeto chacara fenix/PROJETO-CHACARA"
PH = "E:/Claude/blueprint/polyhaven"
DST = "/Game/Chacara/Materiais"
MEL = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def importa(arquivo, nome, normal=False, linear=False):
    path = f"{DST}/Tex/{nome}"
    if not eal.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename = arquivo
        t.destination_path = f"{DST}/Tex"
        t.destination_name = nome
        t.automated = True
        t.save = False
        t.replace_existing = True
        at.import_asset_tasks([t])
    tex = eal.load_asset(path)
    if normal:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif linear:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


def novo_material(nome):
    path = f"{DST}/{nome}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return at.create_asset(nome, DST, unreal.Material, unreal.MaterialFactoryNew())


def amostra(m, tex, x, y, uv=None, normal=False):
    s = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, x, y)
    s.set_editor_property("texture", tex)
    if normal:
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    elif not tex.get_editor_property("srgb"):
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    if uv is not None:
        MEL.connect_material_expressions(uv, "", s, "UVs")
    return s


def uv_mundo(m, metros, x, y):
    """WorldPosition.xy / (metros*100): textura em escala real, sem depender do UV."""
    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, x - 600, y)
    mask = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, x - 450, y)
    mask.set_editor_property("r", True)
    mask.set_editor_property("g", True)
    MEL.connect_material_expressions(wp, "", mask, "")
    div = MEL.create_material_expression(m, unreal.MaterialExpressionDivide, x - 300, y)
    div.set_editor_property("const_b", metros * 100.0)
    MEL.connect_material_expressions(mask, "", div, "A")
    return div


def const(m, v, x, y):
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", v)
    return c


# ---------------------------------------------------------------- texturas
ortho = importa(f"{REPO}/src/assets/site/ortho.jpg", "T_Ortofoto")
ctx = importa(f"{REPO}/src/assets/site/context.jpg", "T_Entorno")
g_d = importa(f"{PH}/leafy_grass/diff.jpg", "T_Grama_D")
g_n = importa(f"{PH}/leafy_grass/nor.jpg", "T_Grama_N", normal=True)
t_d = importa(f"{PH}/clay_roof_tiles_02/diff.jpg", "T_Telha_D")
t_n = importa(f"{PH}/clay_roof_tiles_02/nor.jpg", "T_Telha_N", normal=True)
t_r = importa(f"{PH}/clay_roof_tiles_02/rough.jpg", "T_Telha_R", linear=True)

# ---------------------------------------------------------------- chão do lote
m = novo_material("M_Chao")
o = amostra(m, ortho, -500, -200)                                  # UV0 do terreno = ortofoto inteira
uvg = uv_mundo(m, 2.5, -500, 200)
g = amostra(m, g_d, -300, 200, uvg)
lum = MEL.create_material_expression(m, unreal.MaterialExpressionDesaturation, -100, 200)
MEL.connect_material_expressions(g, "RGB", lum, "")
lerp = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, 80, 200)
lerp.set_editor_property("const_a", 0.6)
lerp.set_editor_property("const_b", .85)
MEL.connect_material_expressions(lum, "", lerp, "Alpha")
# a ortofoto é lavada (quase branca no verde): puxa para o verde-esmeralda das fotos oblíquas
sat = MEL.create_material_expression(m, unreal.MaterialExpressionPower, 100, -200)
sat.set_editor_property("const_exponent", 1.6)
MEL.connect_material_expressions(o, "RGB", sat, "Base")
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, 250, 0)
MEL.connect_material_expressions(sat, "", mul, "A")
MEL.connect_material_expressions(lerp, "", mul, "B")
MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
n = amostra(m, g_n, -300, 450, uvg, normal=True)
MEL.connect_material_property(n, "RGB", unreal.MaterialProperty.MP_NORMAL)
MEL.connect_material_property(const(m, 0.92, 100, 400), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(const(m, 0.2, 100, 500), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m)
eal.save_loaded_asset(m)
M_CHAO = m

# ---------------------------------------------------------------- entorno (satélite)
m = novo_material("M_Entorno")
c = amostra(m, ctx, -300, 0)
MEL.connect_material_property(c, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(const(m, 1.0, 0, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(m)
eal.save_loaded_asset(m)
M_ENT = m

# ---------------------------------------------------------------- triplanar com tom (telha, reboco)
WAT = eal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")


def material_triplanar(nome, dif, nor, rou, metros, orm=False):
    m = novo_material(nome)
    tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -200, -300)
    tint.set_editor_property("parameter_name", "Tom")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))

    def tri(tex, y, normal=False):
        obj = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObject, -700, y)
        obj.set_editor_property("texture", tex)
        if normal:
            obj.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        elif not tex.get_editor_property("srgb"):
            obj.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        f = MEL.create_material_expression(m, unreal.MaterialExpressionMaterialFunctionCall, -450, y)
        f.set_editor_property("material_function", WAT)
        MEL.connect_material_expressions(obj, "", f, "TextureObject")
        sz = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -700, y + 100)
        sz.set_editor_property("constant", unreal.LinearColor(metros * 100, metros * 100, metros * 100, 0))
        MEL.connect_material_expressions(sz, "", f, "TextureSize")
        return f

    d = tri(dif, -100)
    ds = MEL.create_material_expression(m, unreal.MaterialExpressionDesaturation, -250, -100)
    fr = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, -200)
    fr.set_editor_property("parameter_name", "Dessaturar")
    fr.set_editor_property("default_value", 0.0)
    MEL.connect_material_expressions(d, "XYZ Texture", ds, "")
    MEL.connect_material_expressions(fr, "", ds, "Fraction")
    mt = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -100, -150)
    MEL.connect_material_expressions(ds, "", mt, "A")
    MEL.connect_material_expressions(tint, "", mt, "B")
    MEL.connect_material_property(mt, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(tri(nor, 200, normal=True), "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)
    r = tri(rou, 500)
    if orm:   # textura ORM dos Megascans: rugosidade no canal verde
        g = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -200, 500)
        g.set_editor_property("g", True)
        MEL.connect_material_expressions(r, "XYZ Texture", g, "")
        MEL.connect_material_property(g, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        MEL.connect_material_property(r, "XYZ Texture", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def instancia(nome, pai, cor):
    path = f"{DST}/{nome}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mi = at.create_asset(nome, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, pai)
    MEL.set_material_instance_vector_parameter_value(mi, "Tom", unreal.LinearColor(*cor, 1))
    eal.save_loaded_asset(mi)
    return mi


M_TELHA = material_triplanar("M_Telha", t_d, t_n, t_r, 2.2)
r_d = importa(f"{PH}/white_plaster_02/diff.jpg", "T_Reboco_D")
r_n = importa(f"{PH}/white_plaster_02/nor.jpg", "T_Reboco_N", normal=True)
r_r = importa(f"{PH}/white_plaster_02/rough.jpg", "T_Reboco_R", linear=True)
M_REBOCO = material_triplanar("M_Reboco", r_d, r_n, r_r, 2.0)
REBOCOS = {"reboco_white": (1.0, .98, .93), "reboco_beige": (1.0, .93, .80), "reboco_mint": (.72, .88, .78),
           "reboco_olive": (.62, .62, .42), "reboco_brick": (.78, .40, .28)}
MI_REBOCO = {k: instancia("MI_" + k, M_REBOCO, c) for k, c in REBOCOS.items()}
# madeira (casas 1 e 2, tábuas, esteios, portas): tábuas Poly Haven, repetição de 2,4 m
w_d = importa(f"{PH}/brown_planks_03/diff.jpg", "T_Madeira_D")
w_n = importa(f"{PH}/brown_planks_03/nor.jpg", "T_Madeira_N", normal=True)
w_r = importa(f"{PH}/brown_planks_03/rough.jpg", "T_Madeira_R", linear=True)
M_MADEIRA = material_triplanar("M_Madeira", w_d, w_n, w_r, 2.4)
MADEIRAS = {"parede_madeira": (.62, .36, .22), "tabuas": (.75, .5, .34), "madeira": (.85, .6, .42),
            "esteio": (.55, .34, .22), "porta": (.45, .27, .17)}  # madeira pintada de marrom escuro, como nas fotos
MI_REBOCO.update({k: instancia("MI_" + k, M_MADEIRA, c) for k, c in MADEIRAS.items()})
MI_REBOCO["veneziana"] = instancia("MI_veneziana", M_MADEIRA, (.5, .3, .19))
# piso cerâmico vermelho de varanda
p_d = importa(f"{PH}/square_tiles/diff.jpg", "T_Piso_D")
p_n = importa(f"{PH}/square_tiles/nor.jpg", "T_Piso_N", normal=True)
p_r = importa(f"{PH}/square_tiles/rough.jpg", "T_Piso_R", linear=True)
M_PISO = material_triplanar("M_Piso", p_d, p_n, p_r, 1.2)
MI_REBOCO["piso_ceramico"] = instancia("MI_piso_ceramico", M_PISO, (.85, .42, .3))
MI_REBOCO["deck_piscina"] = instancia("MI_deck_piscina", M_PISO, (1.7, 1.55, 1.3))   # placas quadradas bege (foto 0581)
# zinco ondulado (casa 3 enferrujado, galpão azul, abrigos) e fibrocimento (casa 4, depósitos)
z_d = importa(f"{PH}/corrugated_iron/diff.jpg", "T_Zinco_D")
z_n = importa(f"{PH}/corrugated_iron/nor.jpg", "T_Zinco_N", normal=True)
z_r = importa(f"{PH}/corrugated_iron/rough.jpg", "T_Zinco_R", linear=True)
M_ZINCO = material_triplanar("M_Zinco", z_d, z_n, z_r, 1.6)
MI_REBOCO["zinco_ferrugem"] = instancia("MI_zinco_ferrugem", M_ZINCO, (.78, .42, .3))
MI_REBOCO["zinco_azul"] = instancia("MI_zinco_azul", M_ZINCO, (.45, .62, .85))
MI_REBOCO["zinco_claro"] = instancia("MI_zinco_claro", M_ZINCO, (1.05, 1.05, 1.05))
f_d = importa(f"{PH}/asbestos_sheet/diff.jpg", "T_Fibro_D")
f_n = importa(f"{PH}/asbestos_sheet/nor.jpg", "T_Fibro_N", normal=True)
f_r = importa(f"{PH}/asbestos_sheet/rough.jpg", "T_Fibro_R", linear=True)
# a textura Poly Haven é marrom-escura; as telhas das fotos (casa 4, depósitos) são cinza-claras
MI_REBOCO["fibrocimento"] = instancia("MI_fibrocimento", material_triplanar("M_Fibro", f_d, f_n, f_r, 2.0), (2.3, 2.3, 2.25))


def megascans(pasta, cod):
    """Texturas B/N/ORM 4K de uma superfície Megascans baixada do Fab, ou None se ainda não chegou."""
    base = f"/Game/Fab/Megascans/Surfaces/{pasta}/High/{cod}_tier_1/Textures/T_{cod}_4K_"
    if not eal.does_asset_exist(base + "B"):
        return None
    tex = [eal.load_asset(base + k) for k in ("B", "N", "ORM")]
    for t in tex:   # PC com 16 GB: limita a 2K na memória (o arquivo 4K continua salvo)
        if t.get_editor_property("max_texture_size") != 2048:
            t.set_editor_property("max_texture_size", 2048)
            eal.save_loaded_asset(t)
    return tex


# tábuas verticais marrom-escuras (Megascans "Wooden Planks Facade"), iguais às das casas 1 e 2 nas fotos
fac = megascans("Wooden_Planks_Facade_tb2nejhb", "tb2nejhb")
if fac:
    M_FACHADA = material_triplanar("M_Fachada_Madeira", *fac, 2.0, orm=True)
    MI_REBOCO["parede_madeira"] = instancia("MI_parede_madeira_fab", M_FACHADA, (.85, .85, .85))
# tijolo aparente (Megascans "Red Brick Wall"); sem ele, reboco de barro avermelhado
tij = megascans("Red_Brick_Wall_tgzpcj3bw", "tgzpcj3bw")
if tij:
    M_TIJ = material_triplanar("M_Tijolo", *tij, 1.5, orm=True)
    MI_REBOCO["tijolo"] = instancia("MI_tijolo", M_TIJ, (1, 1, 1))
else:
    MI_REBOCO["tijolo"] = instancia("MI_tijolo", M_REBOCO, (.78, .42, .26))

# placa "Chácara Fênix" do portão
pt = importa(f"{REPO}/src/assets/site/placa_fenix.png", "T_Placa")
m = novo_material("M_Placa")
MEL.connect_material_property(amostra(m, pt, -300, 0), "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(const(m, .5, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(m)
eal.save_loaded_asset(m)
MI_REBOCO["placa_fenix"] = m
# pedra goiás irregular (Megascans se baixado, senão concreto em placas tingido)
pg = megascans("Flagstone_Floor_veugce2", "veugce2")
if pg:
    MI_REBOCO["pedra_goias"] = instancia("MI_pedra_goias", material_triplanar("M_Pedra", *pg, 2.0, orm=True), (2.1, 1.85, 1.5))   # pedra goiás bege-clara (foto 0586)
else:
    c_d = importa(f"{PH}/concrete_tiles/diff.jpg", "T_Placas_D")
    c_n = importa(f"{PH}/concrete_tiles/nor.jpg", "T_Placas_N", normal=True)
    c_r = importa(f"{PH}/concrete_tiles/rough.jpg", "T_Placas_R", linear=True)
    MI_REBOCO["pedra_goias"] = instancia("MI_pedra_goias", material_triplanar("M_Pedra", c_d, c_n, c_r, 1.6), (1.15, .9, .72))

# água da piscina: azul-turquesa da foto 0581, opaca e muito lisa (reflete o céu com Lumen)
m = novo_material("M_Agua")
c3 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
c3.set_editor_property("constant", unreal.LinearColor(.02, .32, .42, 1))
MEL.connect_material_property(c3, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(const(m, .03, -300, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(const(m, .8, -300, 300), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m)
eal.save_loaded_asset(m)
MI_REBOCO["agua"] = m
MI_REBOCO["azulejo_piscina"] = m
# canteiros redondos de terra vermelha (casa 1)
MI_REBOCO["terra_vermelha"] = instancia("MI_terra_vermelha", M_REBOCO, (.55, .22, .12)) if "M_REBOCO" in globals() else None

# vidro translúcido (varanda envidraçada)
m = novo_material("M_Vidro")
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
cv = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
cv.set_editor_property("constant", unreal.LinearColor(.08, .1, .11, 1))
MEL.connect_material_property(cv, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(const(m, .03, -300, 150), "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(const(m, .9, -300, 220), "", unreal.MaterialProperty.MP_SPECULAR)
MEL.connect_material_property(const(m, .35, -300, 300), "", unreal.MaterialProperty.MP_OPACITY)
MEL.recompile_material(m)
eal.save_loaded_asset(m)
MI_REBOCO["vidro_varanda"] = m
mi = instancia("MI_Telha_Desbotada", M_TELHA, (1.9, 1.75, 1.65))   # casa 1: telha clara, quase branca (fotos 0581/0585)
MEL.set_material_instance_scalar_parameter_value(mi, "Dessaturar", .8)
eal.save_loaded_asset(mi)
MEL.set_material_instance_scalar_parameter_value(MI_REBOCO["fibrocimento"], "Dessaturar", 1.0)
eal.save_loaded_asset(MI_REBOCO["fibrocimento"])

# ---------------------------------------------------------------- troca nos slots de todas as peças
# telha de barro alaranjada das casas 2 e 3 (foto 0587): a textura Poly Haven é marrom demais
MI_TELHA = instancia("MI_Telha_Laranja", M_TELHA, (1.45, .95, .7))
troca = {"ortofoto": M_CHAO, "entorno": M_ENT, "telha": MI_TELHA, "telha_desbotada": mi, **{k: v for k, v in MI_REBOCO.items() if v}}
n = 0
for p in eal.list_assets("/Game/Chacara/Pecas", recursive=True, include_folder=False):
    sm = eal.load_asset(p)
    if not isinstance(sm, unreal.StaticMesh):
        continue
    mudou = False
    for i, sl in enumerate(sm.static_materials):
        nome = str(sl.material_slot_name)
        if nome in troca:
            sm.set_material(i, troca[nome])
            mudou = True
    if mudou:
        eal.save_loaded_asset(sm)
        n += 1
print("pecas com material novo", n)
print("materiais ok")
