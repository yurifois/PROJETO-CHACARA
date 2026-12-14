"""Gera as texturas de vegetação da maquete (WebP com transparência).

- folhas.webp: atlas 2x2 de aglomerados de folhas para copas e cerca viva.
- palma.webp: folha de coqueiro (ráquis com folíolos) para as palmeiras.
- capim.webp: touceira de capim para o gramado.

Uso: python tools/gerar_texturas.py  (só precisa do Pillow).
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "site"
SS = 2  # superamostragem para bordas suaves


def leaf(draw, cx, cy, length, width, angle, color, vein):
    """Folha elíptica pontuda com nervura central."""
    pts = []
    for i in range(24):
        t = i / 23
        x = (t - 0.5) * length
        w = width * 0.5 * math.sin(math.pi * t) ** 0.8
        pts.append((x, w))
    pts += [(x, -w) for x, w in reversed(pts)]
    ca, sa = math.cos(angle), math.sin(angle)
    poly = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
    draw.polygon(poly, fill=color)
    # metade sombreada: lado de baixo da folha um pouco mais escuro
    half = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts[24:]] + [
        (cx + (-0.5 * length) * ca, cy + (-0.5 * length) * sa)]
    dark = tuple(max(0, int(c * 0.86)) for c in color[:3]) + (255,)
    draw.polygon(half, fill=dark)
    draw.line([(cx - 0.5 * length * ca, cy - 0.5 * length * sa),
               (cx + 0.45 * length * ca, cy + 0.45 * length * sa)], fill=vein, width=max(1, SS))


def cluster(size, seed, n, leaf_len, spread=0.46):
    rnd = random.Random(seed)
    S = size * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    # galhos finos
    for _ in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.25, 0.42) * S
        d.line([(c, c), (c + math.cos(a) * r, c + math.sin(a) * r)], fill=(92, 74, 56, 255), width=3 * SS)
    for k in range(n):
        # densidade maior no centro; folhas de trás (primeiras) mais escuras
        r = spread * S * math.sqrt(rnd.random()) ** 1.15
        a = rnd.uniform(0, 2 * math.pi)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        depth = k / n
        base = rnd.choice([(118, 150, 84), (104, 140, 76), (136, 162, 92), (96, 128, 70), (150, 170, 100)])
        shade = 0.55 + 0.5 * depth + rnd.uniform(-0.06, 0.06)
        # topo do aglomerado (y menor) recebe mais luz
        shade *= 1.0 + 0.18 * (c - y) / (spread * S)
        col = tuple(min(255, int(ch * shade * 1.32)) for ch in base) + (255,)
        vein = tuple(min(255, int(ch * 1.18)) for ch in col[:3]) + (255,)
        L = leaf_len * SS * rnd.uniform(0.75, 1.25)
        leaf(d, x, y, L, L * rnd.uniform(0.38, 0.5), a + rnd.uniform(-0.9, 0.9), col, vein)
    return img.resize((size, size), Image.LANCZOS)


def leaves_atlas():
    size = 512
    atlas = Image.new("RGBA", (2 * size, 2 * size), (0, 0, 0, 0))
    specs = [(11, 720, 30), (23, 640, 34), (37, 900, 25), (51, 560, 40)]
    for i, (seed, n, L) in enumerate(specs):
        atlas.paste(cluster(size, seed, n, L), ((i % 2) * size, (i // 2) * size))
    return atlas


def palm_frond():
    W, H = 1024 * SS, 256 * SS
    rnd = random.Random(7)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = H / 2
    # folíolos dos dois lados da ráquis
    x = 0.05 * W
    while x < 0.97 * W:
        t = x / W
        L = H * 0.5 * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.05 + 0.08))) * rnd.uniform(0.88, 1.05)
        for side in (-1, 1):
            ang = side * (0.95 + rnd.uniform(-0.12, 0.12)) + 0.35
            ex, ey = x + math.cos(ang) * L * 0.55, cy + math.sin(ang) * L
            g = rnd.randint(-10, 10)
            col = (96 + g, 128 + g, 58 + g // 2, 255)
            w = max(2, 5.5 * SS * (1 - 0.4 * t))
            d.polygon([(x, cy), ((x + ex) / 2 + w, (cy + ey) / 2), (ex, ey), ((x + ex) / 2 - w, (cy + ey) / 2)], fill=col)
            d.line([(x, cy), (ex, ey)], fill=(132 + g, 158 + g, 84, 255), width=SS)
        x += rnd.uniform(9, 13) * SS
    d.line([(0, cy), (W, cy)], fill=(150, 140, 90, 255), width=5 * SS)
    return img.resize((W // SS, H // SS), Image.LANCZOS)


def grass_tuft():
    W, H = 256 * SS, 256 * SS
    rnd = random.Random(3)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k in range(70):
        bx = W / 2 + rnd.gauss(0, W * 0.12)
        h = H * rnd.uniform(0.45, 0.95)
        lean = rnd.uniform(-0.35, 0.35) * h
        g = rnd.randint(-18, 18)
        col = (110 + g, 140 + g, 70 + g // 2, 255)
        w = rnd.uniform(3, 6) * SS
        d.polygon([(bx - w, H), (bx + w, H), (bx + lean, H - h)], fill=col)
    return img.resize((W // SS, H // SS), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # WebP com transparência: um décimo do tamanho do PNG
    leaves_atlas().save(OUT / "folhas.webp", quality=88, method=6)
    palm_frond().save(OUT / "palma.webp", quality=88, method=6)
    grass_tuft().save(OUT / "capim.webp", quality=88, method=6)
    for f in ("folhas.webp", "palma.webp", "capim.webp"):
        print(f, (OUT / f).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
