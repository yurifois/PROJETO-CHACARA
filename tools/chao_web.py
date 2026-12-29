"""Foto de chão da maquete ao vivo (src/assets/site/chao.jpg), feita da ortofoto do drone:
gramado fechado como nas fotos de perto, terra só nas estradas e terreiros de verdade, sem copas nem telhados pintados no chão.
Também gera telhados.jpg (ortofoto menor, só para a cor dos telhados) e marca em site-data.json as árvores de flor amarela.
  python tools/chao_web.py"""
import json, os, re, subprocess, sys
import cv2, numpy as np
from scipy.ndimage import gaussian_filter as gf
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); S = os.path.join(R, "src", "assets", "site")
site = json.load(open(os.path.join(R, "src", "site-data.json"), encoding="utf8")); OX, OZ, OW, OD = site["geo"]["orthoRect"]
D = json.loads(subprocess.check_output(["node", "-e", "const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');console.log(JSON.stringify(new Function(s+';return {HOUSES,HEDGE,CARPORTS,POOL,GREENHOUSE,BBQ,WATER_TOWER,PERGOLA}')()))", os.path.join(R, "src", "data.js")]))
im = cv2.imread(os.path.join(S, "ortho.jpg"))[:, :, ::-1].astype(np.float32) / 255; H, W = im.shape[:2]; E = W / OW
px = lambda P: np.array([[(x - OX) * E, (z - OZ) * E] for x, z in P], np.float32).round().astype(np.int32)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def poly(P, inflar=0):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [px(P)], 255)
    return cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=int(inflar * E)) if inflar else m
def ret(r): return [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
def gir(c, w, d, rot):
    a = np.radians(rot); c_, s_ = np.cos(a), np.sin(a); return [(c[0] + u * c_ + v * s_, c[1] - u * s_ + v * c_) for u, v in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]
r, g, b = im[..., 0], im[..., 1], im[..., 2]; lum = im @ np.float32([.299, .587, .114])
# construções: o que a foto mostra ali é telhado
obra = np.zeros((H, W), np.uint8)
for h in D["HOUSES"] + D["CARPORTS"]: obra |= poly(ret(h["r"]) if "r" in h else gir(h["c"], h["w"], h["d"], h.get("rot", 0)), 1.7)
for q in (D["GREENHOUSE"]["r"], D["PERGOLA"]["r"], D["BBQ"]["r"], D["BBQ"]["shade"], [-47, -86, -41, -79]): obra |= poly(ret(q), .9)
obra |= poly(D["POOL"]["deck"], .6)
lote = poly(D["HEDGE"]["paths"][1] + D["HEDGE"]["paths"][0])
dentro = gf(lote.astype(np.float32) / 255, 3)[..., None]
liso = np.stack([gf(im[..., k], 1.6) for k in range(3)], -1); rg = liso[..., 0] - liso[..., 1]; rb = liso[..., 0] - liso[..., 2]; L_ = liso.max(-1)
bege = ss(.03, .08, rg) * ss(.62, .8, L_); v = 1 - (obra > 0).astype(np.float32)
flor = (rg > -.02) & (liso[..., 1] - liso[..., 2] > .2)          # flor amarela na copa não é terra
rng = np.random.default_rng(3); nz = lambda e: (lambda q: (q - q.mean()) / q.std())(gf(rng.standard_normal((H, W)).astype(np.float32), e))
n1, n2, n3 = nz(26), nz(7), nz(1.4)
# estradas e trilhas, seguidas na foto (pontos na foto reduzida a 1800 px; largura em metros; f = faixa de grama no meio)
RUAS = [([(405, 458), (440, 460), (470, 462), (530, 468), (600, 480), (680, 482), (760, 474), (800, 466), (850, 462)], 3.3, 0),
        ([(598, 365), (620, 388), (650, 405), (690, 426), (740, 448), (790, 466)], 2.7, .5),
        ([(700, 165), (692, 142), (665, 130), (625, 135), (598, 152), (586, 180), (581, 230), (581, 290), (588, 335), (598, 365)], 2.6, .45),
        ([(455, 385), (445, 340), (442, 290), (447, 250), (462, 222), (490, 198), (530, 180), (565, 165), (598, 152)], 2.6, .75),
        ([(462, 462), (467, 510), (472, 580), (486, 650), (512, 705), (532, 770), (548, 820), (562, 865)], 2.4, .8),
        ([(530, 462), (527, 425), (538, 385), (548, 350)], .9, 0), ([(968, 425), (960, 445), (948, 463)], 1.7, 0),
        ([(885, 482), (920, 498), (955, 520)], 2.3, .9), ([(790, 893), (850, 862), (905, 800), (950, 762), (985, 748), (1030, 752), (1115, 765)], 2.0, .4),
        ([(965, 738), (1000, 760), (1045, 778)], 1.6, 0), ([(740, 345), (735, 310), (728, 280), (716, 235)], .9, 0)]
rua = np.zeros((H, W), np.float32); f_ = W / 1800
for P, larg, meio in RUAS:
    q = (np.array(P, np.float32) * f_); t = np.linspace(0, len(q) - 1, 40 * len(q)); k_ = np.arange(len(q))
    from scipy.interpolate import PchipInterpolator as I
    c = np.stack([I(k_, q[:, 0])(t), I(k_, q[:, 1])(t)], 1).round().astype(np.int32)
    m = np.zeros((H, W), np.uint8); cv2.polylines(m, [c], False, 255); d = cv2.distanceTransform(255 - m, cv2.DIST_L2, 5) / E + .22 * n2 + .1 * n3
    w = 1 - ss(larg / 2 - .25, larg / 2 + .35, d)
    if meio: w *= 1 - meio * (1 - ss(larg * .12, larg * .24, d))
    rua = np.maximum(rua, w)
largo = np.exp(-(((np.mgrid[0:H, 0:W][1] / f_ - 832) / 46) ** 2 + ((np.mgrid[0:H, 0:W][0] / f_ - 458) / 17) ** 2)) * bege * 1.5
nucleo = np.maximum(ss(.10, .17, rg), 0) * ss(.1, .22, rb); nucleo[flor] = 0
nucleo = np.where(obra > 0, np.clip(gf(nucleo * v, 14) / (gf(v, 14) + 1e-3), 0, 1), nucleo)
caseiro = ss(1090, 1130, np.mgrid[0:H, 0:W][1] / f_) * (1 - ss(1420, 1440, np.mgrid[0:H, 0:W][1] / f_)) * ss(520, 550, np.mgrid[0:H, 0:W][0] / f_) * (1 - ss(700, 725, np.mgrid[0:H, 0:W][0] / f_))
nucleo *= .35 + .85 * caseiro
patio = np.zeros((H, W), np.uint8)      # terreiro do caseiro e quintal das galinhas: chão batido contínuo
for P in ([(1140, 590), (1170, 566), (1236, 560), (1244, 646), (1172, 648), (1165, 615)], [(1262, 612), (1330, 580), (1372, 588), (1402, 662), (1330, 690), (1290, 704), (1236, 706), (1236, 684)]):
    cv2.fillPoly(patio, [(np.array(P, np.float32) * f_).astype(np.int32)], 255)
nucleo = np.maximum(nucleo, .8 * ss(.35, .75, gf(patio.astype(np.float32) / 255, 9) + .13 * n2 + .06 * n3))
terra = np.maximum(ss(.35, .7, gf(nucleo, 2) + .08 * n2 + .05 * n3), np.clip(np.maximum(rua, ss(.5, .9, largo + .1 * n2)), 0, 1))
seco = np.clip(ss(.0, .075, gf(np.where(flor, 0, rg), 5)) * ss(.4, .58, gf(L_, 5)), 0, 1) * v * (1 - terra)      # capim seco onde a foto é pálida
verde = np.float32([.272, .400, .188]) * (1 + .035 * n1 + .04 * n2 + .05 * n3)[..., None]
# onde a foto mostra o próprio gramado (claro, sem copa), a variação dela manda
gram = ss(.30, .42, gf(lum, 2)) * v * (1 - terra); lg = gf(lum, 1.2); md = gf(lg * gram, 40) / (gf(gram, 40) + 1e-3)
verde = verde * (1 + np.clip((lg - md) * 1.5, -.22, .25) * gram)[..., None]
palha = np.float32([.425, .445, .240]) * (1 + .05 * n2 + .06 * n3 + np.clip((lg - md), -.15, .2) * gram)[..., None]
tx = lambda f: f[..., None]; k_ = tx(.72 * seco * ss(-1.2, 1.0, n2 + n3 * .6 + 1.2 * (seco - .5)))
grama = verde * (1 - k_) + palha * k_
cl = np.clip(gf(lum, 1.2), .4, .8); vm = tx(ss(.12, .2, gf(rg, 3)))
barro = (np.float32([.715, .570, .455]) * (1 - vm) + np.float32([.640, .400, .285]) * vm) * (.68 + .5 * tx(cl)) * (1 + .04 * n2 + .05 * n3)[..., None]
novo = grama * (1 - tx(terra)) + barro * tx(terra)
fora = im.copy()
sai = np.clip(novo * dentro + fora * (1 - dentro), 0, 1)
gv = lambda n, a, q: cv2.imwrite(os.path.join(S, n), (a[:, :, ::-1] * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
gv("chao.jpg", sai, 84); gv("telhados.jpg", cv2.resize(im, (2000, 1125), interpolation=cv2.INTER_AREA), 84)
# árvores: quanto da copa está amarelo na foto
am = gf(((r > .5) & (g > .42) & (b < .3) & (r - b > .3) & (np.abs(r - g) < .2)).astype(np.float32), 2); k = 0
for t in site["trees"]:
    x, z, ra = t[:3]; i, j, q = int((x - OX) * E), int((z - OZ) * E), max(3, int(ra * E * .8)); c = am[max(0, j - q):j + q, max(0, i - q):i + q]
    f = float(c.mean()) if c.size else 0; f = round(min(1, f * 4), 2) if f > .07 else 0
    while len(t) < 7: t.append(0)
    t[7:] = [f] if f else []; k += f > 0
json.dump(site, open(os.path.join(R, "src", "site-data.json"), "w", encoding="utf8"), separators=(",", ":"))
print("árvores floridas", k, [os.path.getsize(os.path.join(S, n)) // 1024 for n in ("chao.jpg", "telhados.jpg")])
cv2.imwrite("E:/Claude/chacara-film/realista/web/chao.jpg", (cv2.resize(sai, (1800, 1012), interpolation=cv2.INTER_AREA)[:, :, ::-1] * 255).astype(np.uint8))
