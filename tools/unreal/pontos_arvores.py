"""Árvores tiradas da ortofoto (src/assets/site/ortho.jpg): copas verde-escuras e copas amarelas
(sibipirunas floridas) viram pontos com raio. Grava E:/Claude/chacara-film/unreal/arvores.json como
[[x, z, raio_m, flor], ...] em metros da maquete. Rode fora do Unreal: python tools/unreal/pontos_arvores.py
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X0, Z0, WW, HH = -203.148, -108.346, 401.28, 225.72
RES = .5  # m por pixel na análise
cena = json.load(open("E:/Claude/chacara-film/cena.json", encoding="utf8"))
im = Image.open(os.path.join(REPO, "src/assets/site/ortho.jpg")).convert("RGB")
nw, nh = int(WW / RES), int(HH / RES)
a = np.asarray(im.resize((nw, nh), Image.LANCZOS)).astype(np.float32) / 255
r, g, b = a[..., 0], a[..., 1], a[..., 2]
v = a.max(-1); mn = a.min(-1); s = (v - mn) / np.maximum(v, 1e-3)
# textura (copas são ásperas; gramado é liso)
lum = a.mean(-1)
tex = ndi.generic_filter(lum, np.std, size=3)
# copa = verde e mais escura que o gramado em volta (fundo local de ~15 m), ou escura de vez (mata)
fundo = ndi.median_filter(lum, size=31)
verde_escuro = (g >= r * .98) & (g >= b) & (((v < .42) & (s > .18)) | (lum < fundo * .86))
amarelo = (r > .45) & (g > .42) & (b < .3) & (s > .45) & (tex > .035)
copa = verde_escuro | amarelo
copa = ndi.binary_opening(copa, iterations=1)
copa = ndi.binary_closing(copa, iterations=2)
copa = ndi.binary_fill_holes(copa)
lab, n = ndi.label(copa)
tam = ndi.sum(copa, lab, range(1, n + 1))
copa = np.isin(lab, np.nonzero(tam >= 10)[0] + 1)   # >= 2,5 m²

ZZ, XX = np.mgrid[0:nh, 0:nw]
xm, zm = X0 + (XX + .5) * RES, Z0 + (ZZ + .5) * RES
bloq = np.zeros_like(copa)
def ret(x0, z0, x1, z1, m=2.2):   # margem: sombra das casas não é copa
    global bloq
    bloq |= (xm > min(x0, x1) - m) & (xm < max(x0, x1) + m) & (zm > min(z0, z1) - m) & (zm < max(z0, z1) + m)
def item(h):
    if "r" in h:
        ret(*h["r"])
    else:
        cx, cz = h["c"]; L = max(h["w"], h["d"]) / 2 + 1
        ret(cx - L, cz - L, cx + L, cz + L, 0)
for h in cena["HOUSES"] + cena["CARPORTS"] + [cena["GREENHOUSE"], cena["PERGOLA"]]:
    item(h)
ret(*cena["FLOWERBED"], 1.5)
gw = cena["GARDEN_WALL"]
for (ax, az), (bx, bz) in zip(gw, gw[1:]):
    ret(ax, az, bx, bz, 1.5)
dk = cena["POOL"]["deck"]
ret(min(p[0] for p in dk), min(p[1] for p in dk), max(p[0] for p in dk), max(p[1] for p in dk))
for x, z in cena["PALMS"]:
    bloq |= (xm - x) ** 2 + (zm - z) ** 2 < 3.2 ** 2
for x, z in [(-27.5, -4.1), (-41.6, -50.5), (-40, -44.2), (-33.5, 9.5), (-2.5, -29.5)]:
    bloq |= (xm - x) ** 2 + (zm - z) ** 2 < 2.5 ** 2
copa &= ~bloq

arv = []
m = copa.copy()
dt = ndi.distance_transform_edt(m) * RES
while True:
    i = int(np.argmax(dt)); d = dt.flat[i]
    if d < 1.0:
        break
    zi, xi = divmod(i, nw)
    rr = min(9.0, d * 1.15 + .4)
    disco = (XX - xi) ** 2 + (ZZ - zi) ** 2 <= (rr / RES) ** 2
    flor = float(amarelo[disco & copa].mean()) if (disco & copa).any() else 0
    arv.append([round(float(xm[zi, xi]), 2), round(float(zm[zi, xi]), 2), round(rr, 2), 1 if flor > .25 else 0])
    tira = (XX - xi) ** 2 + (ZZ - zi) ** 2 <= (rr * .8 / RES) ** 2
    m &= ~tira
    # atualiza a distância só na vizinhança
    y0, y1 = max(0, zi - 40), min(nh, zi + 41); x0, x1 = max(0, xi - 40), min(nw, xi + 41)
    sub = ndi.distance_transform_edt(np.pad(m[y0:y1, x0:x1], 20, constant_values=True))[20:-20, 20:-20] * RES
    dt[y0:y1, x0:x1] = np.where(m[y0:y1, x0:x1], np.minimum(dt[y0:y1, x0:x1], sub), 0)
json.dump(arv, open("E:/Claude/chacara-film/unreal/arvores.json", "w"))
print("arvores", len(arv), "floridas", sum(t[3] for t in arv))
