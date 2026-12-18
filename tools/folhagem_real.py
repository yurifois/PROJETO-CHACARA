"""Folhagem da maquete feita com folhas FOTOGRAFADAS (ambientCG, CC0), no lugar das desenhadas.

- folhas.webp: atlas 2x2 de aglomerados para copas e cerca viva (mesmo layout de antes).
- palma.webp: folha de coqueiro com folíolos fotografados.

Fonte: E:\\Claude\\biblioteca\\ambientcg\\Atlas (LeafSet*/Foliage*). Uso: python tools/folhagem_real.py
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
from scipy import ndimage

BIB = Path(r"E:\Claude\biblioteca\ambientcg\Atlas")
OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "site"


def sprites(nome, minimo=1500):
    """Recorta cada folha do atlas (cor + opacidade) num RGBA próprio, de pé, com o cabo embaixo."""
    d = BIB / nome
    cor = Image.open(d / f"{nome}_2K-JPG_Color.jpg").convert("RGB")
    op = Image.open(d / f"{nome}_2K-JPG_Opacity.jpg").convert("L")
    a = np.array(op) > 110
    lab, n = ndimage.label(ndimage.binary_closing(a, iterations=2))
    out = []
    for sl in ndimage.find_objects(lab):
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        if (y1 - y0) * (x1 - x0) < minimo:
            continue
        rgba = cor.crop((x0, y0, x1, y1)).convert("RGBA")
        rgba.putalpha(op.crop((x0, y0, x1, y1)))
        if rgba.width > rgba.height:  # deita -> põe de pé
            rgba = rgba.rotate(90, expand=True)
        out.append(rgba)
    return out


def cluster(size, seed, n, folhas, leaf_len, spread=0.46, tons=((1, 1, 1),)):
    rnd = random.Random(seed)
    S = size * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    for _ in range(6):  # galhos finos
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.25, 0.42) * S
        d.line([(c, c), (c + math.cos(a) * r, c + math.sin(a) * r)], fill=(84, 66, 48, 255), width=6)
    for k in range(n):
        r = spread * S * math.sqrt(rnd.random()) ** 1.15
        a = rnd.uniform(0, 2 * math.pi)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        depth = k / n
        f = rnd.choice(folhas)
        L = leaf_len * 2 * rnd.uniform(0.75, 1.25)
        esc = L / f.height
        f = f.resize((max(2, int(f.width * esc)), max(2, int(L))), Image.LANCZOS)
        # folhas de trás mais escuras; topo do aglomerado mais claro
        luz = (0.5 + 0.55 * depth + rnd.uniform(-0.07, 0.07)) * (1.0 + 0.16 * (c - y) / (spread * S))
        f = ImageEnhance.Brightness(f).enhance(luz)
        tr, tg, tb = rnd.choice(tons)
        if (tr, tg, tb) != (1, 1, 1):
            r_, g_, b_, al = f.split()
            f = Image.merge("RGBA", (r_.point(lambda v: min(255, v * tr)), g_.point(lambda v: min(255, v * tg)),
                                     b_.point(lambda v: min(255, v * tb)), al))
        # cabo aponta para o centro do aglomerado
        ang = math.degrees(math.atan2(y - c, x - c)) - 90 + rnd.uniform(-35, 35)
        f = f.rotate(-ang, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(f, (int(x - f.width / 2), int(y - f.height / 2)))
    return img.resize((size, size), Image.LANCZOS)


def leaves_atlas():
    size = 512
    verde = ((1, 1, 1), (0.92, 1.0, 0.9), (1.05, 1.06, 0.95))
    conjuntos = [
        (sprites("LeafSet004"), 11, 600, 34),   # folha de coração, verde escuro (copas)
        (sprites("LeafSet024"), 23, 640, 32),   # folha arredondada
        (sprites("LeafSet001") + sprites("LeafSet004"), 37, 880, 26),  # miúda: cerca viva
        (sprites("LeafSet020"), 51, 540, 44),   # lanceolada (mangueira, bananeira jovem)
    ]
    tons = [verde, verde, verde, ((0.78, 0.86, 0.62), (0.72, 0.82, 0.58), (0.84, 0.9, 0.66))]
    atlas = Image.new("RGBA", (2 * size, 2 * size), (0, 0, 0, 0))
    for i, (fs, seed, n, L) in enumerate(conjuntos):
        atlas.paste(cluster(size, seed, n, fs, L, tons=tons[i]), ((i % 2) * size, (i // 2) * size))
    # as fotos saem mais escuras que as folhas desenhadas: aproxima do brilho em que a cena foi ajustada
    r, g, b, a = atlas.split()
    rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(1.42)
    return Image.merge("RGBA", (*rgb.split(), a))


def verdinho(b):
    """Só folíolos verdes e retos (descarta fios secos e enrolados)."""
    a = np.array(b).astype(float)
    m = a[..., 3] > 128
    r, g, bl = (a[..., i][m].mean() for i in range(3))
    return g > 1.12 * r and m.mean() > 0.35


def palm_frond():
    W, H = 2048, 512
    rnd = random.Random(7)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    blades = [b for b in sprites("Foliage008") + sprites("Foliage001") if b.height > 3 * b.width and verdinho(b)]
    cy = H / 2
    x = 0.05 * W
    while x < 0.97 * W:
        t = x / W
        L = H * 0.5 * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.05 + 0.08))) * rnd.uniform(0.88, 1.05)
        for side in (-1, 1):
            b = rnd.choice(blades)
            b = b.resize((max(3, int(L * b.width / b.height * 1.6)), int(L)), Image.LANCZOS)
            b = ImageEnhance.Brightness(b).enhance(rnd.uniform(0.85, 1.1))
            ang = side * (55 + rnd.uniform(-7, 7)) - 20 * side  # folíolo inclinado para a ponta
            b = b.rotate(ang, expand=True, resample=Image.BICUBIC)
            oy = cy - b.height if side < 0 else cy
            img.alpha_composite(b, (int(x - b.width / 2), int(oy)))
        x += rnd.uniform(18, 26)
    ImageDraw.Draw(img).line([(0, cy), (W, cy)], fill=(150, 140, 90, 255), width=9)
    return img.resize((W // 2, H // 2), Image.LANCZOS)


if __name__ == "__main__":
    leaves_atlas().save(OUT / "folhas.webp", quality=88, method=6)
    palm_frond().save(OUT / "palma.webp", quality=88, method=6)
    for f in ("folhas.webp", "palma.webp"):
        print(f, (OUT / f).stat().st_size // 1024, "KB")
