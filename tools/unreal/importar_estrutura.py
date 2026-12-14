"""Importa chacara_estrutura.fbx peça por peça (sem juntar numa malha só, o que quebrava a geometria),
com os vértices em coordenadas absolutas: cada peça vai na origem do nível.
Os materiais não são reimportados: cada slot recebe o material de mesmo nome já existente
(/Game/Chacara/Estrutura/<nome>) ou a troca realista de /Game/Chacara/Materiais.
"""
import unreal

FBX = "E:/Claude/chacara-film/unreal/chacara_estrutura.fbx"
DST = "/Game/Chacara/Pecas"
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

if eal.does_directory_exist(DST):
    eal.delete_directory(DST)

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
sd = ui.static_mesh_import_data
sd.set_editor_property("combine_meshes", False)
sd.set_editor_property("transform_vertex_to_absolute", True)
sd.set_editor_property("bake_pivot_in_vertex", False)
sd.set_editor_property("auto_generate_collision", False)
sd.set_editor_property("generate_lightmap_u_vs", False)
sd.set_editor_property("remove_degenerates", True)
sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)

t = unreal.AssetImportTask()
t.filename = FBX
t.destination_path = DST
t.automated = True
t.replace_existing = True
t.save = False
t.options = ui
at.import_asset_tasks([t])

troca = {"ortofoto": "/Game/Chacara/Materiais/M_Chao", "entorno": "/Game/Chacara/Materiais/M_Entorno",
         "telha": "/Game/Chacara/Materiais/M_Telha", "telha_desbotada": "/Game/Chacara/Materiais/MI_Telha_Desbotada"}
cache = {}
n = 0
for p in eal.list_assets(DST, recursive=True, include_folder=False):
    a = eal.load_asset(p)
    if not isinstance(a, unreal.StaticMesh):
        continue
    for i, s in enumerate(a.static_materials):
        nome = str(s.material_slot_name)
        path = troca.get(nome, f"/Game/Chacara/Estrutura/{nome}")
        if path not in cache:
            cache[path] = eal.load_asset(path) if eal.does_asset_exist(path) else None
        if cache[path]:
            a.set_material(i, cache[path])
        else:
            print("sem material", nome, "em", a.get_name())
    eal.save_loaded_asset(a)
    n += 1
print("pecas importadas", n)
