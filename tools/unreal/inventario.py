"""Lista as malhas e materiais importados do Fab (tudo em /Game fora de ArchvisProject e Chacara)."""
import unreal

reg = unreal.AssetRegistryHelpers.get_asset_registry()
skip = ("/Game/ArchvisProject", "/Game/Chacara", "/Game/Main", "/Game/Collections", "/Game/Developers", "/Game/Movies")
pastas = {}
for a in reg.get_assets_by_path("/Game", recursive=True):
    p = str(a.package_path)
    if p.startswith(skip):
        continue
    cls = str(a.asset_class_path.asset_name)
    if cls in ("StaticMesh", "Material", "MaterialInstanceConstant", "FoliageType_InstancedStaticMesh"):
        pastas.setdefault(p, []).append(f"{cls[:4]}:{a.asset_name}")
for p in sorted(pastas):
    print(p, "|", ", ".join(sorted(pastas[p])[:40]))
