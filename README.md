# Chácara Fênix

Maquete 3D navegável da Chácara Fênix. A apresentação inclui vistas da piscina, da varanda, das casas, dos campos, do galpão da horta, do núcleo de serviço e da entrada.

## Abrir no computador

Execute `npm run build` com Node.js instalado. Abra `dist/index.html` em um navegador com WebGL 2. A página gerada funciona também sem internet.

## Arquivos do projeto

- `src/` contém a cena, o relevo, os controles, o material da água e as texturas.
- `public/planta.png` contém a planta de implantação aproximada.
- `public/piscina-e-varanda.png` contém uma vista renderizada na maquete.
- `src/assets/pbr/SOURCES.json` registra a origem e as licenças das texturas e dos modelos.

## Publicação

A Vercel executa `npm run build` e publica a pasta `dist`. As dimensões e os acabamentos da maquete são aproximações de estudo.
