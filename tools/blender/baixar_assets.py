"""Baixa do Poly Haven (CC0) as plantas, texturas e o céu do filme da Chácara Fênix.

Destino: E:\\Claude\\blueprint\\polyhaven (ou $BLUEPRINT_ASSETS), registrado em assets.json, o mesmo índice
usado pelo kit da skill blueprint. O que já está no disco é pulado.
Uso: python tools/blender/baixar_assets.py
"""
import json
import os
import urllib.request

ROOT = os.environ.get("BLUEPRINT_ASSETS", r"E:\Claude\blueprint\polyhaven")
UA = {"User-Agent": "chacara-fenix-asset-fetch"}
# árvores de copa larga (cerrado/jardim), arbustos da cerca viva, grama e flores dos canteiros
MODELS = {"island_tree_01": "1k", "island_tree_02": "1k", "jacaranda_tree": "1k", "searsia_lucida": "1k",
          "tree_small_02": "1k", "shrub_02": "1k", "shrub_03": "1k", "shrub_04": "1k", "grass_bermuda_01": "1k",
          "grass_medium_02": "1k", "flower_gazania": "1k", "periwinkle_plant": "1k"}
TEXTURES = ["corrugated_iron", "asbestos_sheet", "clay_roof_tiles_02", "clay_plaster", "cracked_red_ground",
            "dirt_floor", "concrete_tiles", "grass_path_2", "brown_planks_03", "gravel_concrete"]
HDRI = ["kloofendal_48d_partly_cloudy_puresky"]


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()
    open(path, "wb").write(data)


def api(kind, i):
    return json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/{kind}/{i}", headers=UA), timeout=60).read())


path = os.path.join(ROOT, "assets.json")
meta = json.load(open(path)) if os.path.exists(path) else {}
for i, res in MODELS.items():
    f = api("files", i).get("gltf", {}).get(res, {}).get("gltf")
    if not f:
        print("modelo sem glTF:", i)
        continue
    d = os.path.join(ROOT, i)
    get(f["url"], os.path.join(d, os.path.basename(f["url"])))
    for rel, inc in f.get("include", {}).items():
        get(inc["url"], os.path.join(d, rel))
    meta[i] = os.path.join(d, os.path.basename(f["url"]))
    print("modelo", i, flush=True)
for i in TEXTURES:
    f = api("files", i)
    d = os.path.join(ROOT, i)
    out = {}
    for key, name in [("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"), ("Displacement", "disp"), ("AO", "ao")]:
        if key in f and "2k" in f[key]:
            u = f[key]["2k"]["jpg"]["url"] if "jpg" in f[key]["2k"] else f[key]["2k"]["png"]["url"]
            p = os.path.join(d, f"{name}{os.path.splitext(u)[1]}")
            get(u, p)
            out[name] = p
    out["dims_mm"] = api("info", i).get("dimensions")
    meta[i] = out
    print("textura", i, out.get("dims_mm"), flush=True)
for i in HDRI:
    u = api("files", i)["hdri"]["4k"]["hdr"]["url"]
    p = os.path.join(ROOT, i, os.path.basename(u))
    get(u, p)
    meta[i] = p
    print("céu", i, flush=True)
json.dump(meta, open(path, "w"), indent=1)
print("pronto")
