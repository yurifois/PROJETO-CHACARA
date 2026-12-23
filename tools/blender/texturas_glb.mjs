// Recomprime as texturas webp de um GLB já comprimido: node texturas_glb.mjs <pasta da skill blender-to-web/scripts> <qualidade> <a.glb> ...
import {createRequire} from 'node:module';
const [dir,q,...fs]=process.argv.slice(2),req=createRequire(dir+'/x.js');
const {NodeIO}=req('@gltf-transform/core'),{ALL_EXTENSIONS}=req('@gltf-transform/extensions'),{textureCompress}=req('@gltf-transform/functions'),{MeshoptEncoder,MeshoptDecoder}=req('meshoptimizer'),sharp=req('sharp');
await MeshoptEncoder.ready;await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
for(const f of fs){const d=await io.read(f);
  for(const t of d.getRoot().listTextures()){const cor=d.getRoot().listMaterials().some(m=>m.getBaseColorTexture()===t),lado=cor?1024:512;
    const b=await sharp(t.getImage()).resize(lado,lado,{fit:'inside',withoutEnlargement:true}).webp({quality:+q,alphaQuality:80}).toBuffer();if(b.length<t.getImage().length)t.setImage(b).setMimeType('image/webp');}
  await io.write(f,d);}
