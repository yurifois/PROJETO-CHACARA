import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

// Empacota a maquete em um único HTML que funciona também sem internet.
const root=path.dirname(fileURLToPath(import.meta.url));
const read=name=>fs.readFileSync(path.join(root,name),'utf8');
const encode=(data,mime)=>`data:${mime};base64,${Buffer.from(data).toString('base64')}`;
const file=(name,mime)=>encode(fs.readFileSync(path.join(root,name)),mime);
const lib='assets/vendor/';
const importMap={imports:{
  'three-core':file(lib+'three.core.min.js','text/javascript'),
  three:encode(read(lib+'three.module.min.js').replaceAll('./three.core.min.js','three-core'),'text/javascript'),
  'three-fx':file(lib+'postfx.js','text/javascript'),
}};
const pasta=path.join(root,'../public/passeio');
const voos=fs.existsSync(pasta)?fs.readdirSync(pasta).filter(n=>n.endsWith('.mp4')&&!n.endsWith('-m.mp4')).map(n=>n.slice(0,-4)):[];
const pastaGiro=path.join(pasta,'giro');
const giro=fs.existsSync(pastaGiro)?fs.readdirSync(pastaGiro).length:0;
const pastaAreas=path.join(root,'areas');
const areas=fs.existsSync(pastaAreas)?fs.readdirSync(pastaAreas).filter(n=>n.endsWith('.json')).map(n=>JSON.parse(fs.readFileSync(path.join(pastaAreas,n),'utf8'))):[];
const images={};
const mime={jpg:'image/jpeg',webp:'image/webp',png:'image/png',hdr:'application/octet-stream'};
for(const m of read('scene.js').matchAll(/(?:tex\(|assets\[)'([^']+\.(jpg|webp|png|hdr))'/g)){
  const name=m[1],dir=fs.existsSync(path.join(root,'assets/site',name))?'assets/site/':'assets/pbr/';
  images[name]=file(dir+name,mime[m[2]]);
}
const script='import * as T from "three"; import {EffectComposer,RenderPass,GTAOPass,OutputPass,ShaderPass,GLTFLoader,MeshoptDecoder} from "three-fx";\n'+
  `const assets=${JSON.stringify(images)};\nconst siteData=${read('site-data.json').trim()};\nconst ARVORES=${read('arvores.json').trim()};\nconst AREAS=${JSON.stringify(areas)};\n`+
  ['data.js','area.js','scene.js','painel.js','app.js','passeio.js'].map(read).join('\n').replace('/*VOOS*/[]',()=>JSON.stringify(voos)).replace('/*GIRO*/0',()=>String(giro));
const css=read('style.css').replace(/url\('([^']+)'\)/g,(_,name)=>`url('${file(name,'font/ttf')}')`);
const notices=[lib+'THREE-LICENSE.txt','assets/fonts/Manrope-OFL.txt','assets/fonts/Cormorant-OFL.txt','assets/pbr/SOURCES.json'];
const licensing=notices.map(read).join('\n\n').replaceAll('-->','-- >');
const html=read('index.html').replace('<link rel="stylesheet" href="style.css">',()=>`<style>${css}</style>`)
  .replace('<script type="module" src="app.js"></script>',()=>`<script type="importmap">${JSON.stringify(importMap)}</script>\n<script type="module">${script}</script>\n<!-- Licenças de ativos\n${licensing}\nImagem do entorno: Esri World Imagery (Esri, Maxar, Earthstar Geographics). Ortofoto: drone DJI do proprietário.\n-->`);
const output=process.argv[2];
if(!output)throw new Error('Informe o caminho para salvar o HTML.');
fs.writeFileSync(output,html);
console.log(`${path.basename(output)} ${(Buffer.byteLength(html)/1048576).toFixed(1)} MiB · ${Object.keys(images).length} imagens`);
