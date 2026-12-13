import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root=path.dirname(fileURLToPath(import.meta.url));
const read=name=>fs.readFileSync(path.join(root,name),'utf8');
const encode=(data,mime)=>`data:${mime};base64,${Buffer.from(data).toString('base64')}`;
const file=(name,mime)=>encode(fs.readFileSync(path.join(root,name)),mime);
const lib='assets/vendor/';
const importMap={imports:{
  'three-core':file(lib+'three.core.min.js','text/javascript'),
  three:encode(read(lib+'three.module.min.js').replaceAll('./three.core.min.js','three-core'),'text/javascript'),
  'three-hdr':encode(read(lib+'HDRLoader.js').replace('./three.module.min.js','three'),'text/javascript'),
  'three-reflector':file(lib+'Reflector.js','text/javascript'),
}};
const images={};
for(const asset of read('scene.js').matchAll(/(?:photo\(|assets\[)'([^']+\.(?:jpg|hdr))'/g)){
  images[asset[1]]=file(`assets/pbr/${asset[1]}`,asset[1].endsWith('.hdr')?'application/octet-stream':'image/jpeg');
}
const script='import * as T from "three"; import {HDRLoader} from "three-hdr"; import {Reflector} from "three-reflector";\n'+
  `const assets=${JSON.stringify(images)};\nconst fernGeometry=${read('assets/models/fern-02.json').trim()};\n`+
  ['site.js','terrain.js','pool-water.js','scene.js','app.js'].map(read).join('\n');
const css=read('style.css').replace(/url\('([^']+)'\)/g,(_,name)=>`url('${file(name,'font/ttf')}')`);
const notices=[lib+'THREE-LICENSE.txt','assets/fonts/Manrope-OFL.txt','assets/fonts/Cormorant-OFL.txt','assets/pbr/SOURCES.json'];
const licensing=notices.map(read).join('\n\n').replaceAll('-->','-- >');
const html=read('index.html').replace('<link rel="stylesheet" href="style.css">',()=>`<style>${css}</style>`)
  .replace('<script type="module" src="app.js"></script>',()=>`<script type="importmap">${JSON.stringify(importMap)}</script>\n<script type="module">${script}</script>\n<!-- Licenças de ativos\n${licensing}\n-->`);
const output=process.argv[2];
if(!output)throw new Error('Informe o caminho para salvar o HTML.');
fs.writeFileSync(output,html);
console.log(`${path.basename(output)} ${(Buffer.byteLength(html)/1048576).toFixed(1)} MiB`);
