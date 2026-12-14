"""Ajuste da frente da chácara (pedido do Yuri, 14/12/2026).

Na foto do drone a estrada de terra vai de x≈-129,5 a x≈-121,3; a cerca viva fica colada nela.
As árvores da beira ficam DENTRO da cerca, perto dela, e a árvore grande do lado do portão
(copa de x≈-124 a -110, que a detecção automática não pegou) fica dentro da curva sul.

Uso: python tools/ajustar_frente.py   (roda também ao fim de gerar_dados.py). Idempotente.
"""
import json, os, sys

HEDGE_X = -121.6          # linha da cerca viva da frente (eixo), igual a src/data.js
FUNIL = (-18.0, 2.5)      # faixa em z da entrada em curva até o portão 1
ARVORE_GRANDE = [-117.0, 1.2, 6.5, 62, 84, 48]


def ajustar(trees):
    out = []
    for t in trees:
        x, z = t[0], t[1]
        if x <= HEDGE_X - 2.5 or x >= HEDGE_X + 12:      # do outro lado da estrada ou já no terreno
            out.append(t); continue
        if FUNIL[0] < z < FUNIL[1]:                      # dentro da entrada em curva: sai
            continue
        if x < HEDGE_X + 1.6:                            # na linha da cerca ou do lado da estrada: entra
            t = [round(HEDGE_X + 1.6 + min(t[2], 3) * .25, 2), *t[1:]]
        out.append(t)
    if not any(abs(t[0] - ARVORE_GRANDE[0]) < .5 and abs(t[1] - ARVORE_GRANDE[1]) < .5 for t in out):
        out.append(ARVORE_GRANDE)
    return out


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    antes = len(d["trees"])
    d["trees"] = ajustar(d["trees"])
    json.dump(d, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    print("frente ajustada:", antes, "->", len(d["trees"]), "arvores")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "src", "site-data.json"))
