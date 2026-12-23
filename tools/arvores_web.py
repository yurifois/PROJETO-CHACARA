"""Junta as árvores escaneadas (tools/blender/arvores.py) no formato do site:
src/assets/site/copas.webp (atlas 4 ramos x 3 espécies) e src/arvores.json (galhos e posição dos ramos).
python tools/arvores_web.py E:/Claude/chacara-film/arvores
"""
import base64, json, sys
import numpy as np
from PIL import Image
D = sys.argv[1]; ESP = ["tree_small_02", "island_tree_01", "island_tree_02"]; T = 512
b64 = lambda a: base64.b64encode(a.tobytes()).decode()
at = Image.new("RGBA", (T * 4, T * 3)); out = []
ref = np.asarray(Image.open("src/assets/site/folhas.webp").convert("RGBA"), float); ref = ref[ref[..., 3] > 128][:, :3].mean(0)
for e, n in enumerate(ESP):
    ims = [np.asarray(Image.open(f"{D}/{n}_ramo{j}.png").convert("RGBA").resize((T, T), Image.LANCZOS), float) for j in range(4)]
    med = np.concatenate([a[a[..., 3] > 128][:, :3] for a in ims]).mean(0)
    print(n, "média", med.round(), "referência", ref.round())
    for j, a in enumerate(ims):
        a = a.copy(); a[..., :3] = np.clip(a[..., :3] * (ref.mean() / med.mean()), 0, 255)
        # cor da folha por baixo do transparente: sem halo escuro nas bordas
        m = a[..., 3] < 8; a[m, :3] = med * (ref.mean() / med.mean())
        at.paste(Image.fromarray(a.astype(np.uint8)), (j * T, e * T))
    z = np.load(f"{D}/{n}.npz"); g = np.load(f"{D}/{n}_galhos.npz"); H = float(z["H"])
    cx, cy = z["centro"][:2]; c = z["card"].copy()
    swap = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)      # z para cima -> y para cima
    P = lambda v: swap(v - [cx, cy, 0]) / H
    cards = np.concatenate([P(c[:, :3]), swap(c[:, 3:6]), swap(c[:, 6:9]), c[:, 12:15] / H], 1)
    # embaralha: a versão leve usa só os primeiros
    cards = cards[np.random.default_rng(3).permutation(len(cards))]
    k = {"n": n, "raio": float(z["raio"]) / H, "base": float(z["base"]) / H, "topo": float(z["topo"]) / H,
         "nc": len(cards), "cards": b64((np.clip(cards, -1.9, 1.9) * 16000).astype("<i2"))}
    for q in ("hi", "lo"):
        k[q] = {"v": b64((np.clip(P(g[q + "_v"]), -1.9, 1.9) * 16000).astype("<i2")), "n": b64((swap(g[q + "_n"]) * 127).astype("i1")),
                "t": b64(g[q + "_t"].astype("<u2"))}
        assert len(g[q + "_v"]) < 65536
    out.append(k)
at.save("src/assets/site/copas.webp", quality=86, method=6)
json.dump(out, open("src/arvores.json", "w"))
