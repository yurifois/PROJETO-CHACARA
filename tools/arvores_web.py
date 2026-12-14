"""Leva para o site as mesmas árvores da Unreal: posições e copas de tools/unreal/pontos_arvores.py
(arquivo E:/Claude/chacara-film/unreal/arvores.json) e a mata em volta, fora da ortofoto.
Cada árvore: [x, z, raio, r, g, b] com a cor da copa tirada da ortofoto; sibipirunas floridas em amarelo.
A mata em volta ganha um 7º campo = 1 (o site pode pular no celular).
Uso: python tools/arvores_web.py
"""
import json, math, random
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
SITE = RAIZ / "src/site-data.json"
ARV = Path("E:/Claude/chacara-film/unreal/arvores.json")

dados = json.loads(SITE.read_text(encoding="utf-8"))
X0, Z0, WW, HH = dados["geo"]["orthoRect"]
img = Image.open(RAIZ / "src/assets/site/ortho.jpg").convert("RGB")
IW, IH = img.size
px = img.load()


def cor(x, z, r):
    """média da copa na ortofoto (miolo do círculo), para a árvore ter o tom da foto."""
    cx, cy = (x - X0) / WW * IW, (z - Z0) / HH * IH
    rp = max(2, r * .6 / WW * IW)
    soma, n = [0, 0, 0], 0
    for k in range(24):
        a, d = k * 2.39996, rp * math.sqrt((k + .5) / 24)
        u, v = int(cx + d * math.cos(a)), int(cy + d * math.sin(a))
        if 0 <= u < IW and 0 <= v < IH:
            p = px[u, v]
            soma = [s + c for s, c in zip(soma, p)]
            n += 1
    return [round(s / n) for s in soma] if n else [52, 68, 46]


arvores = []
for x, z, r, flor in json.loads(ARV.read_text(encoding="utf-8")):
    c = [196, 170, 52] if flor else cor(x, z, r)
    arvores.append([round(x, 2), round(z, 2), round(r, 2), *c])

# mata em volta: mesma grade do montar_cena.py (17 m, elipse de 560 × 460 m), fora da ortofoto
random.seed(7)
OX1, OZ1 = X0 + WW, Z0 + HH
n_mata = 0
for gx in range(-560, 561, 17):
    for gz in range(-460, 461, 17):
        x, z = gx + random.uniform(-6, 6), gz + random.uniform(-6, 6)
        if X0 + 4 < x < OX1 - 4 and Z0 + 4 < z < OZ1 - 4:
            continue
        if math.hypot(x / 560, z / 460) > 1:
            continue
        g = random.uniform(.85, 1.1)
        arvores.append([round(x, 2), round(z, 2), round(random.uniform(8, 12), 2),
                        round(44 * g), round(60 * g), round(40 * g), 1])
        n_mata += 1

dados["trees"] = arvores
SITE.write_text(json.dumps(dados, separators=(",", ":")), encoding="utf-8")
print("arvores", len(arvores) - n_mata, "| mata em volta", n_mata)
