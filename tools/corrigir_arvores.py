"""Confere as árvores com a ortofoto e corrige (levantamento de 14/12/2026).
1) detecta as copas na foto (verde/amarelo escuro ou com textura de folhagem);
2) tira as árvores cuja copa cai em gramado, terra ou telhado;
3) põe árvores novas onde há copa na foto e nenhuma árvore no modelo (círculos pelo centro mais largo da copa).
Fica de fora: construções, coqueiros (PALMS) e a faixa da cerca viva.
Lê e grava E:/Claude/chacara-film/unreal/arvores.json ([x, z, raio, flor]); depois rode tools/arvores_web.py.
Uso: python tools/corrigir_arvores.py dados.json   (dados.json = consts de data.js em JSON)"""
import json, math, sys
import cv2, numpy as np
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
ARV = Path("E:/Claude/chacara-film/unreal/arvores.json")
D = json.load(open(sys.argv[1], encoding="utf-8"))
geo = json.load(open(RAIZ / "src/site-data.json", encoding="utf-8"))
OX, OZ, OW, OD = geo["geo"]["orthoRect"]
im = cv2.imread(str(RAIZ / "src/assets/site/ortho.jpg")); H, W, _ = im.shape
f = im.astype(np.float32); b, g, r = f[..., 0], f[..., 1], f[..., 2]
lum = .299 * r + .587 * g + .114 * b
mu = cv2.blur(lum, (9, 9)); sd = np.sqrt(np.maximum(cv2.blur(lum * lum, (9, 9)) - mu * mu, 0))
hue = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 0].astype(np.float32)
veg = (hue > 20) & (hue < 95)
lb = cv2.blur(lum, (7, 7))
# copa escura, ou sibipiruna florida (amarela e com textura), ou folhagem clara com muita textura;
# gramado com mudas (claro e liso) fica de fora
can = (veg & ((lb < 100) | ((hue < 32) & (sd > 25) & (lb < 175)))).astype(np.uint8)
can = cv2.morphologyEx(can, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
can = cv2.morphologyEx(can, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(can)
can = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 450]).astype(np.uint8)  # >= 4,5 m²
# grade de trabalho: 2 px por metro
K = 2.0; GW, GH = int(OW * K), int(OD * K)
can = cv2.resize(can, (GW, GH), interpolation=cv2.INTER_AREA)
claro = cv2.resize(lb, (GW, GH), interpolation=cv2.INTER_AREA)
P = lambda x, z: (int(round((x - OX) * K)), int(round((z - OZ) * K)))
excl = np.zeros((GH, GW), np.uint8)
def rect(r_, m=1.0):
    x0, z0, x1, z1 = r_; cv2.rectangle(excl, P(min(x0, x1) - m, min(z0, z1) - m), P(max(x0, x1) + m, max(z0, z1) + m), 1, -1)
def orect(c, w, d, rot, m=1.0):
    a = math.radians(rot); co, si = math.cos(a), math.sin(a); w, d = w / 2 + m, d / 2 + m
    pts = np.array([P(c[0] + lx * co + lz * si, c[1] - lx * si + lz * co) for lx, lz in [(-w, -d), (w, -d), (w, d), (-w, d)]], np.int32)
    cv2.fillPoly(excl, [pts], 1)
for h in D["HOUSES"] + D["CARPORTS"]:
    rect(h["r"]) if "r" in h else orect(h["c"], h["w"], h["d"], h.get("rot", 0))
for k in ("GREENHOUSE", "PERGOLA", "BBQ", "KENNEL"): rect(D[k]["r"])
rect(D["POOL"]["water"], 4)
for x, z in D["PALMS"]: cv2.circle(excl, P(x, z), int(2.6 * K), 1, -1)
cerca = np.zeros((GH, GW), np.uint8)
for p in D["HEDGE"]["paths"]:
    for a, c in zip(p, p[1:]): cv2.line(cerca, P(*a), P(*c), 1, int(2 * 2.2 * K))
def frac(x, z, rad):
    m = np.zeros((GH, GW), np.uint8); cv2.circle(m, P(x, z), max(2, int(rad * K)), 1, -1)
    n = m.sum(); return (can[m > 0].sum() / n) if n else 0, (excl[m > 0].sum() / n) if n else 0
arv = json.loads(ARV.read_text(encoding="utf-8"))
dentro = lambda x, z: OX + 3 < x < OX + OW - 3 and OZ + 3 < z < OZ + OD - 3
manter, tiradas = [], []
for t in arv:
    x, z, rad, flor = t
    if not dentro(x, z): manter.append(t); continue
    fc, fe = frac(x, z, max(1.3, rad) * .7)
    ix, iz = P(x, z)
    no_predio = 0 <= ix < GW and 0 <= iz < GH and excl[iz, ix] and fe > .5
    if no_predio: tiradas.append(t); continue
    mm = np.zeros((GH, GW), np.uint8); cv2.circle(mm, (ix, iz), max(2, int(max(1.3, rad) * .7 * K)), 1, -1)
    # só sai a árvore cuja copa é claramente gramado ou terra clara (sombra de gramado e arbusto claro ficam)
    if fc >= .25 or claro[mm > 0].mean() < 140: manter.append(t); continue
    # copa maior que a da foto: recentra na copa de verdade e encolhe, se der
    m = np.zeros((GH, GW), np.uint8); cv2.circle(m, (ix, iz), max(2, int(max(1.3, rad) * K)), 1, -1)
    ys, xs = np.nonzero(m & can)
    if len(xs) >= 6:
        nx, nz = xs.mean() / K + OX, ys.mean() / K + OZ; nr = math.sqrt(len(xs) / math.pi) / K
        if nr >= 1.0 and frac(nx, nz, nr * .7)[0] >= .5:
            manter.append([round(float(nx), 2), round(float(nz), 2), round(float(nr), 2), flor]); continue
    tiradas.append(t)
cob = np.zeros((GH, GW), np.uint8)
for x, z, rad, _ in manter:
    if dentro(x, z): cv2.circle(cob, P(x, z), int(max(1.3, rad) * .85 * K), 1, -1)
falta = ((can > 0) & (cob == 0) & (excl == 0) & (cerca == 0)).astype(np.uint8)
falta = cv2.morphologyEx(falta, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
falta[:6, :] = falta[-6:, :] = 0; falta[:, :6] = falta[:, -6:] = 0
novas = []
while True:
    dt = cv2.distanceTransform(falta, cv2.DIST_L2, 5)
    iz, ix = np.unravel_index(np.argmax(dt), dt.shape); m = dt[iz, ix] / K
    if m < 1.0: break
    rad = min(m * 1.08, 7.5); x, z = ix / K + OX, iz / K + OZ
    px, py = int((x - OX) / OW * W), int((z - OZ) / OD * H); k = max(2, int(rad * .5 * W / OW))
    bgr = im[max(0, py - k):py + k, max(0, px - k):px + k].reshape(-1, 3).mean(0)
    flor = int(bgr[2] > 120 and bgr[2] > bgr[1] * .92)
    novas.append([round(float(x), 2), round(float(z), 2), round(float(rad), 2), flor])
    cv2.circle(falta, (ix, iz), int(rad * .9 * K), 0, -1)
ARV.write_text(json.dumps(manter + novas), encoding="utf-8")
json.dump({"tiradas": tiradas, "novas": novas}, open(RAIZ / "tools/levantamento_arvores.json", "w"), indent=0)
print("antes", len(arv), "| tiradas", len(tiradas), "| novas", len(novas), "| agora", len(manter) + len(novas))
