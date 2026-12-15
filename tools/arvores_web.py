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

# o site mostra só a chácara: nada de árvore fora da cerca viva (pedido do Yuri, 15/12/2026).
# Em volta fica só a imagem de satélite. A mata em volta continua só no filme (montar_cena.py).
import subprocess
HEDGE = json.loads(subprocess.check_output(["node", "-e",
    "const s=require('fs').readFileSync(process.argv[1],'utf8');console.log(JSON.stringify(new Function(s+';return HEDGE')()))",
    str(RAIZ / "src/data.js")]))
anel = HEDGE["paths"][1] + HEDGE["paths"][0]   # da porteira dos fundos, volta toda, até a outra porteira


def dentro(x, z):
    d = False
    for (ax, az), (bx, bz) in zip(anel, anel[1:] + anel[:1]):
        if (az > z) != (bz > z) and x < ax + (z - az) * (bx - ax) / (bz - az):
            d = not d
    return d


def longe_da_cerca(x, z, folga):
    for (ax, az), (bx, bz) in zip(anel, anel[1:] + anel[:1]):
        dx, dz = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1)))
        if math.hypot(x - ax - t * dx, z - az - t * dz) < folga:
            return False
    return True


antes = len(arvores)
arvores = [a for a in arvores if dentro(a[0], a[1]) and longe_da_cerca(a[0], a[1], HEDGE["w"] / 2 + .3)]
n_mata = 0
print("fora da chácara, tiradas:", antes - len(arvores))

dados["trees"] = arvores
SITE.write_text(json.dumps(dados, separators=(",", ":")), encoding="utf-8")
print("arvores", len(arvores) - n_mata, "| mata em volta", n_mata)
