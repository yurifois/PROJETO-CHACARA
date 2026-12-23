"""Texturas das casas: tijolinho aparente (Poly Haven red_brick) e pedra goiás irregular, montada com placas de foto
de arenito (Poly Haven, CC0): cada placa pega um pedaço diferente da foto, com junta de cimento entre elas.
python tools/texturas_casas.py E:/Claude/biblioteca/polyhaven/texturas
"""
import json, sys
import numpy as np
from PIL import Image
B = sys.argv[1]; O = "src/assets/pbr/"; rng = np.random.default_rng(11)
im = lambda n, t: Image.open(f"{B}/{n}.jpg").convert("RGB").resize((t, t), Image.LANCZOS)
im("red_brick-Diffuse", 1024).save(O + "red_brick-Diffuse.webp", quality=80, method=6)
im("red_brick-nor_gl", 1024).save(O + "red_brick-nor_gl.webp", quality=80, method=6)
T, L = 1024, 7
P = np.array([[(i + rng.uniform(.12, .88)) / L, (j + rng.uniform(.12, .88)) / L] for i in range(L) for j in range(L)])
y, x = np.mgrid[0:T, 0:T] / T
wob = lambda s: .006 * np.sin(2 * np.pi * (3 * x + 2 * y) + s) + .004 * np.sin(2 * np.pi * (7 * y - 5 * x) + 2 * s)
X, Y = x + wob(0), y + wob(1.7)
d1 = np.full((T, T), 9.); d2 = d1.copy(); w1 = np.zeros((T, T), int)
esc = rng.uniform(.85, 1.2, len(P))
for k, (a, b) in enumerate(P):
    dx = np.abs(X - a); dy = np.abs(Y - b); dx = np.minimum(dx, 1 - dx); dy = np.minimum(dy, 1 - dy)
    d = np.hypot(dx, dy) * esc[k]
    m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); w1 = np.where(m, k, w1); d1 = np.where(m, d, d1)
borda = (d2 - d1) * L                      # 0 na junta
foto = np.asarray(im("sandstone_cracks-Diffuse", T), float) / 255
foto /= foto.mean((0, 1)); lum = foto.mean(2, keepdims=True); foto = lum ** .8
fn = np.asarray(im("sandstone_cracks-nor_gl", T), float) / 127.5 - 1
cores = np.array([[214, 178, 138], [226, 197, 160], [200, 160, 122], [221, 186, 150], [206, 176, 146], [190, 148, 112]]) / 255
off = rng.integers(0, T, (len(P), 2)); iy, ix = np.mgrid[0:T, 0:T]
sy, sx = (iy + off[w1, 0]) % T, (ix + off[w1, 1]) % T
c = cores[rng.integers(0, len(cores), len(P))][w1] * rng.uniform(.88, 1.1, len(P))[w1][..., None] * foto[sy, sx]
junta = np.clip((borda - .05) / .05, 0, 1)[..., None]
rej = np.array([150, 132, 114]) / 255 * (.85 + .3 * rng.random((T, T, 1)))
c = rej * (1 - junta) + c * (.82 + .18 * np.clip(borda / .25, 0, 1)[..., None]) * junta
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(O + "pedra_goias-Diffuse.webp", quality=82, method=6)
h = np.clip(borda / .14, 0, 1) ** .6
gx = (np.roll(h, -2, 1) - np.roll(h, 2, 1)) * 1.1; gy = (np.roll(h, -2, 0) - np.roll(h, 2, 0)) * 1.1
n = np.stack([-gx + fn[sy, sx, 0] * .6 * junta[..., 0], gy + fn[sy, sx, 1] * .6 * junta[..., 0], np.ones((T, T))], 2)
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(O + "pedra_goias-nor_gl.webp", quality=82, method=6)
f = O + "SOURCES.json"; S = json.load(open(f, encoding="utf8"))
L_ = S if isinstance(S, list) else next(v for v in S.values() if isinstance(v, list))
L_[:] = [e for e in L_ if e.get("asset") not in ("red_brick", "pedra_goias")]
for a, src in (("red_brick", "red_brick"), ("pedra_goias", "sandstone_cracks")):
    for m in ("Diffuse", "nor_gl"):
        L_.append({"asset": a, "map": m, "file": f"{a}-{m}.webp", "source": "Poly Haven (1K)" + ("" if a == src else ", placas montadas a partir de " + src),
                   "license": "CC0", "page": "https://polyhaven.com/a/" + src})
json.dump(S, open(f, "w", encoding="utf8"), ensure_ascii=False, indent=2)
