"""Importa as árvores Poly Haven (glTF 1k, E:/Claude/blueprint/polyhaven) para /Game/Chacara/Arvores.
Copas largas e escuras como as das fotos (cerrado), no lugar dos bordos do pacote de exemplo."""
import os, unreal
PH = "E:/Claude/blueprint/polyhaven"
DST = "/Game/Chacara/Arvores"
eal = unreal.EditorAssetLibrary
tarefas = []
for nome in ["island_tree_01", "island_tree_02", "jacaranda_tree", "tree_small_02", "searsia_lucida"]:
    pasta = f"{DST}/{nome}"
    if eal.does_directory_exist(pasta) and eal.list_assets(pasta):
        continue
    arq = [f for f in os.listdir(f"{PH}/{nome}") if f.endswith(".gltf")]
    if not arq:
        print("sem gltf", nome); continue
    t = unreal.AssetImportTask()
    t.filename = f"{PH}/{nome}/{arq[0]}"
    t.destination_path = pasta
    t.automated = True
    t.save = True
    t.replace_existing = True
    tarefas.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tarefas)
for p in eal.list_assets(DST, recursive=True):
    a = eal.load_asset(p)
    if isinstance(a, unreal.StaticMesh):
        b = a.get_bounding_box()
        print("MESH", p, round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z), [m.material_slot_name for m in a.static_materials])
