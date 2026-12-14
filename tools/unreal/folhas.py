"""Material de folhagem (máscara + two-sided foliage) para as árvores Poly Haven importadas: o glTF chega
com folhas translúcidas, que ficam lavadas e pesadas. Cria M_Folha e, por árvore, MI_Folha_<arvore>
(verde) e MI_Folha_<arvore>_Flor (amarela, sibipiruna), e troca o slot de folhas das malhas."""
import unreal
eal = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DST = "/Game/Chacara/Arvores"

def novo(nome, classe, fabrica):
    p = f"{DST}/{nome}"
    if eal.does_asset_exist(p):
        eal.delete_asset(p)
    return at.create_asset(nome, DST, classe, fabrica)

m = eal.load_asset(f"{DST}/M_Folha") if eal.does_asset_exist(f"{DST}/M_Folha") else novo("M_Folha", unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(m)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("two_sided", True)
m.set_editor_property("opacity_mask_clip_value", .12)   # de longe o mip da folha fica ralo; corte baixo mantém a copa cheia
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
cor = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
cor.set_editor_property("parameter_name", "Cor")
nor = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 300)
nor.set_editor_property("parameter_name", "Normal")
nor.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
# parâmetro de textura sem textura padrão não compila (o material vira o cinza padrão da Unreal)
cor.set_editor_property("texture", eal.load_asset(f"{DST}/island_tree_01/island_tree_01_1k/Textures/island_tree_01_leaves_diff-island_tree_01_leaves_alpha"))
nor.set_editor_property("texture", eal.load_asset(f"{DST}/island_tree_01/island_tree_01_1k/Textures/island_tree_01_leaves_nor_gl"))
tom = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, -200)
tom.set_editor_property("parameter_name", "Tom")
tom.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
MEL.connect_material_expressions(cor, "RGB", mul, "A")
MEL.connect_material_expressions(tom, "", mul, "B")
MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(cor, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
MEL.connect_material_property(nor, "RGB", unreal.MaterialProperty.MP_NORMAL)
ss = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 150)
ss.set_editor_property("const_b", .6)
MEL.connect_material_expressions(mul, "", ss, "A")
MEL.connect_material_property(ss, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
rg = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 400)
rg.set_editor_property("r", .75)
MEL.connect_material_property(rg, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(m)
eal.save_loaded_asset(m)

def tex(mi, nome):
    alt = {"BaseColorTexture": "Cor", "NormalTexture": "Normal"}[nome]
    for p in mi.texture_parameter_values:
        if str(p.parameter_info.name) in (nome, alt):
            return p.parameter_value

FOLHAS = "E:/Claude/chacara-film/unreal/folhas"   # o jpg da Poly Haven não tem alfa: PNG com alfa tirado do fundo preto


def rgba(arv):
    import os
    f = f"{FOLHAS}/{arv}_leaves_rgba.png"
    if not os.path.exists(f):
        return None
    nome = f"T_{arv}_folhas_rgba"
    if not eal.does_asset_exist(f"{DST}/{nome}"):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = f, DST, nome
        t.automated, t.save, t.replace_existing = True, True, True
        at.import_asset_tasks([t])
    return eal.load_asset(f"{DST}/{nome}")


n = 0
for p in eal.list_assets(DST, recursive=True):
    sm = eal.load_asset(p)
    if not isinstance(sm, unreal.StaticMesh):
        continue
    arv = p.split("/")[4]
    for i, slot in enumerate(sm.static_materials):
        if "leaves" not in str(slot.material_slot_name):
            continue
        orig = slot.material_interface or eal.load_asset(f"{DST}/MI_Folha_{arv}")
        if orig is None:
            print("sem material de folha", p); continue
        cor_t, nor_t = tex(orig, "BaseColorTexture"), tex(orig, "NormalTexture")
        cor_t = rgba(arv) or cor_t
        for suf, cor_ in (("", (1.05, 1.2, .85)), ("_Flor", (2.1, 1.7, .3))):
            nome = f"MI_Folha_{arv}{suf}"
            caminho = f"{DST}/{nome}"
            if orig.get_name().startswith("MI_Folha"):   # já trocado antes: reaproveita as texturas da instância
                pass
            mi = eal.load_asset(caminho) if eal.does_asset_exist(caminho) else at.create_asset(nome, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, m)
            MEL.set_material_instance_texture_parameter_value(mi, "Cor", cor_t)
            MEL.set_material_instance_texture_parameter_value(mi, "Normal", nor_t)
            MEL.set_material_instance_vector_parameter_value(mi, "Tom", unreal.LinearColor(*cor_, 1))
            eal.save_loaded_asset(mi)
            if suf == "":
                sm.set_material(i, mi)
                n += 1
    eal.save_loaded_asset(sm)
print("folhas trocadas", n)
