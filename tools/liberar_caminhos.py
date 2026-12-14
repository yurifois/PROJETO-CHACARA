"""Regra de bom senso para as árvores (levantamento 15/12/2026): nenhum tronco onde passa carro ou gente.
A ortofoto mostra a copa de cima; quando ela pende sobre a entrada, a correção das árvores tinha plantado
troncos no caminho. Aqui, cada tronco que cai num caminho é empurrado para a borda mais próxima,
com folga, e a copa encolhe para não fechar a passagem (o portão e a estrada ficam livres).
Uso: python tools/liberar_caminhos.py  (depois: python tools/arvores_web.py)
"""
import json, re, subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARV = Path("E:/Claude/chacara-film/unreal/arvores.json")
D = json.loads(subprocess.check_output(["node", "-e", """
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
console.log(JSON.stringify(new Function(s+';return {PAVED,POOL,CURBS,GATE1,BBQ,GREENHOUSE,PERGOLA}')()));""",
    str(RAIZ / "src/data.js")]))

# faixas livres [x0, z0, x1, z1]
FAIXAS = [
    [-126, -9.8, -104, -2.2],     # entrada: da estrada ao portão 1, pedra e meio-fio (foto 0586)
    [-109.6, -8.0, -84, -2.6],    # estrada de terra logo depois do portão
]
FAIXAS += D["PAVED"]
xs = [p[0] for p in D["POOL"]["deck"]]; zs = [p[1] for p in D["POOL"]["deck"]]
FAIXAS.append([min(xs), min(zs), max(xs), max(zs)])
FAIXAS += [D["GREENHOUSE"]["r"], D["PERGOLA"]["r"], D["BBQ"]["r"]]


def dist_seg(p, a, b):
    ax, az = a; bx, bz = b; px, pz = p
    dx, dz = bx - ax, bz - az
    t = max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz or 1)))
    return ((px - ax - t * dx) ** 2 + (pz - az - t * dz) ** 2) ** .5


# a rua curva até a casa 1 fica entre as duas linhas de meio-fio
rua = D["CURBS"][0]
arv = json.loads(ARV.read_text(encoding="utf-8"))
log = []
def dentro(x, z):
    return any(x0 <= x <= x1 and z0 <= z <= z1 for x0, z0, x1, z1 in FAIXAS)


for a in arv:
    x, z, r = a[0], a[1], a[2]
    if dentro(x, z):
        # sai pela borda mais próxima que não caia em outro caminho (faixas se encostam)
        folga = max(1.2, r * .5)
        cand = []
        for x0, z0, x1, z1 in FAIXAS:
            if x0 <= x <= x1 and z0 <= z <= z1:
                cand += [(x0 - folga, z), (x1 + folga, z), (x, z0 - folga), (x, z1 + folga)]
        cand = [c for c in cand if not dentro(*c)]
        if cand:
            nx, nz = min(cand, key=lambda c: (c[0] - x) ** 2 + (c[1] - z) ** 2)
            log.append(("movida", [x, z, r], [round(nx, 2), round(nz, 2)]))
            a[0], a[1] = round(nx, 2), round(nz, 2)
            a[2] = round(min(r, max(1.2, r * .75)), 2)
            x, z = a[0], a[1]
        else:
            log.append(("tirada", [x, z, r], None))
            a[2] = -1
            continue
    if min(dist_seg((x, z), p, q) for p, q in zip(rua, rua[1:])) < 3.2 and x > -108:
        log.append(("tirada da rua", [x, z, r], None))
        a[2] = -1
arv = [a for a in arv if a[2] > 0]
ARV.write_text(json.dumps(arv), encoding="utf-8")
for l in log:
    print(*l)
print(len(log), "ajustes;", len(arv), "árvores")
