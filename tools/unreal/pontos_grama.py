"""Gera os pontos da grama 3D a partir da ortofoto: só onde a foto mostra gramado (verde),
dentro do lote, deixando de fora trilhas de terra, pisos e telhados.
Saída: E:/Claude/chacara-film/unreal/grama.json  [[x, z], ...] em metros da maquete (como src/data.js).
Uso: python tools/unreal/pontos_grama.py [pontos_por_m2]
"""
import json, os, random, sys
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DENS = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
ORTHO = (-203.148, -108.346, 401.28, 225.72)          # x0, z0, largura, altura da ortofoto (m)
LOT = (-121, -103, 127, 101)                            # x0, z0, x1, z1
im = Image.open(os.path.join(REPO, "src", "assets", "site", "ortho.jpg")).convert("RGB")
W, H = im.size
px = im.load()
random.seed(7)
passo = (1 / DENS) ** .5
pts = []
z = LOT[1]
while z < LOT[3]:
    x = LOT[0]
    while x < LOT[2]:
        jx, jz = x + random.uniform(0, passo), z + random.uniform(0, passo)
        u = int((jx - ORTHO[0]) / ORTHO[2] * W)
        v = int((jz - ORTHO[1]) / ORTHO[3] * H)
        if 0 <= u < W and 0 <= v < H:
            r, g, b = px[u, v]
            if g > r * 1.04 and g > b * 1.08 and g < 235:   # verde de gramado; descarta terra, piso, telha, céu claro
                pts.append([round(jx, 2), round(jz, 2)])
        x += passo
    z += passo
dest = "E:/Claude/chacara-film/unreal/grama.json"
json.dump(pts, open(dest, "w"), separators=(",", ":"))
print(len(pts), "pontos de grama ->", dest)
