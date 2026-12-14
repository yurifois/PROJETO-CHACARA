import unreal
eal = unreal.EditorAssetLibrary
print(sorted(set(p.split("/")[-1].split(".")[0] for p in eal.list_assets("/Game/Chacara/Estrutura", recursive=False))))
