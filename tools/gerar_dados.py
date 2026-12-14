"""Gera os dados da maquete a partir da ortofoto do drone (DJI_0565) e do satelite Esri.
Entradas (fora do repositorio): ortofoto convertida do DNG, mosaicos Esri z16/z17 e matriz A (ortofoto->satelite).
Saidas: src/assets/site/ortho.jpg, context.jpg e src/site-data.json"""
import cv2, numpy as np, json, math, random
from skimage.feature import peak_local_max
random.seed(7)
SRC = "E:/Claude/chacara-sat/"
OUT = "E:/projeto chacara fenix/PROJETO-CHACARA/src/"
S = 0.1672; CX, CY = 1215, 648          # metros por pixel (ortofoto 2400 px) e origem da cena
A = np.load(SRC + "A.npy")               # ortofoto(2400) -> pixel do mosaico z17
Z17 = (17, 48162, 71336)

def scene_to_orthopx(x, z): return x / S + CX, z / S + CY
def orthopx_to_sat(px, py): v = A @ np.array([px, py, 1.0]); return v[0], v[1]
def sat_to_lonlat(sx, sy, zoom=17, tx0=48162, ty0=71336):
    n = 2 ** zoom; X = tx0 + sx / 256; Y = ty0 + sy / 256
    return X / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))
def scene_to_lonlat(x, z): return sat_to_lonlat(*orthopx_to_sat(*scene_to_orthopx(x, z)))

# ---------- ortofoto (textura do terreno) ----------
full = cv2.imread(SRC + "ortho_full.png")          # 4000x2250
img = full.astype(np.float32) / 255
img = np.clip((img - 0.5) * 1.12 + 0.5 + 0.01, 0, 1)   # contraste leve
hsv = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
ortho = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
cv2.imwrite(OUT + "assets/site/ortho.jpg", ortho, [cv2.IMWRITE_JPEG_QUALITY, 80])
OW, OH = 2400 * S, 1350 * S
ortho_rect = [-CX * S, -CY * S, OW, OH]   # x0, z0, largura, profundidade (m)

# ---------- satelite de contexto, reprojetado no sistema da cena ----------
sat17 = cv2.imread(SRC + "sat_z17.jpg"); sat16 = cv2.imread(SRC + "sat_z16.jpg")
HALF, N = 900.0, 2048
mpp = 2 * HALF / N
gx, gz = np.meshgrid((np.arange(N) + .5) * mpp - HALF, (np.arange(N) + .5) * mpp - HALF)
px = gx / S + CX; py = gz / S + CY
sx = A[0, 0] * px + A[0, 1] * py + A[0, 2]; sy = A[1, 0] * px + A[1, 1] * py + A[1, 2]
ctx17 = cv2.remap(sat17, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_CUBIC, borderValue=(0, 0, 0))
# z16: tiles 24080.. (R=2 em volta de 24082,35669)
n17, n16 = 2 ** 17, 2 ** 16
lon = (48162 + sx / 256) / n17; lat_y = (71336 + sy / 256) / n17
sx16 = (lon * n16 - (24082 - 2)) * 256; sy16 = (lat_y * n16 - (35669 - 2)) * 256
ctx16 = cv2.remap(sat16, sx16.astype(np.float32), sy16.astype(np.float32), cv2.INTER_CUBIC, borderValue=(0, 0, 0))
valid17 = (sx > 2) & (sy > 2) & (sx < sat17.shape[1] - 2) & (sy < sat17.shape[0] - 2)
ctx = np.where(valid17[..., None], ctx17, ctx16)
cv2.imwrite(OUT + "assets/site/context.jpg", ctx, [cv2.IMWRITE_JPEG_QUALITY, 78])

# ---------- copas das arvores (mascara de vegetacao alta) ----------
im = cv2.imread("E:/projeto chacara fenix/_jpg/chacara_perimetro_ae__DJI_0565.jpg")
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
mu = cv2.blur(g, (9, 9)); sd = np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - mu * mu, 0))
H, Sa, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]; Vb = cv2.blur(V, (7, 7))
canopy = ((Vb < 120) & (sd > 9) & (H > 20) & (H < 95)) | ((Vb < 95) & (H > 15) & (H < 100))
ipe = (H > 18) & (H < 32) & (Sa > 120) & (V > 120)
canopy |= cv2.dilate(ipe.astype(np.uint8), np.ones((5, 5)), 1).astype(bool)
m = canopy.astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))

FOOT = [  # retangulos (x0,z0,x1,z1) sem arvores: construcoes e piscina
 (-67, -73, -34, -49), (-63, -47, -43, -35), (-25, -77, 3, -64), (-8, -28, 10, -11), (9, -30, 18, -22),
 (14, -23, 30, -14), (-16, -37, -8, -27), (-36, 4, -15, 27), (44, 39, 75, 53), (61, 20, 76, 39),
 (47, 18, 61, 25), (46, 59, 56, 71), (-111, -10, -107, -2)]
def free(x, z, pad=0.5):
    return not any(a - pad < x < c + pad and b - pad < z < d + pad for a, b, c, d in FOOT)

dist = cv2.distanceTransform(m, cv2.DIST_L2, 5)
rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
def colour(x, y, r):
    k = max(2, int(r * .5)); c = rgb[max(0, y - k):y + k + 1, max(0, x - k):x + k + 1].reshape(-1, 3).mean(0)
    return [int(c[0]), int(c[1]), int(c[2])]
trees = []
for (y, x) in peak_local_max(dist, min_distance=9, threshold_abs=5):
    r = float(min(dist[y, x] * S * 1.1, 7.0)); wx, wz = (x - CX) * S, (y - CY) * S
    if free(wx, wz): trees.append([round(wx, 2), round(wz, 2), round(r, 2), *colour(x, y, dist[y, x])])
# preenche as matas densas com copas menores
step = 22
for y in range(6, m.shape[0] - 6, step):
    for x in range(6, m.shape[1] - 6, step):
        jx, jy = x + random.randint(-7, 7), y + random.randint(-7, 7)
        if jy >= m.shape[0] or jx >= m.shape[1] or dist[jy, jx] < 8: continue
        wx, wz = (jx - CX) * S, (jy - CY) * S
        if any((wx - t[0]) ** 2 + (wz - t[1]) ** 2 < (0.75 * t[2]) ** 2 for t in trees[-400:]): continue
        r = float(min(dist[jy, jx] * S * 1.1, random.uniform(2.6, 4.6)))
        if free(wx, wz): trees.append([round(wx, 2), round(wz, 2), round(r, 2), *colour(jx, jy, r / S)])
print("arvores", len(trees))

geo = {
 "metersPerPixel": S, "orthoRect": [round(v, 3) for v in ortho_rect], "contextHalf": HALF,
 "origin": [round(v, 7) for v in scene_to_lonlat(0, 0)],
 "corners": {k: [round(v, 7) for v in scene_to_lonlat(*p)] for k, p in
             {"nw": (ortho_rect[0], ortho_rect[1]), "ne": (ortho_rect[0] + OW, ortho_rect[1]),
              "sw": (ortho_rect[0], ortho_rect[1] + OH), "se": (ortho_rect[0] + OW, ortho_rect[1] + OH)}.items()},
}
# direcao do norte na cena (vetor unitario x,z)
lo0, la0 = scene_to_lonlat(0, 0); lo1, la1 = scene_to_lonlat(0, -10)
b = math.degrees(math.atan2((lo1 - lo0) * math.cos(math.radians(la0)), la1 - la0)) % 360
geo["bearingSceneUp"] = round(b, 2)   # azimute geografico do eixo -z da cena
print(geo)
json.dump({"geo": geo, "trees": trees}, open(OUT + "site-data.json", "w"), separators=(",", ":"))
import ajustar_frente  # cerca viva na estrada, árvores da beira para dentro dela
ajustar_frente.main(OUT + "site-data.json")
