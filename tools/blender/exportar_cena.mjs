// Exporta os dados da maquete (src/data.js + src/site-data.json) num JSON que o Blender lê.
// Uso: node tools/blender/exportar_cena.mjs <saida.json>
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const src=fs.readFileSync(path.join(root,'src/data.js'),'utf8');
const names=[...src.matchAll(/^const (\w+)=/gm)].map(m=>m[1]);
const ctx={};vm.createContext(ctx);
vm.runInContext(src+`\n;globalThis.__out={${names.join(',')}};`,ctx);
const out={...ctx.__out,site:JSON.parse(fs.readFileSync(path.join(root,'src/site-data.json'),'utf8'))};
const dest=process.argv[2]||'cena.json';
fs.writeFileSync(dest,JSON.stringify(out));
console.log(dest,names.join(' '));
