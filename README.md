# Chácara Fênix — maquete 3D

Maquete 3D humanizada e navegável da Chácara Fênix, construída sobre a ortofoto do drone e georreferenciada no satélite.

## Como foi feita

- **Terreno:** a ortofoto nadir do drone (DJI_0565, 272 m, ≈ 0,17 m/px) cobre o lote inteiro e é aplicada sobre o relevo, com desnível de 5,1 m da parte superior (casa 1) até a inferior (portão 2). Caminhos, gramado, terra e piscina vêm da própria foto.
- **Georreferência:** a ortofoto foi alinhada ao mosaico Esri World Imagery por correspondência de pontos (SIFT + RANSAC). O topo da foto aponta para o azimute 150°. O entorno de 1,8 km usa esse satélite, e pode ser desligado no botão *Satélite no entorno*.
- **Árvores:** cerca de 2.800 copas foram detectadas na ortofoto (posição, raio e cor reais), incluindo a cerca viva do perímetro e os ipês amarelos.
- **Construções:** casas 1 a 4, lavanderias, churrasqueira, pergolado, horta hidropônica, caixa-d’água, setor 5 (caseiro e depósitos), canil com 6 baias (setor 6), galinheiro (setor 7), casinholas, portões 1 e 2. Medidas pela vista superior; alturas e acabamentos estimados pelas fotos aproximadas.
- **Google Earth:** `public/chacara-fenix.kmz` abre a ortofoto, o contorno do lote e os setores no Google Earth.

## Comandos

```bash
npm run build                    # gera dist/index.html (arquivo único, funciona sem internet)
python tools/gerar_dados.py      # regenera ortofoto, satélite e árvores (precisa das fotos originais)
python tools/gerar_kmz.py        # regenera o KMZ para o Google Earth
python tools/gerar_texturas.py   # regenera as texturas de folhas, folha de coqueiro e capim
```

## Controles

Arrastar gira · roda aproxima no ponto do cursor · segurar a roda (ou botão direito, ou Shift) arrasta a maquete · duplo clique aproxima · toque: um dedo gira, dois dedos aproximam e movem.

## Arquivos

- `src/data.js` — medidas das construções, vistas e rótulos.
- `src/scene.js` — terreno, construções, árvores, cerca viva, luz, céu, pós-processamento e animais.
- `src/assets/vendor/postfx.js` — pós-processamento do Three.js r185 (EffectComposer, GTAO, OutputPass), empacotado com esbuild.

## Realismo

- **Árvores:** cada copa detectada na ortofoto vira dezenas de cartões de folhas com transparência (folhas de 8 a 12 cm), normais esféricas, sombra interna e balanço de vento.
- **Cerca viva:** 3 m de altura em todo o perímetro, encostando nas laterais dos portões 1 e 2; a cerca de arame farpado fica por dentro.
- **Céu e luz:** céu real com nuvens (Poly Haven, CC0) girado para o sol coincidir com a luz da cena; o mesmo céu ilumina os materiais.
- **Materiais:** telha cerâmica, reboco, concreto, madeira e telha ondulada com normal map, em escala real (UV em metros).
- **Pós-processamento:** oclusão de ambiente (GTAO), antisserrilhado 4x e acabamento de cor. No celular a maquete usa o modo leve (sem GTAO e com menos folhas).
- `src/app.js` — câmera e controles.
- `src/site-data.json` — georreferência e copas detectadas.
- `src/assets/site/` — ortofoto e satélite do entorno.

A Vercel executa `npm run build` e publica a pasta `dist`.

## Filme fotorrealista (Blender Cycles)

A mesma maquete reconstruída no Blender, com árvores e arbustos 3D escaneados (Poly Haven, CC0), materiais PBR e céu HDRI, renderizada por path tracing na GPU. Os assets ficam fora do repo, em `E:\Claude\blueprint\polyhaven`, e os quadros em `E:\Claude\chacara-film`.

```
python tools/blender/baixar_assets.py
node tools/blender/exportar_cena.mjs E:/Claude/chacara-film/cena.json
blender -b --factory-startup -P tools/blender/chacara.py -- --stills 1,216,410 --res 960x540 --samples 24
blender -b --factory-startup -P tools/blender/chacara.py -- --film 1 --res 1920x1080 --samples 40 --out filme_1080
```

`--film` retoma de onde parou (pula quadros já salvos). `--res 3840x2160` gera 4K.
