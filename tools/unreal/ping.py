import unreal
print("UE", unreal.SystemLibrary.get_engine_version())
print("nivel", unreal.EditorLevelLibrary.get_editor_world().get_path_name())
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for path in ["/Game/Fab", "/Game/Megascans", "/Game/Chacara"]:
    assets = reg.get_assets_by_path(path, recursive=True)
    print(path, len(assets))
