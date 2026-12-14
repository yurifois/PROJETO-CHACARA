"""Levantamento: desenha sobre a ortofoto tudo o que está no modelo (data.js + árvores) para conferir posição e perímetro.
Uso: python tools/levantamento.py dados.json pasta_saida   (dados.json = consts de data.js em JSON)"""
import json, math, sys
from PIL import Image, ImageDraw
D = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]
geo = json.load(open("src/site-data.json", encoding="utf-8"))
OX, OZ, OW, OD = geo["geo"]["orthoRect"]
im = Image.open("src/assets/site/ortho.jpg").convert("RGB"); W, H = im.size
dr = ImageDraw.Draw(im, "RGBA")
P = lambda x, z: ((x - OX) / OW * W, (z - OZ) / OD * H)
def poly(pts, col, w=3, fill=None):
    q = [P(*p) for p in pts]
    if fill: dr.polygon(q, fill=fill)
    dr.line(q + [q[0]], fill=col, width=w)
def rect(r, col, w=3, fill=None): x0, z0, x1, z1 = r; poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], col, w, fill)
def orect(c, w_, d, rot, col, w=3, fill=None):
    a = math.radians(rot); co, si = math.cos(a), math.sin(a)
    pts = [(c[0] + lx * co + lz * si, c[1] - lx * si + lz * co) for lx, lz in [(-w_/2, -d/2), (w_/2, -d/2), (w_/2, d/2), (-w_/2, d/2)]]
    poly(pts, col, w, fill)
def line(pts, col, w=3): dr.line([P(*p) for p in pts], fill=col, width=w)
def circ(x, z, r, col, w=2):
    (a, b), (c, d) = P(x - r, z - r), P(x + r, z + r); dr.ellipse([a, b, c, d], outline=col, width=w)
def text(x, z, t, col=(255, 255, 255)):
    px, pz = P(x, z); dr.text((px + 1, pz + 1), t, fill=(0, 0, 0)); dr.text((px, pz), t, fill=col)
RED, YEL, CY, MAG, OR, WH, BL = (255, 40, 40), (255, 230, 0), (0, 230, 255), (255, 0, 220), (255, 140, 0), (255, 255, 255), (60, 120, 255)
for h in D["HOUSES"]:
    if "r" in h: rect(h["r"], RED); x0, z0, x1, z1 = h["r"]; text((x0 + x1) / 2 - 3, (z0 + z1) / 2, h["id"])
    else: orect(h["c"], h["w"], h["d"], h.get("rot", 0), RED); text(h["c"][0] - 3, h["c"][1], h["id"])
for c in D["CARPORTS"]:
    if "r" in c: rect(c["r"], OR)
    else: orect(c["c"], c["w"], c["d"], c.get("rot", 0), OR)
poly(D["POOL"]["deck"], YEL); rect(D["POOL"]["water"], BL)
rect(D["GREENHOUSE"]["r"], YEL); rect(D["PERGOLA"]["r"], YEL); rect(D["BBQ"]["r"], YEL); rect(D["KENNEL"]["r"], YEL)
circ(*D["WATER_TOWER"]["c"], D["WATER_TOWER"]["radius"], YEL, 3); circ(*D["WINDMILL"]["c"], 1.7, YEL, 3)
line(D["GARDEN_WALL"], MAG, 4); line(D["FENCE_S6"], MAG, 3); line(D["FENCE_S7"], MAG, 3)
for p in D["HEDGE"]["paths"]: line(p, (0, 255, 90), 4)
for g in (D["GATE1"], D["GATE2"]):
    x, z = g["c"]; hw = g["width"] / 2
    line([(x, z - hw), (x, z + hw)] if g["axis"] == "z" else [(x - hw, z), (x + hw, z)], WH, 6)
for r in D["PAVED"]: rect(r, (200, 200, 200))
rect(D["FLOWERBED"], (255, 120, 180))
for x, z in D["PALMS"]: circ(x, z, 1.2, OR, 2)
for c in D["CARS"]: orect(c["c"], 4.45, 1.82, c["rot"], WH, 2)
for t in geo["trees"]:
    if len(t) > 6 and t[6]: continue
    circ(t[0], t[1], max(1.3, t[2]), CY, 1)
L = D["LOT"]; rect([L["x0"], L["z0"], L["x1"], L["z1"]], (255, 255, 255, 120), 1)
im.save(f"{OUT}/sobreposicao.jpg", quality=88)
AREAS = {"portao_frente": (-125, -40, -80, 10), "casa1_piscina": (-80, -90, -30, -25), "horta_bbq": (-30, -80, 10, -25),
         "casas3e4": (-15, -35, 35, -5), "casa2": (-50, 0, -5, 45), "catavento_meio": (-40, 30, 20, 75),
         "caseiro_canil": (40, 10, 110, 75), "fundos_portao2": (-100, 70, -55, 103)}
for k, (x0, z0, x1, z1) in AREAS.items():
    a, b = P(x0, z0); c, d = P(x1, z1)
    crop = im.crop((int(a), int(b), int(c), int(d)))
    s = 1100 / max(crop.size); crop = crop.resize((int(crop.size[0] * s), int(crop.size[1] * s)))
    crop.save(f"{OUT}/{k}.jpg", quality=88)
print("ok")
