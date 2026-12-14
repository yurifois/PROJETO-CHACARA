import unreal
for d in ("/Game/Fab", "/Game/Chacara"):
    unreal.EditorAssetLibrary.save_directory(d, only_if_is_dirty=True, recursive=True)
print("salvo")
