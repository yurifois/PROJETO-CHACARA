// Fecha uma área realista para o site: junta e comprime a malha (meshopt), converte as texturas (WebP) e grava os dados.
//   node tools/area_web.mjs casa1 E:/Claude/chacara-film/realista/web
import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';import {pathToFileURL,fileURLToPath} from 'node:url';
const [nome,ent]=process.argv.slice(2),raiz=path.join(path.dirname(fileURLToPath(import.meta.url)),'..');
const req=createRequire('C:/Users/yuri/.claude/skills/blender-to-web/scripts/package.json'),imp=n=>import(pathToFileURL(req.resolve(n)).href);
const {NodeIO}=await imp('@gltf-transform/core'),{ALL_EXTENSIONS}=await imp('@gltf-transform/extensions'),F=await imp('@gltf-transform/functions'),{MeshoptEncoder,MeshoptDecoder}=await imp('meshoptimizer'),sharp=(await imp('sharp')).default;
await MeshoptEncoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const sai=path.join(raiz,'public/modelo/areas');fs.mkdirSync(sai,{recursive:true});fs.mkdirSync(path.join(raiz,'src/areas'),{recursive:true});
const d=await io.read(path.join(ent,nome+'_cru.glb'));
await d.transform(F.dedup({keepUniqueNames:true}),F.weld(),F.meshopt({encoder:MeshoptEncoder,level:'medium',quantizeTexcoord:14}));
await io.write(path.join(sai,nome+'.glb'),d);
let tri=0;for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives()){const n=p.getIndices().getCount()/3;tri+=n;console.log(m.getName(),p.getMaterial()?.getName(),n);}
const w=(a,b,px,q)=>sharp(path.join(ent,a+'.png'),{limitInputPixels:false}).removeAlpha().resize(px,px,{fit:'fill',withoutEnlargement:true}).webp({quality:q,smartSubsample:true}).toFile(path.join(sai,b+'.webp'));
const reg=JSON.parse(fs.readFileSync(path.join(raiz,'tools/areas.json'),'utf8'))[nome],{px=4096,pm=1536,q=80,...meta}=reg;
const grupos=['casa','piso'].filter(k=>d.getRoot().listNodes().some(n=>n.getName()==='web_'+k));
await Promise.all([...grupos.flatMap(k=>[w(`${nome}_${k}_cor`,`${nome}_${k}_cor`,px,q),w(`${nome}_${k}_cor`,`${nome}_${k}_cor-m`,pm,78),w(`${nome}_${k}_luz`,`${nome}_${k}_luz`,1024,90)]),w(`${nome}_chao_luz`,`${nome}_chao_luz`,1024,90)]);
const J=n=>JSON.parse(fs.readFileSync(path.join(ent,`${nome}_${n}.json`),'utf8')),dd=J('dados');
fs.writeFileSync(path.join(raiz,'src/areas',nome+'.json'),JSON.stringify({nome,...meta,grupos,caixa:dd.caixa,nx:dd.nx,nz:dd.nz,y:dd.y,luz:J('luz'),frondes:dd.frondes,plantas:reg.semPlantas?{}:J('plantas')}));
console.log('triângulos',tri);for(const f of fs.readdirSync(sai).filter(f=>f.startsWith(nome)))console.log(f,(fs.statSync(path.join(sai,f)).size/1024).toFixed(0)+' KB');
