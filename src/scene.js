const V=(x,y,z)=>new T.Vector3(x,y,z);
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const DEG=Math.PI/180;
let seed=20261214;
const rng=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const rnd=(a,b)=>a+(b-a)*rng();

// Relevo: plano inclinado com 5,1 m de desnível do topo (casa 1) ao fundo (portão 2) e ondulação suave.
const [OX,OZ,OW,OD]=siteData.geo.orthoRect;
function slopeY(x,z){return SLOPE.top+(SLOPE.bottom-SLOPE.top)*(z-LOT.z0)/(LOT.z1-LOT.z0);}
function groundY(x,z){return relevoArea(x,z,baseY(x,z));} // áreas realistas têm relevo próprio (area.js)
function baseY(x,z){
  const fx=clamp(Math.min(x-OX,OX+OW-x)/25,0,1),fz=clamp(Math.min(z-OZ,OZ+OD-z)/25,0,1);
  const bump=.22*Math.sin(x*.029+.6)*Math.sin(z*.024+1.1)+.09*Math.sin(x*.071+z*.052);
  return slopeY(x,z)+bump*fx*fz;
}

// Norte geográfico na cena (a foto superior aponta para o azimute 150°).
const NORTH=(()=>{const t=-siteData.geo.bearingSceneUp*DEG;return {x:Math.sin(t),z:-Math.cos(t)};})();
function bearingDir(bearing){const t=(bearing-siteData.geo.bearingSceneUp)*DEG;return V(Math.sin(t),0,-Math.cos(t));}

function rectOf(s){
  if(s.r){const [x0,z0,x1,z1]=s.r;return {cx:(x0+x1)/2,cz:(z0+z1)/2,w:x1-x0,d:z1-z0,rot:0};}
  return {cx:s.c[0],cz:s.c[1],w:s.w,d:s.d,rot:s.rot||0};
}

function mergeGeometries(list){
  const parts=list.map(g=>g.index?g.toNonIndexed():g);
  const out=new T.BufferGeometry();
  for(const name of Object.keys(parts[0].attributes)){
    if(!parts.every(p=>p.attributes[name]))continue;
    const size=parts[0].attributes[name].itemSize;
    const total=parts.reduce((n,p)=>n+p.attributes[name].array.length,0);
    const arr=new Float32Array(total);let o=0;
    for(const p of parts){arr.set(p.attributes[name].array,o);o+=p.attributes[name].array.length;}
    out.setAttribute(name,new T.BufferAttribute(arr,size));
  }
  return out;
}

function createModel(host){
  const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.0;
  // qualidade alta (oclusão de ambiente, antisserrilhado) em computador; leve no celular
  const HQ=!matchMedia('(pointer: coarse)').matches;
  renderer.domElement.tabIndex=0;
  renderer.domElement.setAttribute('aria-label','Maquete 3D da Chácara Fênix. Arraste para girar, use a roda para aproximar e segure a roda para mover.');
  host.replaceChildren(renderer.domElement);

  const scene=new T.Scene();
  const skyColor=new T.Color('#c3d0dc');
  scene.background=skyColor.clone();
  scene.fog=new T.Fog(skyColor.clone(),480,1300);

  let dirty=true;const refresh=()=>{dirty=true;};
  const loader=new T.TextureLoader();
  const maxAniso=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
  const tex=(name,repeat=1,srgb=true)=>{
    if(!assets[name])throw new Error('textura ausente: '+name);
    const t=loader.load(assets[name],()=>{renderer.shadowMap.needsUpdate=true;refresh();});
    t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.setScalar(repeat);
    if(srgb)t.colorSpace=T.SRGBColorSpace;t.anisotropy=maxAniso;return t;
  };
  const canvasTex=(w,h,paint,repeat=1)=>{
    const c=document.createElement('canvas');c.width=w;c.height=h;paint(c.getContext('2d'),w,h);
    const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;
    t.repeat.setScalar(repeat);t.anisotropy=maxAniso;return t;
  };
  // céu real com nuvens (Poly Haven, kloofendal 48d partly cloudy, CC0), girado para o sol bater com a luz da cena
  const skyRot=new T.Euler();
  loader.load(assets['ceu.jpg'],t=>{
    t.mapping=T.EquirectangularReflectionMapping;t.colorSpace=T.SRGBColorSpace;
    scene.background=t;scene.backgroundRotation=skyRot;scene.environmentRotation=skyRot;
    const pm=new T.PMREMGenerator(renderer);scene.environment=pm.fromEquirectangular(t).texture;pm.dispose();
    scene.environmentIntensity=.75;light(lightMode);refresh();
  });

  // ---------- luz ----------
  const sun=new T.DirectionalLight('#fff1dc',3.1);
  sun.castShadow=true;
  const shadowSize=renderer.capabilities.maxTextureSize>=8192?4096:2048;
  sun.shadow.mapSize.set(shadowSize,shadowSize);
  Object.assign(sun.shadow.camera,{left:-150,right:150,top:130,bottom:-130,near:10,far:600});
  sun.shadow.intensity=.82;sun.shadow.bias=-.0004;sun.shadow.normalBias=.06;
  sun.target.position.set(3,2,-1);
  const hemi=new T.HemisphereLight('#dfe9f2','#6f6a52',1.05);
  scene.add(sun,sun.target,hemi);
  let serra=null,lightMode='day';const sunDir=new T.Vector3();let areas=null;
  function light(mode){
    lightMode=mode;
    const golden=mode==='gold';
    // dia: a mesma direção de sol das imagens realistas do Blender (tools/blender/realista.py)
    const dir=golden?bearingDir(262).multiplyScalar(190):V(-.743,0,.669).multiplyScalar(210);
    dir.y=golden?82:140;sunDir.copy(dir);
    sun.position.copy(sun.target.position).add(dir);
    sun.color.set(golden?'#ffc98f':'#fff3e2');sun.intensity=golden?2.7:4.9;
    hemi.intensity=golden?1.25:1.35;hemi.color.set(golden?'#ffd9b6':'#dfe9f2');
    const sky=golden?'#dcc3a6':'#c3d0dc';serra?.material.color.set(golden?0x7d6a63:0x5d7480);scene.fog.color.set(sky);
    if(scene.background.isColor)scene.background.set(sky);
    // o sol da foto do céu fica em u≈0,6 da imagem equiretangular; gira o céu para ele ficar atrás da luz
    skyRot.y=Math.atan2(dir.z,dir.x)+.6*2*Math.PI-Math.PI;
    scene.backgroundIntensity=golden?.72:1;scene.environmentIntensity=golden?.7:.75;
    renderer.toneMappingExposure=golden?.95:1.0;areas?.luz(...(golden?[1.15,.92,.74]:[1,1,1]));sombraEm(null);
    renderer.shadowMap.needsUpdate=true;refresh();
  }

  // a sombra acompanha a câmera: perto do chão ela cobre uma área menor e fica bem mais nítida
  let sx=1e9,sz=1e9,sr=0;
  function sombraEm(x,z,h){
    if(x===null){x=sx===1e9?3:sx;z=sx===1e9?-1:sz;h=sr===70?0:99;sx=1e9;}
    const r=h<45?70:150;if(r===150){x=3;z=-1;}
    if(r===sr&&Math.hypot(x-sx,z-sz)<14)return;
    sr=r;sx=x;sz=z;const c=sun.shadow.camera;c.left=-r;c.right=r;c.top=r*.87;c.bottom=-r*.87;c.updateProjectionMatrix();sun.shadow.normalBias=r===70?.03:.06;
    sun.target.position.set(x,r===70?groundY(x,z):2,z);sun.position.copy(sun.target.position).add(sunDir);sun.updateMatrixWorld();sun.target.updateMatrixWorld();renderer.shadowMap.needsUpdate=true;
  }

  // ---------- materiais ----------
  const std=(color,props={})=>new T.MeshStandardMaterial({color,roughness:.88,...props});
  // normal map de telha ondulada gerado no canvas (ondas a cada 'period' pixels)
  const corrugatedNormal=(period=8)=>{const t=canvasTex(256,8,(g,w,h)=>{const img=g.createImageData(w,h);
    for(let x=0;x<w;x++){const nx=-Math.cos(2*Math.PI*x/period)*.55,len=Math.hypot(nx,1);
      for(let y=0;y<h;y++){const i=(y*w+x)*4;img.data[i]=(nx/len*.5+.5)*255;img.data[i+1]=128;img.data[i+2]=(1/len*.5+.5)*255;img.data[i+3]=255;}}
    g.putImageData(img,0,0);});t.colorSpace=T.NoColorSpace;return t;};
  const corrugated=(base,stripe,rust=0)=>canvasTex(256,256,(g,w,h)=>{
    g.fillStyle=base;g.fillRect(0,0,w,h);
    for(let x=0;x<w;x+=8){const grd=g.createLinearGradient(x,0,x+8,0);grd.addColorStop(0,stripe);grd.addColorStop(.5,'rgba(255,255,255,.18)');grd.addColorStop(1,stripe);g.fillStyle=grd;g.fillRect(x,0,8,h);}
    for(let i=0;i<rust*90;i++){g.fillStyle=`rgba(${110+rnd(0,60)|0},${45+rnd(0,25)|0},25,${rnd(.08,.35)})`;g.fillRect(rnd(0,w),rnd(0,h),rnd(2,14),rnd(10,70));}
  });
  // texturas com UV em metros: repeat = 1 / tamanho real da textura
  const roofTiles=tex('clay_roof_tiles-Diffuse.webp',1/2.2),roofNormal=tex('clay_roof_tiles-nor_gl.webp',1/2.2,false);
  const planks=tex('brown_planks_03-Diffuse.webp',1/2),planksN=tex('brown_planks_03-nor_gl.webp',1/2,false);
  const concreteMap=tex('concrete_layers_02-Diffuse.webp',1/2.5),concreteN=tex('concrete_layers_02-nor_gl.webp',1/2.5,false);
  const plasterN=tex('white_plaster_02-nor_gl.webp',1/1.6,false);
  const stone=tex('travertine-Color.webp',1/1.2),stoneN=tex('travertine-NormalGL.webp',1/1.2,false);
  const corrN=corrugatedNormal();
  const zinc=tex('corrugated_iron-Diffuse.webp',1/1.6),zincN=tex('corrugated_iron-nor_gl.webp',1/1.6,false);
  const fibroMap=tex('asbestos_sheet-Diffuse.webp',1/2),fibroN=tex('asbestos_sheet-nor_gl.webp',1/2,false);
  const wall=(color)=>std(color,{normalMap:plasterN,normalScale:new T.Vector2(.35,.35),roughness:.92});
  const sheet=(base,stripe,rust,props)=>{const m=std(0xffffff,{map:corrugated(base,stripe,rust),normalMap:corrN,normalScale:new T.Vector2(.9,.9),...props});m.map.repeat.set(1/2,1/2);m.normalMap.repeat.set(1/2,1/2*32);return m;};
  const M={
    tile:std(0xe8a07a,{map:roofTiles,normalMap:roofNormal,roughness:.78}),
    fadedtile:std(0xf2e2d6,{map:roofTiles,normalMap:roofNormal,roughness:.82}),
    // chapas com as mesmas texturas da Unreal (Poly Haven corrugated_iron e asbestos_sheet, 1,6 e 2 m)
    rust:std(0xb4684a,{map:zinc,normalMap:zincN,roughness:.72,metalness:.15}),
    fibro:std(0xffffff,{map:fibroMap,normalMap:fibroN,roughness:.9}),
    bluemetal:std(0x7da2d6,{map:zinc,normalMap:zincN,roughness:.5,metalness:.35}),
    metallight:std(0xffffff,{map:zinc,normalMap:zincN,roughness:.45,metalness:.4}),
    tarp:std(0x3d8bd0,{roughness:.6}),
    wood:std(0x9c7a56,{map:planks,normalMap:planksN,roughness:.85}),
    shade:std(0x24282a,{roughness:.95,side:T.DoubleSide}),
    woodwall:std(0x7a5640,{map:planks,normalMap:planksN}),brick:wall(0xc07250),beige:wall(0xe4d6bb),white:wall(0xf1eee6),
    mint:wall(0xd2e6d2),olive:wall(0x9aa074),plank:std(0x8b6a49,{map:planks,normalMap:planksN}),
    plinth:std(0xb7ae9e,{map:concreteMap,normalMap:concreteN}),
    paving:std(0xb8b0a2,{map:concreteMap,normalMap:concreteN,roughness:.92}),
    deck:std(0xe9dcc6,{map:stone,normalMap:stoneN,roughness:.85}),
    glass:std(0x27343a,{roughness:.15,metalness:.4}),
    frame:std(0xf2efe8),soffit:std(0xd9d3c7,{side:T.DoubleSide,roughness:.95}),door:std(0x5a3a26,{map:planks,normalMap:planksN}),
    post:std(0x5c4330,{map:planks,normalMap:planksN}),
    iron:std(0x2c2f30,{roughness:.5,metalness:.6}),
    green:std(0x2f6b3d,{roughness:.5,metalness:.4}),
    concrete:std(0xd6d2c8,{map:concreteMap,normalMap:concreteN}),
    brickChimney:std(0xa45a3a),
    tank:std(0xeef0ee,{roughness:.5}),
    tankBlue:std(0x2f6fb5,{roughness:.45}),
    poolTile:std(0x67cfe2,{roughness:.35}),
    water:new T.MeshPhysicalMaterial({color:0x3fc3df,roughness:.05,metalness:0,transparent:true,opacity:.82,clearcoat:1}),
    greenhouse:std(0xe6e9e0,{transparent:true,opacity:.5,roughness:.6,side:T.DoubleSide,depthWrite:false}),
    rib:std(0xdedfda,{metalness:.5,roughness:.4}),
    bench:std(0x8a6e4e,{map:planks,normalMap:planksN}),
    leafBench:std(0x5f9a45),
    lattice:std(0x8f9496,{metalness:.7,roughness:.45}),
  };
 
  const mesh=(geo,mat,parent=scene,cast=true)=>{const m=new T.Mesh(geo,mat);m.castShadow=cast;m.receiveShadow=true;parent.add(m);return m;};
  // caixa com UV em metros em todas as faces (texturas não esticam)
  function boxGeo(w,h,d){const g=new T.BoxGeometry(w,h,d),uv=g.attributes.uv;const dims=[[d,h],[d,h],[w,d],[w,d],[w,h],[w,h]];
    for(let f=0;f<6;f++)for(let k=0;k<4;k++){const i=f*4+k;uv.setXY(i,uv.getX(i)*dims[f][0],uv.getY(i)*dims[f][1]);}return g;}
  const box=(w,h,d,mat,x,y,z,parent=scene,cast=true)=>{const m=mesh(boxGeo(w,h,d),mat,parent,cast);m.position.set(x,y,z);return m;};

  // ---------- terreno: ortofoto do drone sobre o relevo + satélite no entorno ----------
  function terrainGrid(x0,z0,w,d,nx,nz,lift,alphaEdge){
    const pos=[],uv=[],col=[],idx=[];
    for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){
      const x=x0+w*i/nx,z=z0+d*j/nz;
      pos.push(x,(lift===null?groundY(x,z):slopeY(x,z)+lift),z);uv.push(i/nx,1-j/nz);
      if(alphaEdge){const e=Math.min(x-x0,x0+w-x,z-z0,z0+d-z);col.push(1,1,1,clamp(e/alphaEdge,0,1));}
    }
    for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i,b=a+1,c=a+nx+1,e=c+1;idx.push(a,c,b,b,c,e);}
    const g=new T.BufferGeometry();g.setIndex(idx);
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    if(alphaEdge)g.setAttribute('color',new T.Float32BufferAttribute(col,4));
    g.computeVertexNormals();return g;
  }
  // ruído de valor suave (manchas grandes que quebram a repetição das texturas)
  const NOISE=`float nHash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
    float nVal(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(nHash(i),nHash(i+vec2(1,0)),f.x),mix(nHash(i+vec2(0,1)),nHash(i+vec2(1,1)),f.x),f.y);}
    float nFbm(vec2 p){return nVal(p)*.55+nVal(p*2.13+7.1)*.3+nVal(p*4.7+3.3)*.15;}
    // tira da foto do drone a sombra das árvores, que já é feita em 3D (antes somavam e ficava preto)
    vec3 semSombra(vec3 c){float l=dot(c,vec3(.299,.587,.114));c*=mix(1.,pow(.065/max(l,.006),.6),smoothstep(.065,.015,l));
      l=dot(c,vec3(.299,.587,.114));return mix(vec3(l),c,.86);}
`;
  const orthoTex=tex('telhados.jpg'),chaoTex=tex('chao.jpg');chaoTex.wrapS=chaoTex.wrapT=T.ClampToEdgeWrapping;chaoTex.anisotropy=renderer.capabilities.getMaxAnisotropy();orthoTex.wrapS=orthoTex.wrapT=T.ClampToEdgeWrapping;orthoTex.anisotropy=renderer.capabilities.getMaxAnisotropy();
  // ortofoto + detalhe de grama em escala real (some com a distância) + relevo fino da grama no normal map
  const grassD=tex('grass004-Diffuse.webp',1),grassN=tex('grass004-nor_gl.webp',1,false);
  const soilD=tex('red_laterite_soil_stones-Diffuse.webp',1),soilN=tex('red_laterite_soil_stones-nor_gl.webp',1,false);
  grassN.repeat.set(OW/2.4,OD/2.4);
  const orthoMat=std(0xb2b2b2,{map:chaoTex,normalMap:grassN,normalScale:new T.Vector2(.55,.55),roughness:1,vertexColors:true,transparent:true,envMapIntensity:.4});
  orthoMat.onBeforeCompile=sh=>{
    sh.uniforms.detailMap={value:grassD};sh.uniforms.soilMap={value:soilD};sh.uniforms.detailRepeat={value:new T.Vector2(OW/2.4,OD/2.4)};
    sh.vertexShader='varying float vViewDist;\n'+sh.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nvViewDist=-mvPosition.z;');
    sh.fragmentShader='uniform sampler2D detailMap,soilMap;uniform vec2 detailRepeat;varying float vViewDist;\n'+NOISE+sh.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
      {vec2 du=vMapUv*detailRepeat;
       float bl=smoothstep(.3,.7,nFbm(du*.11));
       vec3 dt=mix(texture2D(detailMap,du).rgb,texture2D(detailMap,mat2(.8,-.6,.6,.8)*du*.43+vec2(.31,.17)).rgb,bl);
       dt*=.9+.2*nFbm(du*.37+11.);
       float lum=dot(dt,vec3(.299,.587,.114));
       vec3 c=semSombra(diffuseColor.rgb);
       float green=smoothstep(.0,.05,c.g-max(c.r,c.b)*.95);
       float fade=1.-smoothstep(35.,170.,vViewDist);
       float perto=1.-smoothstep(6.,45.,vViewDist);
       vec3 detail=mix(vec3(1.),dt/max(lum,.05)*vec3(.92,1.04,.9),.55+.2*perto)*(.55+lum*1.4);
       // terra à mostra (pixels avermelhados/marrons da foto): grão de terra laterítica real em vez de grama
       vec3 sd=texture2D(soilMap,du*1.1).rgb;float sl=dot(sd,vec3(.299,.587,.114));
       vec3 sdet=mix(vec3(1.),sd/max(sl,.05),.12+.1*perto)*(.35+sl*2.6);
       float soil=smoothstep(.015,.07,c.r-c.b)*(1.-green);
       detail=mix(detail,sdet,soil);
       diffuseColor.rgb=mix(c,c*detail,fade*(.75+.25*max(green,soil)));}`);
  };
  {const base=orthoMat.onBeforeCompile;orthoMat.onBeforeCompile=sh=>{base(sh); // dentro das áreas realistas o chão é outro, mais detalhado
    if(!AREAS.length)return;sh.uniforms.uZona={value:AREAS.map(({caixa:a})=>new T.Vector4((a[0]-OX)/OW+.0012,1-(a[3]-OZ)/OD+.002,(a[2]-OX)/OW-.0012,1-(a[1]-OZ)/OD-.002))};
    sh.fragmentShader=`uniform vec4 uZona[${AREAS.length}];\n`+sh.fragmentShader.replace('void main() {',`void main() {\n  for(int i=0;i<${AREAS.length};i++){vec4 q=uZona[i];if(vMapUv.x>q.x&&vMapUv.y>q.y&&vMapUv.x<q.z&&vMapUv.y<q.w)discard;}`);};}
  const ortho=mesh(terrainGrid(OX,OZ,OW,OD,320,180,null,22),orthoMat,scene,false);
  ortho.renderOrder=1;
  const H=siteData.geo.contextHalf;
  const satTex=tex('context.jpg');satTex.wrapS=satTex.wrapT=T.ClampToEdgeWrapping;
  const contextMat=std(0xb6c49c,{map:satTex,roughness:1,polygonOffset:true,polygonOffsetFactor:2,polygonOffsetUnits:2});
  // o satélite do entorno não existe embaixo da ortofoto (só na faixa da borda, onde a ortofoto esmaece):
  // nos pontos baixos do terreno as duas camadas ficavam na mesma altura e o satélite aparecia tremendo por cima
  contextMat.onBeforeCompile=sh=>{
    sh.uniforms.uHole={value:new T.Vector4(OX+22,OZ+22,OX+OW-22,OZ+OD-22)};
    sh.vertexShader='varying vec2 vCtxXZ;\n'+sh.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nvCtxXZ=(modelMatrix*vec4(transformed,1.)).xz;');
    sh.fragmentShader='uniform vec4 uHole;varying vec2 vCtxXZ;\n'+sh.fragmentShader.replace('void main() {','void main() {\n  if(vCtxXZ.x>uHole.x&&vCtxXZ.y>uHole.y&&vCtxXZ.x<uHole.z&&vCtxXZ.y<uHole.w)discard;');
  };
  const context=mesh(terrainGrid(-H,-H,2*H,2*H,48,48,-.15,0),contextMat,scene,false);
  // serra baixa no horizonte (fotos 0589 e 0594), já na cor do ar
  {const P=[],I=[],n=180;for(let i=0;i<=n;i++){const a=i/n*Math.PI*2,q=.5+.28*Math.sin(a*3+1)+.16*Math.sin(a*7+2.2)+.07*Math.sin(a*17+.4)+.03*Math.sin(a*41);
      P.push(Math.cos(a)*1250,-25,Math.sin(a)*1250,Math.cos(a)*1250,26+58*Math.max(0,q),Math.sin(a)*1250);if(i<n)I.push(i*2,i*2+1,i*2+2,i*2+1,i*2+3,i*2+2);}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setIndex(I);
    serra=new T.Mesh(g,new T.MeshBasicMaterial({color:0x5d7480,side:T.DoubleSide,fog:false}));scene.add(serra);}
  const plainBase=new T.Color('#c8c2a6');
  function setContext(on){contextMat.map=on?satTex:null;contextMat.color.set(on?0xb6c49c:plainBase);contextMat.needsUpdate=true;refresh();}

  // ---------- grama 3D: tufos de lâminas perto da câmera, com a cor da ortofoto embaixo de cada tufo ----------
  const grass=(()=>{
    const N=HQ?46000:13000,R=HQ?30:18;
    const P=[];
    // lâminas finas e curvas (dois trechos), de alturas diferentes, saindo de uma touceira
    for(let i=0;i<15;i++){const a=i/15*Math.PI*2+rnd(-.5,.5),r=Math.sqrt(rng())*.26,x=Math.cos(a*2.4)*r,z=Math.sin(a*2.4)*r;
      const w=rnd(.0045,.0085),h=rnd(.35,1)*(i%5?1:1.1),lean=rnd(.06,.42)*h,px=-Math.sin(a)*w,pz=Math.cos(a)*w,cx=Math.cos(a),cz=Math.sin(a);
      const mx=x+cx*lean*.28,mz=z+cz*lean*.28,my=h*.58;
      P.push(x-px,0,z-pz, x+px,0,z+pz, mx+px*.8,my,mz+pz*.8, x-px,0,z-pz, mx+px*.8,my,mz+pz*.8, mx-px*.8,my,mz-pz*.8,
        mx-px*.8,my,mz-pz*.8, mx+px*.8,my,mz+pz*.8, x+cx*lean,h*.96,z+cz*lean);}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));
    g.setAttribute('normal',new T.Float32BufferAttribute(P.map((_,k)=>k%3===1?1:0),3));
    const m=new T.MeshStandardMaterial({color:0xffffff,roughness:.9,side:T.DoubleSide});
    m.onBeforeCompile=sh=>{
      sh.uniforms.uOrtho={value:chaoTex};sh.uniforms.uGrass={value:grassD};sh.uniforms.uTime=windU;sh.uniforms.uRect={value:new T.Vector4(OX,OZ,OW,OD)};
      sh.vertexShader='uniform float uTime;uniform vec4 uRect;varying vec2 vOuv,vGuv;varying float vTip;\n'+sh.vertexShader
        .replace('#include <beginnormal_vertex>','vec3 objectNormal=vec3(0.,1.,0.);')
        .replace('#include <begin_vertex>',`#include <begin_vertex>
          vec3 ip=instanceMatrix[3].xyz;vTip=position.y;
          float sw=sin(uTime*1.7+ip.x*.35+ip.z*.27)*.6+sin(uTime*3.3+ip.x*1.3)*.25;
          transformed.xz+=vec2(.07,.05)*sw*position.y*position.y;
          vOuv=vec2((ip.x-uRect.x)/uRect.z,1.-(ip.z-uRect.y)/uRect.w);vGuv=ip.xz*.37+position.xz*2.3;`);
      sh.fragmentShader='uniform sampler2D uOrtho,uGrass;varying vec2 vOuv,vGuv;varying float vTip;\n'+NOISE+sh.fragmentShader
        .replace('#include <map_fragment>',`vec3 oc=texture2D(uOrtho,vOuv).rgb;
          // cada lâmina com o tom de uma folha da foto de gramado real (verde, verde-amarelado, seca); base na sombra
          vec3 gp=texture2D(uGrass,vGuv).rgb;float gl=max(dot(gp,vec3(.299,.587,.114)),.05);
          diffuseColor.rgb=oc*vec3(.80,.78,.72)*mix(vec3(1.),gp/gl,.4)*mix(.5,1.0,vTip);`)
        .replace('#include <normal_fragment_begin>','float faceDirection=1.;vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;'); // o verso da folha recebe a mesma luz
    };
    const mesh=new T.InstancedMesh(g,m,N);mesh.receiveShadow=true;mesh.castShadow=false;mesh.frustumCulled=false;mesh.count=0;scene.add(mesh);
    // máscara de gramado: pixels verdes da ortofoto (telhados, pisos, terra e piscina ficam de fora)
    let mask=null,MW=0,MH=0;
    const img=new Image();img.onload=()=>{MW=1400;MH=Math.round(1400*img.height/img.width);
      const c=document.createElement('canvas');c.width=MW;c.height=MH;const x=c.getContext('2d');x.drawImage(img,0,0,MW,MH);
      mask=x.getImageData(0,0,MW,MH).data;last=null;refresh();};
    img.src=assets['chao.jpg'];
    const o=new T.Object3D();let last=null;
    // grama 3D só dentro da chácara (dentro da cerca viva); fora dela fica só a imagem de satélite
    const ring=[...HEDGE.paths[1],...HEDGE.paths[0]];
    function inLot(x,z){let d=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const [ax,az]=ring[i],[bx,bz]=ring[j];
      if((az>z)!==(bz>z)&&x<ax+(z-az)*(bx-ax)/(bz-az))d=!d;}return d;}
    function lawn(x,z){
      if(!inLot(x,z)||semGrama(x,z))return false;
      const u=Math.floor((x-OX)/OW*MW),v=Math.floor((z-OZ)/OD*MH);
      if(u<0||v<0||u>=MW||v>=MH)return false;
      const k=(v*MW+u)*4,r=mask[k],gg=mask[k+1],b=mask[k+2];
      return gg>r*1.02&&gg>b*1.1&&gg>45&&gg<200;
    }
    function update(cx,cz,camH){
      mesh.visible=camH<140;
      if(!mask||!mesh.visible)return;
      if(last&&Math.hypot(cx-last[0],cz-last[1])<5)return;
      last=[cx,cz];let n=0;
      for(let t=0;t<N*1.6&&n<N;t++){
        const a=rng()*6.2832,d=R*Math.pow(rng(),.92),x=cx+Math.cos(a)*d,z=cz+Math.sin(a)*d;
        if(!lawn(x,z))continue;
        const edge=clamp((R-d)/8,0,1),s=rnd(.75,1.15)*(.4+.6*edge),alt=naArea(x,z,4)?rnd(.055,.115):rnd(.09,.19);
        o.position.set(x,groundY(x,z)-.01,z);o.rotation.set(0,rnd(0,6.28),0);o.scale.set(s,alt*(.4+.6*edge),s);o.updateMatrix();
        mesh.setMatrixAt(n++,o.matrix);
      }
      mesh.count=n;mesh.instanceMatrix.needsUpdate=true;
    }
    return {update};
  })();

  // ---------- construções: modelo do Blender (tools/blender/chacara.py --glb), o mesmo que foi para a Unreal ----------
  // Uma malha por material. As texturas entram por projeção triplanar em metros (como na Unreal): sem UV e sem esticar.
  let windRotor=null;
  const waves={value:0};
  function triplanar(color,map,nmap,size,props={}){
    const m=new T.MeshStandardMaterial({color,roughness:.85});
    const u={triMap:{value:map},triNor:{value:nmap},triScale:{value:1/size},triNs:{value:props.ns??.8},triAvg:{value:props.avg||0},triC:{value:props.c??.5},triStain:{value:props.stain||0},triStainCol:{value:new T.Color(props.stainCol??0xada99f)},
      triOrtho:{value:props.ortho||0},triGrime:{value:props.grime||0},triSlope:{value:new T.Vector4(SLOPE.top,SLOPE.bottom,LOT.z0,LOT.z1)},triOTex:{value:orthoTex},triORect:{value:new T.Vector4(OX,OZ,OW,OD)}};
    delete props.ortho;delete props.grime;delete props.avg;delete props.c;delete props.ns;delete props.stain;delete props.stainCol;Object.assign(m,props);
    m.onBeforeCompile=sh=>{
      Object.assign(sh.uniforms,u);
      sh.vertexShader='varying vec2 vAlt;varying vec3 vWPos;varying vec3 vWNor;\n'+sh.vertexShader.replace('#include <worldpos_vertex>',
        '#include <worldpos_vertex>\nvAlt=uv*8.;vWPos=(modelMatrix*vec4(transformed,1.)).xyz;vWNor=normalize(mat3(modelMatrix)*objectNormal);');
      sh.fragmentShader='varying vec2 vAlt;uniform sampler2D triMap,triNor;uniform float triScale,triNs,triAvg,triC,triStain,triOrtho,triGrime;uniform vec4 triSlope;uniform vec3 triStainCol;uniform sampler2D triOTex;uniform vec4 triORect;varying vec3 vWPos;varying vec3 vWNor;\n'+NOISE+sh.fragmentShader
        .replace('#include <map_fragment>',`#include <map_fragment>
          vec3 tN=normalize(vWNor);vec3 bl=pow(abs(tN),vec3(4.));bl/=bl.x+bl.y+bl.z;vec3 tp=vWPos*triScale;
          vec4 tc=texture2D(triMap,tp.zy)*bl.x+texture2D(triMap,tp.xz)*bl.y+texture2D(triMap,tp.xy)*bl.z;
          // triAvg>0: a cor vem do material e a textura só dá variação de brilho (como o detail() do Blender)
          if(triAvg>0.)diffuseColor.rgb*=mix(1.,dot(tc.rgb,vec3(.2126,.7152,.0722))/triAvg,triC);else diffuseColor.rgb*=tc.rgb;
          if(triStain>0.){
            // telha velha: manchas escuras de mofo e sujeira, mais fortes onde a água escorre, e cada telha num tom
            float m=smoothstep(.42,.78,nFbm(vWPos.xz*.32+vWPos.y*.2));
            float st=smoothstep(.55,.9,nVal(vec2(vWPos.x*1.7+vWPos.z*.3,vWPos.y*9.)));
            float t=nHash(floor(vWPos.xz*vec2(4.,3.)+floor(vWPos.y*3.)));
            diffuseColor.rgb*=(.9+.2*t);
            diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*triStainCol,clamp(m*.75+st*.25,0.,1.)*triStain);}
          if(triGrime>0.){
            // parede de verdade: barra suja de respingo de chuva e terra vermelha perto do chão, escorridos irregulares
            // vAlt = altura acima do piso e distância do beiral, em metros (vem do modelo); muros soltos usam o relevo
            float gy=vAlt.x>.0?vAlt.x:vWPos.y-(triSlope.x+(triSlope.y-triSlope.x)*(vWPos.z-triSlope.z)/(triSlope.w-triSlope.z));
            float be=vAlt.x>.0?vAlt.y:9.,al=vWPos.x+vWPos.z;
            float n=nFbm(vec2(al,vWPos.y*.6)*1.7),n2=nFbm(vec2(al*4.,vWPos.y*3.));
            // respingo de terra vermelha: denso no pé, pintado em cima
            float splash=(1.-smoothstep(.02,.22+.4*n,gy))*.85+(1.-smoothstep(.1,.9,gy))*smoothstep(.55,.75,n2)*.4;
            diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.86,.55,.36),clamp(splash,0.,1.)*triGrime);
            // escorridos finos de mofo que descem do beiral, e mancha larga de umidade
            float fio=smoothstep(.62,.95,nVal(vec2(al*9.,vWPos.y*.25)))*smoothstep(.35,.7,nFbm(vec2(al*.7,3.)))*(1.-smoothstep(.2,2.2,be));
            float umi=smoothstep(.5,.8,nFbm(vec2(al*.5+9.,vWPos.y*.5)))*.35;
            diffuseColor.rgb*=1.-clamp(fio*.45+umi*.35,0.,1.)*triGrime*vec3(.75,.72,.8);
            // sombra macia embaixo do beiral
            diffuseColor.rgb*=mix(1.,.72+.28*smoothstep(.0,.7,be),step(.0001,vAlt.x));
            diffuseColor.rgb*=.93+.14*nFbm(vWPos.xy*.8+vWPos.zy*.8);}
          if(triOrtho>0.){
            // foto real do drone vista de cima (ortofoto): cor, manchas e remendos verdadeiros do telhado/piso;
            // a textura em metros continua dando o relevo fino (ondas da telha, juntas)
            vec2 ou=vec2((vWPos.x-triORect.x)/triORect.z,1.-(vWPos.z-triORect.y)/triORect.w);
            vec3 oc=texture2D(triOTex,ou).rgb;
            float d=triAvg>0.?dot(tc.rgb,vec3(.2126,.7152,.0722))/triAvg:dot(tc.rgb,vec3(.2126,.7152,.0722))/.35;
            vec3 photo=oc*mix(1.,clamp(d,.5,1.6),.85)*.94;
            float up=smoothstep(.25,.6,tN.y);
            // copa de árvore que passa por cima da beirada na foto (verde) e sombra muito escura: fica a cor do material
            float leaf=smoothstep(.0,.06,oc.g-max(oc.r,oc.b)*.98);
            float dark=1.-smoothstep(.025,.07,dot(oc,vec3(.2126,.7152,.0722)));
            diffuseColor.rgb=mix(diffuseColor.rgb,photo,up*triOrtho*(1.-max(leaf,dark*.7)));}`)
        .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
          {vec3 nx=texture2D(triNor,tp.zy).xyz*2.-1.,ny=texture2D(triNor,tp.xz).xyz*2.-1.,nz=texture2D(triNor,tp.xy).xyz*2.-1.;
           nx.xy*=triNs;ny.xy*=triNs;nz.xy*=triNs;
           vec3 wx=vec3(nx.xy+tN.zy,abs(nx.z)*tN.x).zyx,wy=vec3(ny.xy+tN.xz,abs(ny.z)*tN.y).xzy,wz=vec3(nz.xy+tN.xy,abs(nz.z)*tN.z);
           vec3 wn=normalize(wx*bl.x+wy*bl.y+wz*bl.z);
           normal=normalize((viewMatrix*vec4(wn,0.)).xyz);}`);
    };
    m.customProgramCacheKey=()=>'tri3';
    return m;
  }
  const PBR=(n,size)=>[tex(n+'-Diffuse.webp'),tex(n+'-nor_gl.webp',1,false),size];
  const T_TILE=[tex('clay_roof_tiles_02-Diffuse.webp'),tex('clay_roof_tiles_02-nor_gl.webp',1,false),2.5];
  const T_PLASTER=[tex('clay_plaster-Diffuse.webp'),tex('clay_plaster-nor_gl.webp',1,false),2.0];
  const T_FLOOR=[tex('concrete_tiles-Diffuse.webp'),tex('concrete_tiles-nor_gl.webp',1,false),1.85];
  const T_SQUARE=[tex('square_tiles-Diffuse.webp'),tex('square_tiles-nor_gl.webp',1,false),2.4];
  const T_GRAVEL=[tex('gravel_concrete-Diffuse.webp'),tex('gravel_concrete-nor_gl.webp',1,false),2.12];
  const T_SOIL=[soilD,soilN,2.0];
  const T_WOOD=[planks,planksN,1.0],T_ZINC=[zinc,zincN,1.12],T_FIBRO=[fibroMap,fibroN,2.0];
  const T_BRICK=[tex('red_brick-Diffuse.webp'),tex('red_brick-nor_gl.webp',1,false),2.0],T_GOIAS=[tex('pedra_goias-Diffuse.webp'),tex('pedra_goias-nor_gl.webp',1,false),3.2];
  const LUM=new Map([[T_PLASTER[0],.115],[T_FLOOR[0],.107],[T_SQUARE[0],.124],[T_GRAVEL[0],.24],[T_WOOD[0],.139]]);
  const tri=(t,color,props={})=>triplanar(color,t[0],t[1],t[2],{avg:LUM.get(t[0])||0,...props});
  // caustica na pintura/azulejo da piscina e ondas na água (como no Vereda)
  function waterCoords(sh){sh.uniforms.uWaves=waves;
    sh.vertexShader='varying vec2 vWater;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvWater=(modelMatrix*vec4(position,1.)).xz;');
    sh.fragmentShader='uniform float uWaves;varying vec2 vWater;\n'+sh.fragmentShader;}
  const poolTileMat=std(0x3fb4e6,{roughness:.3});
  poolTileMat.onBeforeCompile=sh=>{waterCoords(sh);sh.fragmentShader=sh.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
    {vec2 p=vWater*3.4;float t=uWaves;
     float a=sin(p.x+sin(p.y*1.1+t*.95)*.91+t*.8),b=sin(p.y+sin(p.x*.84-t*.72)*1.13-t*.71),c=sin((p.x+p.y)*.86+sin(p.x*.69+p.y*.41+t*.83));
     float f=pow(max(0.,1.-abs(a*.46+b*.32+c*.22)),9.);
     vec2 g=fract(vWater/.15);float grout=step(.94,max(g.x,g.y));
     diffuseColor.rgb*=(.86+f*.5)*(1.-grout*.18);}`);};
  const waterMat=new T.MeshPhysicalMaterial({color:0x2aa6d6,roughness:.05,metalness:0,clearcoat:1,clearcoatRoughness:.08,ior:1.333,
    transparent:true,opacity:.55,depthWrite:false,envMapIntensity:1.1});
  waterMat.onBeforeCompile=sh=>{waterCoords(sh);sh.fragmentShader=sh.fragmentShader.replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
    {vec2 p=vWater;float t=uWaves;
     vec2 s=vec2(cos(dot(p,vec2(2.4,1.7))-t*1.6),cos(dot(p,vec2(-1.6,2.9))+t*1.3))*.054
           +vec2(cos(dot(p,vec2(7.3,-4.1))+t*2.7),cos(dot(p,vec2(3.5,8.2))-t*2.1))*.033
           +vec2(cos(dot(p,vec2(12.3,6.6))-t*3.4),cos(dot(p,vec2(6.1,-11.2))+t*3.1))*.014;
     normal=normalize(normal+mat3(viewMatrix)*vec3(s.x,0.,s.y));}`);};
  const glassMat=new T.MeshPhysicalMaterial({color:0x2a3a40,roughness:.06,metalness:.1,clearcoat:1,envMapIntensity:1.5,transparent:true,opacity:.42});
  const placaMat=std(0xffffff,{map:tex('placa_fenix.png'),roughness:.6});placaMat.map.wrapS=placaMat.map.wrapT=T.ClampToEdgeWrapping;placaMat.map.flipY=false;
  const MATS={
    telha:tri(T_TILE,0xe6d4c8,{roughness:.8,stain:.85,ortho:.85,ns:1.5}),telha_desbotada:tri(T_TILE,0xf2ddd2,{roughness:.82,stain:.7,ortho:.85,ns:1.5}),
    telha_laranja:std(0xb97a55,{roughness:.85,side:T.DoubleSide}),zinco_ferrugem:tri(T_FIBRO,0xc9bfb6,{roughness:.85,stain:.9,stainCol:0xe0a080,ortho:.85}),zinco_azul:tri(T_ZINC,0x7aa0d4,{roughness:.5,metalness:.35}),
    zinco_claro:tri(T_ZINC,0xffffff,{roughness:.45,metalness:.4}),fibrocimento:tri(T_FIBRO,0xffffff,{roughness:.9,ortho:.8}),
    madeira:tri(T_WOOD,0x9c7a56,{c:.8}),tabuas:tri(T_WOOD,0x8b6a49,{c:.8}),esteio:tri(T_WOOD,0x6b4e36,{c:.8}),porta:tri(T_WOOD,0x5e3f2a,{c:.8}),
    parede_madeira:tri(T_WOOD,0x6e4c36,{c:.8}),veneziana:tri(T_WOOD,0x5a4230,{c:.8}),
    concreto:tri(T_GRAVEL,0xb9b5ac),embasamento:tri(T_GRAVEL,0x9a9488),piso:tri(T_FLOOR,0xc4bcae,{roughness:.9,c:.35}),
    deck_piscina:tri(T_FLOOR,0xe6c9a4,{roughness:.88,c:.7,ns:1.2}),pedra_goias:tri(T_GOIAS,0xffffff,{roughness:.88,ns:1.1}),
    piso_ceramico:tri(T_SQUARE,0xa4503a,{roughness:.6,c:.3}),
    reboco_white:tri(T_PLASTER,0xf3f0e8,{roughness:.92,ns:.55,c:.24,grime:1}),reboco_beige:tri(T_PLASTER,0xe8d8ba,{roughness:.92,ns:.55,c:.24,grime:1}),
    reboco_mint:tri(T_PLASTER,0xd4e8d4,{roughness:.92,ns:.55,c:.24,grime:1}),reboco_olive:tri(T_PLASTER,0xa6a87c,{roughness:.92,ns:.55,c:.24,grime:1}),
    reboco_brick:tri(T_PLASTER,0xc87856,{roughness:.92,ns:.55,c:.24,grime:1}),tijolo:tri(T_BRICK,new T.Color(1.75,1.32,1.05),{roughness:.9,ns:1,grime:.55}),
    chamine:tri(T_BRICK,new T.Color(1.25,.95,.9),{roughness:.9}),terra_vermelha:tri(T_SOIL,0xf0e4dc,{roughness:.97,ns:1.3}),
    interior:std(0x15181a,{roughness:1}),cortina:std(0xe4dccb,{roughness:.95}),granito:tri(T_GRAVEL,0x8d8781,{roughness:.6,c:.6}),
    aluminio_escuro:std(0x2b2724,{roughness:.38,metalness:.6}),
    caixilho:std(0xf2efe8,{roughness:.45}),forro:std(0xd9d3c7,{roughness:.95,side:T.DoubleSide}),
    ferro:std(0x2b2e30,{roughness:.45,metalness:.75}),portao_verde:std(0x2f6b3d,{roughness:.45,metalness:.5}),
    trelica:std(0x8f9496,{roughness:.4,metalness:.8}),tela:std(0x9da3a0,{roughness:.5,metalness:.6,transparent:true,opacity:.35,side:T.DoubleSide,depthWrite:false}),
    caixa_dagua:std(0xeef0ee,{roughness:.4}),tanque_azul:std(0x2f6fb5,{roughness:.4}),lona_azul:std(0x4d6f8e,{roughness:.72}),
    sombrite:std(0x26292b,{roughness:.95,side:T.DoubleSide}),plastico_estufa:std(0x8b887f,{roughness:.8,side:T.DoubleSide,emissive:0x1c1b16}),
    vidro:glassMat,vidro_varanda:new T.MeshPhysicalMaterial({color:0x8fa8a4,roughness:.04,clearcoat:1,envMapIntensity:1.8,transparent:true,opacity:.3}),agua:waterMat,azulejo_piscina:poolTileMat,placa_fenix:placaMat,
    inox:std(0xd8dcdf,{roughness:.18,metalness:1}),borda_piscina:std(0xb8e6ef,{roughness:.3}),
  };
  const plantasTex=tex('plantas.webp');plantasTex.wrapS=plantasTex.wrapT=T.ClampToEdgeWrapping;
  const solids=[],cutParts=[];
  // piso(x,z): altura do piso construído (deck, laje, calçada) ou do terreno; noPiso roda depois que as construções carregam
  const raio=new T.Raycaster(),filaPiso=[];let temPiso=false;
  const noPiso=f=>temPiso?f():filaPiso.push(f);
  function piso(x,z){const g=groundY(x,z);raio.set(V(x,g+.9,z),V(0,-1,0));raio.far=.9;const h=raio.intersectObjects(solids,true)[0];return h?Math.max(g,h.point.y):g;}
  // ---------- telhados: telha por telha ----------
  // O modelo traz só a água lisa do telhado. Aqui cada água recebe as telhas de verdade (capa e canal no barro, onda no
  // fibrocimento e no zinco), com a cor de cada telha lida da ortofoto do drone. De longe volta a água lisa.
  const TELHA_X=HQ?[-.5,-.42,-.32,-.18,0,.18,.32,.42,.5]:[-.5,-.36,-.16,.16,.36,.5];
  const ondaX=HQ?[-.5,-.375,-.25,-.125,0,.125,.25,.375,.5]:[-.5,-.25,0,.25,.5];
  const capa=x=>.008+.074*Math.sqrt(Math.max(0,1-(x/.43)**2)),onda=a=>x=>.006+a*(.5+.5*Math.cos(x*2*Math.PI));
  // [largura, comprimento, perfil, pontos, degrau, mofo, rugosidade, telhas por chapa]
  const PERFIL={telha:[.215,.37,capa,TELHA_X,.022,.75,.86,1],telha_desbotada:[.215,.37,capa,TELHA_X,.022,.5,.9,1],
    zinco_ferrugem:[.177,1.6,onda(.05),ondaX,.012,.55,.9,6],fibrocimento:[.177,1.6,onda(.05),ondaX,.012,.7,.94,6],
    telha_laranja:[.177,1.6,onda(.05),ondaX,.012,.35,.9,6],
    zinco_azul:[.2,2.4,onda(.03),ondaX,.006,.25,.55,5],zinco_claro:[.2,2.4,onda(.03),ondaX,.006,.2,.5,5]};
  function telhaGeo(xs,f,deg,esp){
    const P=[],N=[],A=[],I=[],mx=Math.max(...xs.map(f)),L=xs.length;
    const nor=x=>{const e=.02,d=(f(Math.min(.5,x+e))-f(Math.max(-.5,x-e)))/(2*e)/esp;return V(-d,0,1).normalize();};
    for(const [y,z0] of [[0,deg],[1.05,0]])for(const x of xs){const n=nor(x);P.push(x,y,f(x)+z0);N.push(n.x,n.y,n.z);A.push(.5+.5*f(x)/mx);}
    for(let i=0;i<L-1;i++)I.push(i,i+1,L+i+1,i,L+i+1,L+i);
    if(HQ){const b=P.length/3;for(const z of [deg,-.004])for(const x of xs){P.push(x,0,f(x)+z);N.push(0,-1,.2);A.push(z>0?.62:.25);}
      for(let i=0;i<L-1;i++)I.push(b+i,b+L+i+1,b+i+1,b+i,b+L+i,b+L+i+1);}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));
    g.setAttribute('aSom',new T.Float32BufferAttribute(A,1));g.setIndex(I);return g;
  }
  const corOrto=new Promise(ok=>{const im=new Image();im.onerror=()=>ok(null);im.onload=()=>{const w=2000,h=Math.round(w*im.height/im.width),c=document.createElement('canvas');c.width=w;c.height=h;
    const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0,w,h);ok({w,h,d:x.getImageData(0,0,w,h).data});};im.src=assets['telhados.jpg'];});
  const cobrir=[],aguas=[];let cortado=false;
  function telhaMat(mofo,rug,metal){
    const m=new T.MeshStandardMaterial({color:0xffffff,roughness:rug,metalness:metal,side:T.DoubleSide});
    m.onBeforeCompile=sh=>{sh.uniforms.tDet={value:T_PLASTER[0]};sh.uniforms.uMofo={value:mofo};
      sh.vertexShader='attribute float aSom;attribute vec3 iCorte;varying float vSom,vCorte;varying vec2 vTl;varying vec3 vTw;\n'+sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
        vSom=aSom;vTl=position.xy;vCorte=dot(iCorte,vec3(position.xy,1.));vTw=(instanceMatrix*vec4(position,1.)).xyz;`);
      sh.fragmentShader='uniform sampler2D tDet;uniform float uMofo;varying float vSom,vCorte;varying vec2 vTl;varying vec3 vTw;\n'+NOISE+sh.fragmentShader.replace('#include <map_fragment>',`if(vCorte<0.)discard;
        #include <map_fragment>
        vec2 du=vec2(vTw.x+vTw.z*.6,vTw.z-vTw.x*.6+vTw.y);
        float dt=dot(texture2D(tDet,du*.9).rgb,vec3(.2126,.7152,.0722))/.115;
        diffuseColor.rgb*=mix(1.,clamp(dt,.4,1.7),.55);
        // mofo escuro: manchas largas, mais forte no canal e na ponta de baixo da telha (fotos 0593 e 0595)
        float mf=smoothstep(.42,.72,nFbm(du*.55))*.6+smoothstep(.5,.8,nFbm(du*5.))*.55;
        mf*=mix(1.15,.55,vSom)+.35*(1.-smoothstep(.0,.3,vTl.y));
        diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.3,.27,.25)+vec3(.006,.006,.004),clamp(mf*uMofo,0.,.85));
        // canal na sombra e sombra da telha de cima
        diffuseColor.rgb*=vSom*mix(.45,1.,1.-smoothstep(.88,1.,vTl.y));`);};
    m.customProgramCacheKey=()=>'telha';return m;
  }
  function telhar(orto){
    const px=(x,z)=>{if(!orto)return null;const i=(clamp(Math.floor((x-OX)/OW*orto.w),0,orto.w-1)+clamp(Math.floor((z-OZ)/OD*orto.h),0,orto.h-1)*orto.w)*4,d=orto.d;return [d[i],d[i+1],d[i+2]];};
    const serve=(c,barro)=>c&&(!barro||c[0]>c[2]*1.06)&&c[1]<Math.max(c[0],c[2])*1.0&&c[0]+c[1]+c[2]>150;
    const G={},Mt={},geo=n=>G[n]||(G[n]=telhaGeo(PERFIL[n][3],PERFIL[n][2],PERFIL[n][4],PERFIL[n][0])),mat=n=>Mt[n]||(Mt[n]=telhaMat(PERFIL[n][5],PERFIL[n][6],n==='zinco_claro'?.25:0));
    const cumGeo=telhaGeo(HQ?[-.5,-.45,-.32,-.12,.12,.32,.45,.5]:[-.5,-.35,0,.35,.5],x=>.1*Math.sqrt(Math.max(0,1-(x/.5)**2)),.022,.25);
    const nova=(g,m,L)=>{const im=new T.InstancedMesh(g.clone(),m,L.length),k=new Float32Array(L.length*3);
      L.forEach((t,i)=>{im.setMatrixAt(i,t.m);im.setColorAt(i,t.c);k.set(t.k||[0,0,1],i*3);});
      im.geometry.setAttribute('iCorte',new T.InstancedBufferAttribute(k,3));im.receiveShadow=true;im.computeBoundingSphere();return im;};
    for(const [o,nome] of cobrir){
      const p=o.geometry.attributes.position,ix=o.geometry.index,nT=(ix?ix.count:p.count)/3,tri=[];
      const vt=i=>V().fromBufferAttribute(p,ix?ix.getX(i):i).applyMatrix4(o.matrixWorld);
      for(let i=0;i<nT;i++){const v=[vt(i*3),vt(i*3+1),vt(i*3+2)],n=v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0])),a=n.length()/2;if(a<.2)continue;n.normalize();
        const mx=Math.max(v[0].distanceTo(v[1]),v[1].distanceTo(v[2]),v[2].distanceTo(v[0]));
        if(n.y>.55&&2*a/mx>.45)tri.push({v,n,f:-1});}
      // junta os triângulos da mesma água
      const faces=[];
      tri.forEach((t,i)=>{if(t.f>=0)return;const f=faces.length,fila=[t];t.f=f;faces.push({n:t.n,p:[]});
        while(fila.length){const a=fila.pop();faces[f].p.push(...a.v);
          for(const b of tri)if(b.f<0&&b.n.dot(a.n)>.9995&&b.v.filter(q=>a.v.some(r=>r.distanceTo(q)<.04)).length>1){b.f=f;fila.push(b);}}});
      const [W,Lt,,,,,,chapa]=PERFIL[nome];
      for(const F of faces){
        const n=F.n,c0=F.p.reduce((s,q)=>s.add(q),V()).multiplyScalar(1/F.p.length);F.c=c0;
        let up=V(0,1,0).addScaledVector(n,-n.y);if(up.length()<.02){const b=new T.Box3().setFromPoints(F.p),z=b.getSize(V());up=z.x<z.z?V(1,0,0):V(0,0,1);up.addScaledVector(n,-up.dot(n));}up.normalize();
        const u=up.clone().cross(n).normalize(),q=F.p.map(v=>[v.clone().sub(c0).dot(u),v.clone().sub(c0).dot(up),v]);
        // contorno convexo da água, no plano dela
        const srt=q.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]),cr=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),meia=L=>{const h=[];for(const r of L){while(h.length>1&&cr(h[h.length-2],h[h.length-1],r)<=.02)h.pop();h.push(r);}h.pop();return h;};
        F.h=[...meia(srt),...meia(srt.slice().reverse())];
        const x0=Math.min(...q.map(r=>r[0])),x1=Math.max(...q.map(r=>r[0])),y0=Math.min(...q.map(r=>r[1])),y1=Math.max(...q.map(r=>r[1]));
        const nc=Math.max(1,Math.round((x1-x0)/W)),nr=Math.max(1,Math.round((y1-y0+.06)/Lt)),w=(x1-x0)/nc,l=(y1-y0+.06)/nr;
        const ed=F.h.map((a,i)=>{const b=F.h[(i+1)%F.h.length],L=Math.hypot(b[0]-a[0],b[1]-a[1])||1;return [-(b[1]-a[1])/L,(b[0]-a[0])/L,((b[1]-a[1])*a[0]-(b[0]-a[0])*a[1])/L,Math.abs(b[1]-a[1])/L];}).filter(e=>e[3]>.05);
        const L=[],cel=[];
        for(let r=0;r<nr;r++)for(let c=0;c<nc;c++){
          const x=x0+(c+.5)*w,y=y0-.06+r*l;let k=null,pior=-1e-3,fora=false;
          for(const e of ed){const v=[[-.5,0],[.5,0],[-.5,1],[.5,1]].map(([a,b])=>e[0]*(x+a*w)+e[1]*(y+b*l)+e[2]);if(Math.max(...v)<=.01){fora=true;break;}
            const m=Math.min(...v);if(m<pior-.012){pior=m;k=[e[0]*w,e[1]*l,e[0]*x+e[1]*y+e[2]];}}
          if(fora)continue;
          const pos=c0.clone().addScaledVector(u,x).addScaledVector(up,y),me=pos.clone().addScaledVector(up,l/2);
          cel.push({pos,k,o:px(me.x,me.z),j:Math.floor(c/chapa)*31+r});}
        // cor média da água nos trechos sem copa nem sombra: vale onde a foto está encoberta
        const barroF=nome==='telha',nomi=[172,112,86],pequeno=barroF&&(x1-x0)*(y1-y0)<16,bons=cel.filter(t=>serve(t.o,barroF)),portao=c0.x<-105?.52:1;let md=!pequeno&&nome!=='telha_laranja'&&bons.length>cel.length*.12?[0,1,2].map(i=>bons.reduce((s,t)=>s+t.o[i],0)/bons.length):({telha:[176,118,96],telha_desbotada:[205,190,178],zinco_ferrugem:[142,112,104],fibrocimento:[150,146,140],zinco_azul:[110,142,176],zinco_claro:[205,208,208],telha_laranja:[206,142,100]})[nome];
        // barro claro pelo sol na foto aérea: devolve o tom de cerâmica visto nas fotos de perto
        const quente=c=>{if(!barroF)return nome==='telha_desbotada'?[c[0]*1.03,c[1]*.97,c[2]*.88]:nome==='zinco_ferrugem'?[c[0]*.92,c[1]*.79,c[2]*.72]:c;const k=(c[0]*.3+c[1]*.59+c[2]*.11)/127;return c.map((v,i)=>v*.45+nomi[i]*k*.55*.94);};md=quente(md);F.cor=md;const reg=new T.Matrix4().makeBasis(u,up,n),tons=new Map();
        for(const t of cel){const bz=nome==='zinco_azul'||nome==='zinco_claro'?[1,1,1]:null,a=serve(t.o,barroF)&&!bz&&!pequeno&&nome!=='telha_laranja'?quente(t.o):md,s=chapa>1?.38:.62;
          if(!tons.has(t.j)||chapa===1)tons.set(t.j,[chapa>1?rnd(.93,1.05):rnd(.84,1.12),rnd(-.03,.03)]);const [tm,hu]=tons.get(t.j),c=new T.Color();
          const mix=[0,1,2].map(i=>clamp((a[i]*s+md[i]*(1-s))/255*tm*portao*(1+(i===0?hu:i===2?-hu:0)),0,1));c.setRGB(...mix,T.SRGBColorSpace);
          L.push({m:reg.clone().scale(V(w,l,1)).setPosition(t.pos.addScaledVector(n,.004+(chapa===1?rnd(0,.006):0))),c,k:t.k});}
        F.g=new T.Group();F.g.userData.c2=cutParts.includes(o)||!!o.userData.c2;if(L.length)F.g.add(nova(geo(nome),mat(nome),L));
        F.g.userData.c=c0;scene.add(F.g);aguas.push(F.g);
      }
      // cumeeiras e espigões: telhas de capa sobre o encontro de duas águas
      const pt=(a,b)=>a.distanceTo(b)<.12;
      faces.forEach((A,i)=>faces.slice(i+1).forEach(B=>{
        if(B.c.clone().sub(A.c).dot(A.n)>-.05)return;
        const com=A.h.map(r=>r[2]).filter(a=>B.h.some(b=>pt(a,b[2])));if(com.length<2)return;
        let [a,b]=com;if(a.y>b.y)[a,b]=[b,a];const d=b.clone().sub(a),cp=d.length();if(cp<.4)return;d.normalize();
        const z=A.n.clone().add(B.n);z.addScaledVector(d,-z.dot(d)).normalize();const x=d.clone().cross(z),nn=Math.max(1,Math.round(cp/.36)),l=cp/nn,reg=new T.Matrix4().makeBasis(x,d,z),L=[];
        const barro=/^telha/.test(nome),cor=barro?A.cor.map((v,k)=>(v+B.cor[k])/2):/zinco_a|zinco_c/.test(nome)?A.cor:[172,104,78];
        for(let k=0;k<nn;k++){const t=rnd(.82,1.05),c=new T.Color().setRGB(...cor.map(v=>clamp(v/255*t,0,1)),T.SRGBColorSpace);
          L.push({m:reg.clone().scale(V(.27,l,1.05)).setPosition(a.clone().addScaledVector(d,k*l).addScaledVector(z,barro?.052:.03)),c});}
        A.g.add(nova(cumGeo,mat(barro?nome:'telha'),L));}));
    }
    telhasPerto(NaN);refresh();
  }
  const VER=HQ?95:42;let tx=0,ty=60,tz=0;
  function telhasPerto(x,y,z){if(x===x){tx=x;ty=y;tz=z;}
    for(const g of aguas){const c=g.userData.c;g.visible=!(cortado&&g.userData.c2)&&Math.hypot(c.x-tx,c.y-ty,c.z-tz)<VER;}}
  const plantaAntiga=[],areaPlanta=[];
  function setCutaway(on){cortado=on;plantaAntiga.forEach(([,o])=>{o.visible=on;});areaPlanta.forEach(o=>{o.visible=!on;});cutParts.forEach(o=>{o.visible=!on;});telhasPerto(NaN);renderer.shadowMap.needsUpdate=true;refresh();}
  Object.assign(MATS,{casca_coco:tri(T_WOOD,0x93887a,{c:.6}),coco:std(0x7d8a3a,{roughness:.5})});
  const loaded=new Promise(ok=>{
    const gl=new GLTFLoader();gl.setMeshoptDecoder(MeshoptDecoder);
    // áreas realistas: as peças antigas que caem dentro delas saem e entra o modelo do Blender com a luz gravada
    areas=areasRealistas({scene,HQ,refresh,MATS,orthoMat,OX,OZ,OW,OD,foliageMat,noite:waves,sombra:()=>{renderer.shadowMap.needsUpdate=true;},
      texturas:{madeira:planksN,reboco:T_PLASTER[1],tijolo:T_BRICK[1],pedra:T_GOIAS[1],terra:soilN,plantas:plantasTex}});
    const novas=Promise.all(AREAS.map(a=>areas.carregar(a,gl))).then(L=>{for(const [i,a] of L.entries())if(a){solids.push(a.grupo);if(AREAS[i].planta){areaPlanta.push(a.grupo);a.grupo.visible=!cortado;for(const [o] of a.telhados)o.userData.c2=true;}a.grupo.updateMatrixWorld(true);for(const [o,n] of a.telhados)if(PERFIL[n])cobrir.push([o,n]);}});
    // letreiro "Chácara Fênix": a imagem não passa pela gravação de cor da área do portão
    if(AREAS.some(q=>q.nome==='portao')){const g=new T.PlaneGeometry(1.58,.88),u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setY(i,1-u.getY(i));
      const o=new T.Mesh(g,placaMat);o.rotation.y=-Math.PI/2;o.position.set(-117.975,relevoArea(-117.9,.15,baseY(-117.9,.15))+1.35,.15);o.receiveShadow=true;scene.add(o);}
    const semArea=o=>{const g=o.geometry,p=g.attributes.position,ix=g.index;if(!ix)return;const v=[V(),V(),V()],I=[];
      for(let i=0;i<ix.count;i+=3){let x=0,z=0;for(let k=0;k<3;k++){v[k].fromBufferAttribute(p,ix.getX(i+k)).applyMatrix4(o.matrixWorld);x+=v[k].x/3;z+=v[k].z/3;}
        if(!naConstrucao(x,z))I.push(ix.getX(i),ix.getX(i+1),ix.getX(i+2));}
      if(I.length===ix.count)return;
      // planta da casa 2 ("por dentro"): guarda as paredes antigas, que têm os cômodos, só para esse modo
      if(!/__c2/.test(o.name)){const J=[];for(let i=0;i<ix.count;i+=3){let x=0,z=0;for(let k=0;k<3;k++){v[k].fromBufferAttribute(p,ix.getX(i+k)).applyMatrix4(o.matrixWorld);x+=v[k].x/3;z+=v[k].z/3;}
        if(AREAS.some(a=>a.planta&&x>a.obj[0]&&x<a.obj[2]&&z>a.obj[1]&&z<a.obj[3]))J.push(ix.getX(i),ix.getX(i+1),ix.getX(i+2));}
        if(J.length){const c=o.clone();c.geometry=g.clone();c.geometry.setIndex(J);c.visible=false;c.position.y+=.4;plantaAntiga.push([o.parent,c]);}}
      g.setIndex(I);};
    gl.load('modelo/construcoes.glb',g=>{
      g.scene.updateMatrixWorld(true);g.scene.traverse(o=>{if(o.isMesh)semArea(o);});for(const [pai,o] of plantaAntiga)pai.add(o);
      g.scene.traverse(o=>{
        if(!o.isMesh)return;
        if(/__c2/.test(o.name))cutParts.push(o); // telhado da casa 2: some no modo planta
        const name=(o.material.name||o.name).replace(/\.\d+$/,'');if(PERFIL[name])cobrir.push([o,name]);
        o.material=MATS[name]||std(o.material.color||0xcccccc);
        o.castShadow=!['agua','tela','plastico_estufa'].includes(name);o.receiveShadow=true;
        if(name==='agua')o.renderOrder=3;if(name.startsWith('vidro'))o.renderOrder=2;
      });
      scene.add(g.scene);solids.push(g.scene);g.scene.updateMatrixWorld(true);novas.then(()=>{corOrto.then(telhar);temPiso=true;filaPiso.forEach(f=>f());renderer.shadowMap.needsUpdate=true;refresh();});renderer.shadowMap.needsUpdate=true;refresh();ok();
    },undefined,e=>{console.error('modelo das construções',e);ok();});
  });

  // ---------- vegetação: folhas reais em cartões com transparência ----------
  const windU={value:0};let arvoresPerto=()=>{},cercaPerto=()=>{},copaMat,cascaMat;
  function foliageMat(color=0xffffff,sway=true){
    const m=new T.MeshStandardMaterial({color,map:null,alphaTest:.42,side:T.DoubleSide,vertexColors:true,roughness:.82,metalness:0});
    m.alphaToCoverage=HQ;
    m.onBeforeCompile=sh=>{
      sh.uniforms.uTime=windU;
      if(sway)sh.vertexShader='uniform float uTime;\n'+sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
        #ifdef USE_INSTANCING
          vec3 ip=instanceMatrix[3].xyz;
        #else
          vec3 ip=vec3(0.);
        #endif
        float sw=sin(uTime*1.6+ip.x*.31+ip.z*.23)*.6+sin(uTime*3.1+ip.x*.7+position.x*4.+position.y*3.)*.3;
        transformed.xz+=vec2(.05,.035)*sw*(position.y+1.);`);
      // folhas finas: a normal não inverte no verso (a luz atravessa como numa copa real)
      sh.fragmentShader=sh.fragmentShader.replace('#include <normal_fragment_begin>',
        T.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;',''));
    };
    m.customProgramCacheKey=()=>'foliage'+sway;
    return m;
  }
  // Árvores escaneadas de verdade (Poly Haven, CC0), preparadas por tools/blender/arvores.py: tronco e galhos em malha
  // reduzida e, em cada ramo, dois cartões cruzados com a foto de um ramo da própria árvore (atlas copas.webp).
  // Tudo em altura 1; perto da câmera entra a versão completa, longe a leve.
  const copaTex=tex('copas.webp');copaTex.wrapS=copaTex.wrapT=T.ClampToEdgeWrapping;
  const lerB64=(t,K)=>new K(Uint8Array.from(atob(t),c=>c.charCodeAt(0)).buffer);
  function galhosGeo(q){
    const v=lerB64(q.v,Int16Array),n=lerB64(q.n,Int8Array),t=lerB64(q.t,Uint16Array),P=new Float32Array(v.length),N=new Float32Array(v.length),U=new Float32Array(v.length/3*2);
    for(let i=0;i<v.length;i++){P[i]=v[i]/16000;N[i]=n[i]/127;}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('normal',new T.BufferAttribute(N,3));
    g.setAttribute('uv',new T.BufferAttribute(U,2));g.setIndex(new T.BufferAttribute(t,1));return g;
  }
  function copaGeo(k,row,frac,cresce,sd,dens=1){
    const keep=seed;seed=sd;
    const q=lerB64(k.cards,Int16Array),n=Math.round(k.nc*frac),P=[],N=[],U=[],C=[],I=[];
    const r3=(i,j)=>V(q[i*12+j]/16000,q[i*12+j+1]/16000,q[i*12+j+2]/16000),meio=V(0,(k.base+k.topo)/2,0),ry=(k.topo-k.base)/2;
    for(let j=0;j<n*dens;j++){
      const i=j%n,p=r3(i,0);p.y=k.topo-(k.topo-p.y)*1.24;const up=r3(i,3),nn=r3(i,6),hu=q[i*12+9]/16000,hr=q[i*12+10]/16000,hn=q[i*12+11]/16000,rt=up.clone().cross(nn).normalize();
      const h=Math.max(hu,hr,hn)*1.36*cresce,rel=V(p.x/k.raio,(p.y-meio.y)/ry,p.z/k.raio),fora=clamp(rel.length(),0,1.1);
      if(dens>1)p.addScaledVector(rt,rnd(-.6,.6)*hr).addScaledVector(up,rnd(-.6,.6)*hu).addScaledVector(nn,rnd(-.6,.6)*hr);
      const tom=rnd(.92,1.08),quente=rnd(.96,1.05);
      for(const lado of [rt,nn]){
        const cell=(rng()*4)|0,fx=rng()<.5?1:-1,u0=cell*.25,v0=1-(row+1)/3,b0=P.length/3;
        // ramo levemente torto, para o cartão não parecer uma placa
        const t=lado.clone().applyAxisAngle(up,rnd(-.35,.35)),w=up.clone().applyAxisAngle(t,rnd(-.3,.3));
        for(const [x,y] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
          const v=p.clone().addScaledVector(t,x*h).addScaledVector(w,y*h);P.push(v.x,v.y,v.z);
          const c=v.clone().sub(meio);c.x/=k.raio;c.y/=ry;c.z/=k.raio;
          const m=v.clone().sub(p).normalize().multiplyScalar(.5).addScaledVector(c.normalize(),.7).normalize();N.push(m.x,m.y,m.z);
          U.push(u0+.002+.246*(x*fx+1)/2,v0+.003+.327*(y+1)/2);
          // miolo e barriga da copa na sombra; topo e pontas no sol
          const o=clamp((.56+.5*fora*fora)*(.8+.26*clamp((v.y-k.base)/(k.topo-k.base),0,1)),.42,1.12)*tom;C.push(o*quente,o,o*.97);
        }
        I.push(b0,b0+1,b0+2,b0,b0+2,b0+3);
      }
    }
    seed=keep;
    const g=new T.BufferGeometry();
    for(const [nm,a,z] of [['position',P,3],['normal',N,3],['uv',U,2],['color',C,3]])g.setAttribute(nm,new T.Float32BufferAttribute(a,z));
    g.setIndex(I);return g;
  }
  const barkD=tex('japanese_zelkova_bark-Diffuse.webp'),barkN=tex('japanese_zelkova_bark-nor_gl.webp',1,false);
  barkD.repeat.set(1,1);
  // rotor do cata-vento: 14 pás em roda virada para o sul (o leme aponta para o norte), girando com o vento
  {
    const [wx,wz]=WINDMILL.c,hy=groundY(wx,wz)+WINDMILL.h+.2;
    const bladeMat=std(0xc9ccc8,{roughness:.45,metalness:.55,side:T.DoubleSide});
    windRotor=new T.Group();windRotor.position.set(wx,hy,wz+.45);
    const blade=new T.BoxGeometry(.34,1.45,.025);
    for(let i=0;i<14;i++){
      const a=i/14*Math.PI*2,arm=new T.Group();arm.rotation.z=a;
      const b=new T.Mesh(blade,bladeMat);b.position.y=.95;b.rotation.y=.35;b.castShadow=true;arm.add(b);
      windRotor.add(arm);
    }
    const ring=new T.Mesh(new T.TorusGeometry(1.62,.025,6,40),bladeMat);windRotor.add(ring);
    const ring2=new T.Mesh(new T.TorusGeometry(.42,.02,6,24),bladeMat);windRotor.add(ring2);
    const hub=new T.Mesh(new T.CylinderGeometry(.16,.16,.3,12).rotateX(Math.PI/2),bladeMat);windRotor.add(hub);
    scene.add(windRotor);
  }
  {
    const [wx,wz]=WINDMILL.c;
    const o=new T.Object3D(),c=new T.Color();
    const trees=siteData.trees.filter(([x,z])=>Math.hypot(x-wx,z-wz)>2.2&&!semArvore(x,z));
    // casca por projeção no espaço da árvore, em metros: sem esticar nos galhos
    cascaMat=std(0xb9ab99,{roughness:.95});
    cascaMat.onBeforeCompile=sh=>{sh.uniforms.bD={value:barkD};sh.uniforms.bN={value:barkN};
      sh.vertexShader='varying vec3 vB;varying vec3 vBn;varying float vBa;\n'+sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
        #ifdef USE_INSTANCING
          vB=position*vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz))+instanceMatrix[3].xyz*.37;
        #endif
        vBn=normal;vBa=position.y;`);
      sh.fragmentShader='uniform sampler2D bD,bN;varying vec3 vB;varying vec3 vBn;varying float vBa;\n'+sh.fragmentShader
        .replace('#include <map_fragment>',`vec3 bw=pow(abs(normalize(vBn)),vec3(3.));bw/=bw.x+bw.y+bw.z;vec3 bp=vB*vec3(1.5,.75,1.5);
          diffuseColor.rgb*=texture2D(bD,bp.zy).rgb*bw.x+texture2D(bD,bp.xz).rgb*bw.y+texture2D(bD,bp.xy).rgb*bw.z;
          // pé do tronco com respingo de terra; galhos de dentro da copa na sombra
          diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.15,.72,.52),diffuseColor.rgb,smoothstep(.0,.09,vBa));
          diffuseColor.rgb*=1.-.4*smoothstep(.35,.6,vBa);`)
        .replace('#include <normal_fragment_maps>',`{vec3 bn=texture2D(bN,abs(vBn.x)>abs(vBn.z)?bp.zy:bp.xy).xyz*2.-1.;
          vec3 q0=dFdx(vViewPosition),q1=dFdy(vViewPosition);normal=normalize(normal+(normalize(q0)*bn.x+normalize(cross(normal,q0))*bn.y)*.55);}`);};
    const LOD=HQ?[['hi',1,.8,2],['lo',.55,1.25,1]]:[['hi',.7,1.15,1],['lo',.3,1.55,1]],PERTO=HQ?34:16;
    copaMat=foliageMat();copaMat.map=copaTex;copaMat.alphaTest=.4;copaMat.color=new T.Color(1.28,1.25,1.2);
    {const base=copaMat.onBeforeCompile;copaMat.onBeforeCompile=sh=>{base(sh);
      sh.vertexShader='attribute float aFlor;varying float vFlor;varying vec3 vCopa;\n'+sh.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\nvFlor=aFlor;vCopa=(instanceMatrix*vec4(position,1.)).xyz;');
      sh.fragmentShader='varying float vFlor;varying vec3 vCopa;\n'+NOISE+sh.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
        if(vFlor>.0){float f=smoothstep(.62-.34*vFlor,.72-.3*vFlor,nFbm(vCopa.xz*.8+vCopa.y*.6))*smoothstep(.35,.55,nVal(vMapUv*vec2(150.,110.)))*smoothstep(.12,.3,vColor.g);
          float l=dot(sampledDiffuseColor.rgb,vec3(.33));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.75,.86,.012)*(.4+l*1.6),f*min(1.,vFlor*2.));}`);};
      copaMat.customProgramCacheKey=()=>'copa';}
    const plantas=ARVORES.map(()=>[]);
    const pes=ARVORES.map(k=>{const v=lerB64(k.hi.v,Int16Array);let a=0,b=0,n=0;for(let i=0;i<v.length;i+=3)if(v[i+1]<960){a+=v[i];b+=v[i+2];n++;}return [a/n/16000,b/n/16000];});
    for(const [x,z,r,cr,cg,cb,ring,fl] of trees){
      if(ring&&!HQ)continue; // mata em volta: só no computador
      const y=groundY(x,z),rr=Math.max(1.3,r),h=clamp(rr*1.6+3,3.6,18)*rnd(.9,1.14);
      // porte: copa larga e baixa pede a árvore mais aberta; as altas e finas, a de tronco comprido
      const q=rng(),e=rr>3.2?(q<.5?1:q<.8?2:0):(q<.74?0:q<.9?1:2),k=ARVORES[e];
      o.position.set(x,y-h*(e?.035:.012),z);o.rotation.set(rnd(-.05,.05),rnd(0,6.28),rnd(-.05,.05));
      const sx=rr/k.raio*rnd(.95,1.12);
      // o tronco da árvore escaneada não fica no meio da copa: garante o pé sempre do lado de dentro da cerca viva
      {const [bx,bz]=pes[e],ry=o.rotation.y,ca=Math.cos(ry),sa=Math.sin(ry),px=x+(bx*ca+bz*sa)*sx,pz=z+(bz*ca-bx*sa)*sx,m=1.5+rr*.22;
        o.position.x+=clamp(px,LOT.x0+m,LOT.x1-m)-px;o.position.z+=clamp(pz,LOT.z0+m,LOT.z1-m)-pz;
        // boca do portão 1: nenhum tronco na pedra da entrada, todos atrás da cerca viva
        if(px<-107){const f=clamp((-109.8-px)/11.8,0,1),zn=1+6.5*f,zs=-13.1-7*f;if(pz<zn&&pz>zs)o.position.z+=(pz>-6?zn:zs)-pz;}}
      o.scale.set(sx,h*(e===2?.92:1),sx);o.updateMatrix();
      // cor da copa vem da foto do drone, mas sem o verde "neon": tons de cerrado, oliva e acinzentados
      c.setRGB(cr/255,cg/255,cb/255,T.SRGBColorSpace);
      const hsl={};c.getHSL(hsl);c.setHSL(clamp(hsl.h,.25,.34)+rnd(-.02,.015),clamp(hsl.s*rnd(.6,.9),.2,.42),clamp(hsl.l*1.5+.13,.25,.46));
      plantas[e].push({r:rr*1.15+4,y0:y+h*.3,y1:y+h+1.5,f:fl||0,x,z,m:o.matrix.clone(),c:c.clone()});
    }
    const conj=ARVORES.map((k,e)=>LOD.map(([q,f,g,dn])=>{
      const n=plantas[e].length,a=new T.InstancedMesh(copaGeo(k,e,f,g,900+e,dn),copaMat,n),b=new T.InstancedMesh(galhosGeo(k[q]),cascaMat,n);
      for(const m of [a,b]){m.castShadow=m.receiveShadow=true;m.frustumCulled=false;scene.add(m);}
      a.setColorAt(0,c);a.geometry.setAttribute('aFlor',new T.InstancedBufferAttribute(new Float32Array(n),1));return [a,b];}));
    let ux=1e9,uz=1e9;
    arvoresPerto=(px,pz,py,forca)=>{
      if(!forca&&Math.hypot(px-ux,pz-uz)<1.5)return;ux=px;uz=pz;cercaPerto(px,pz);
      plantas.forEach((L,e)=>{const n=[0,0];
        for(const t of L){const dc=Math.hypot(t.x-px,t.z-pz);if(dc<t.r&&py>t.y0&&py<t.y1)continue; // câmera dentro da copa: essa árvore sai da frente
          const w=dc<PERTO?0:1,i=n[w]++,[a,b]=conj[e][w];a.setMatrixAt(i,t.m);b.setMatrixAt(i,t.m);a.setColorAt(i,t.c);a.geometry.attributes.aFlor.setX(i,t.f);}
        conj[e].forEach(([a,b],w)=>{a.count=b.count=n[w];a.geometry.attributes.aFlor.needsUpdate=true;a.instanceMatrix.needsUpdate=b.instanceMatrix.needsUpdate=a.instanceColor.needsUpdate=true;});});
    };
    arvoresPerto(0,0,99,true);
  }

  // ---------- cerca viva de 3 m no perímetro (esconde a cerca de arame farpado) ----------
  {
    const H=HEDGE.h,W=HEDGE.w,MOD=2.4;
    // Módulo de 2,4 m como na foto do portão (0586): caules finos saindo do chão, copa fechada em cima e rala no pé.
    // Os ramos são os mesmos escaneados das árvores (primeira linha do atlas copas.webp).
    const modulo=(sd,nLado,nTopo,tam,cruz)=>{
      const keep=seed;seed=sd;const P=[],N=[],U=[],C=[],I=[];
      const ramo=(x,y,z,n,h,tom)=>{
        const up=V(rnd(-.5,.5),1,rnd(-.5,.5));up.addScaledVector(n,-up.dot(n)).normalize();
        for(let q=0;q<cruz;q++){
          const t=(q?n.clone():up.clone().cross(n)).applyAxisAngle(up,rnd(-.5,.5)).normalize(),w=up.clone().applyAxisAngle(t,rnd(-.4,.4)),u0=((rng()*3)|0)*.25,b0=P.length/3,fx=rng()<.5?1:-1;
          for(const [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
            const v=V(x,y,z).addScaledVector(t,a*h).addScaledVector(w,b*h);P.push(v.x,v.y,v.z);
            const m=n.clone().multiplyScalar(.9).addScaledVector(v.clone().sub(V(x,y,z)).normalize(),.45).normalize();N.push(m.x,m.y,m.z);
            U.push(u0+.002+.246*(a*fx+1)/2,2/3+.003+.327*(b+1)/2);
            const o=tom*(.82+.2*clamp(v.y/H,0,1.1));C.push(o*rnd(.97,1.03),o,o*.96);}
          I.push(b0,b0+1,b0+2,b0,b0+2,b0+3);}
      };
      for(let k=0;k<nLado;k++)for(const sd2 of [-1,1]){
        const f=(k+rng())/nLado,y=.42+(H-.75)*Math.pow(f,.72),off=W/2*(.5+.36*Math.sin(clamp(y/H,0,1)*2.4))*rnd(.72,1.05);
        ramo(((k*.618+rnd(-.12,.12))%1-.5)*1.12*MOD,y,sd2*off,V(rnd(-.4,.4),.35+.4*f,sd2).normalize(),tam*rnd(.8,1.15),rnd(.72,.98));}
      for(let k=0;k<nTopo;k++){const z=rnd(-.42,.42)*W;ramo(((k*.618+rnd(-.1,.1))%1-.5)*1.1*MOD,H-.3+rnd(-.12,.22)-.22*Math.abs(z),z,V(rnd(-.4,.4),1,z*.6).normalize(),tam*rnd(.85,1.2),rnd(.95,1.12));}
      // miolo na sombra
      for(let k=0;k<nLado*.6;k++)ramo(((k*.618)%1-.5)*1.1*MOD,rnd(.75,H-.55),rnd(-.3,.3),V(rnd(-1,1),.4,rnd(-1,1)).normalize(),tam*1.1,.4);
      const g=new T.BufferGeometry();for(const [nm,a,z] of [['position',P,3],['normal',N,3],['uv',U,2],['color',C,3]])g.setAttribute(nm,new T.Float32BufferAttribute(a,z));g.setIndex(I);
      // caules finos e tortos, vários por pé
      const cs=[];for(let k=0;k<(cruz>1?15:6);k++){const x=rnd(-.5,.5)*MOD,z=rnd(-.3,.3),h=rnd(1.5,2.3),r=rnd(.012,.032),c=new T.CylinderGeometry(r*.55,r,h,cruz>1?6:4,3,true).translate(0,h/2,0),p=c.attributes.position,ax=rnd(-.3,.3),az=rnd(-.22,.22),bx=rnd(-.09,.09);
        for(let i=0;i<p.count;i++){const f=p.getY(i)/h;p.setX(i,p.getX(i)+x+ax*f+bx*Math.sin(f*5));p.setZ(i,p.getZ(i)+z+az*f*f);}cs.push(c);}
      seed=keep;return [g,mergeGeometries(cs)];
    };
    const mods=[];
    const coreParts=[],posts=[],wire=[];
    for(const path of HEDGE.paths)for(let i=0;i<path.length-1;i++){
      const [ax,az]=path[i],[bx,bz]=path[i+1];const L=Math.hypot(bx-ax,bz-az),dx=(bx-ax)/L,dz=(bz-az)/L;
      const nm=Math.max(1,Math.round(L/MOD)),dir=-Math.atan2(dz,dx),oo=new T.Object3D(),cc=new T.Color();
      for(let k=0;k<nm;k++){const t=(k+.5)/nm*L,x=ax+dx*t,z=az+dz*t,y=groundY(x,z);
        oo.position.set(x,y-.04,z);oo.rotation.set(0,dir+(rng()<.5?Math.PI:0),0);oo.scale.set(L/nm/MOD*1.04,rnd(.9,1.12),rnd(.9,1.1));oo.updateMatrix();
        cc.setHSL(.25+rnd(-.03,.02),rnd(.16,.28),rnd(.34,.45));mods.push({x,z,m:oo.matrix.clone(),c:cc.clone(),v:(rng()*2)|0});
        const g=boxGeo(L/nm+.1,H*.46,W*.1);g.rotateY(dir);g.translate(x,y+H*.6,z);coreParts.push(g);}
      // arame farpado: mourões a cada 2,5 m e 4 fios, por dentro da cerca viva
      for(let t=0;t<=L;t+=2.5){const x=ax+dx*t,z=az+dz*t;posts.push([x,groundY(x,z),z]);}
      for(const hy of [.35,.7,1.05,1.4])wire.push(ax,groundY(ax,az)+hy,az,bx,groundY(bx,bz)+hy,bz);
    }
    const nv=HQ?[[34,14,.5,2],[13,7,.8,1]]:[[16,8,.68,2],[8,5,.95,1]],PC=HQ?42:18;
    const cj=[0,1].map(v=>nv.map((q,w)=>{const [fo,ca]=modulo(700+v,...q),a=new T.InstancedMesh(fo,copaMat,mods.length),b=new T.InstancedMesh(ca,cascaMat,mods.length);
      fo.setAttribute('aFlor',new T.InstancedBufferAttribute(new Float32Array(mods.length),1));a.setColorAt(0,new T.Color());
      for(const m of [a,b]){m.castShadow=m.receiveShadow=true;m.frustumCulled=false;scene.add(m);}return [a,b];}));
    cercaPerto=(px,pz)=>{const n=[[0,0],[0,0]];
      for(const t of mods){const w=Math.hypot(t.x-px,t.z-pz)<PC?0:1,i=n[t.v][w]++,[a,b]=cj[t.v][w];a.setMatrixAt(i,t.m);b.setMatrixAt(i,t.m);a.setColorAt(i,t.c);}
      cj.forEach((L,v)=>L.forEach(([a,b],w)=>{a.count=b.count=n[v][w];a.instanceMatrix.needsUpdate=b.instanceMatrix.needsUpdate=a.instanceColor.needsUpdate=true;}));};
    cercaPerto(0,0);
    const core=new T.Mesh(mergeGeometries(coreParts),std(0x1d2c14,{roughness:1}));core.castShadow=core.receiveShadow=true;scene.add(core);
    const pm=new T.InstancedMesh(new T.CylinderGeometry(.06,.07,1.7,6).translate(0,.85,0),M.post,posts.length);
    const o=new T.Object3D();posts.forEach(([x,y,z],i)=>{o.position.set(x,y-.05,z);o.updateMatrix();pm.setMatrixAt(i,o.matrix);});scene.add(pm);
    const wg=new T.BufferGeometry();wg.setAttribute('position',new T.Float32BufferAttribute(wire,3));
    scene.add(new T.LineSegments(wg,new T.LineBasicMaterial({color:0x5b5f60})));
  }

  // ---------- palmeiras (coqueiros e palmeiras-areca) ----------
  {
    const frondTex=tex('palma.webp');frondTex.wrapS=frondTex.wrapT=T.ClampToEdgeWrapping;
    const frondGeo=(()=>{
      const P=[],U=[],N=[],segs=12,L=3.6,Wd=1.05;
      const f=t=>V(t*L,.55*t*L*(1-t)-.55*t*t*L*.55,0);
      for(let i=0;i<segs;i++){
        const t0=i/segs,t1=(i+1)/segs,a=f(t0),b=f(t1);
        for(const sd of [-1,1]){
          // folíolos caem em "V" a partir da ráquis
          const ea=a.clone().add(V(0,-.22*Wd,sd*Wd/2)),eb=b.clone().add(V(0,-.22*Wd,sd*Wd/2));
          const va=sd<0?0:1;
          const quad=[[a,t0,.5],[b,t1,.5],[eb,t1,va],[a,t0,.5],[eb,t1,va],[ea,t0,va]];
          for(const [v,u,vv] of quad){P.push(v.x,v.y,v.z);U.push(u,vv);N.push(0,1,0);}
        }
      }
      const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));
      g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));
      const cc=[];for(let i=0;i<P.length/3;i++)cc.push(1,1,1);g.setAttribute('color',new T.Float32BufferAttribute(cc,3));
      return g;})();
    const frondMat=foliageMat(0xffffff);frondMat.map=frondTex;frondMat.alphaTest=.2;frondMat.color=new T.Color(1.5,1.5,1.25);
    frondMat.customProgramCacheKey=()=>'frond';
    const per=16,PALMS_=PALMS.filter(([x,z])=>!naArea(x,z)); // os da área realista vêm do Blender
    const fronds=new T.InstancedMesh(frondGeo,frondMat,PALMS_.length*per);
    const ringTex=canvasTex(64,256,(g,w,h)=>{g.fillStyle='#8f8068';g.fillRect(0,0,w,h);
      for(let y=0;y<h;y+=9){g.fillStyle='rgba(60,50,38,.55)';g.fillRect(0,y,w,2);g.fillStyle='rgba(190,175,150,.25)';g.fillRect(0,y+3,w,2);}});
    ringTex.repeat.set(1,3);
    const ptrunk=new T.InstancedMesh(new T.CylinderGeometry(.15,.22,1,9,1,true).translate(0,.5,0),std(0xffffff,{map:ringTex,roughness:.95}),PALMS_.length);
    const o=new T.Object3D(),c=new T.Color();let fi=0;
    PALMS_.forEach(([x,z],i)=>{const y=groundY(x,z),h=rnd(6.5,9.5);
      o.position.set(x,y,z);o.rotation.set(rnd(-.07,.07),0,rnd(-.07,.07));o.scale.set(1,h,1);o.updateMatrix();ptrunk.setMatrixAt(i,o.matrix);
      const top=V(0,h,0).applyEuler(o.rotation).add(V(x,y,z));
      for(let k=0;k<per;k++){const up=k<4;
        o.position.copy(top);o.rotation.set(0,k/per*Math.PI*2*3.1+rnd(-.2,.2),up?rnd(.7,1.05):rnd(-.05,.45));o.scale.setScalar(up?rnd(.6,.8):rnd(.85,1.15));o.updateMatrix();
        fronds.setMatrixAt(fi,o.matrix);c.setHSL(.22+rnd(-.02,.02),.42,up?.5:.42+rnd(-.05,.05));fronds.setColorAt(fi++,c);}
    });
    fronds.castShadow=ptrunk.castShadow=true;fronds.receiveShadow=true;scene.add(fronds,ptrunk);
  }

  // ---------- humanização: carros, pessoas, cães e galinhas ----------
  // modelos em modelo/vida: pessoas e bichos da Microsoft Rocketbox (MIT), carros CC-BY; créditos em modelo/CREDITOS.md
  const vidaGL=new GLTFLoader();vidaGL.setMeshoptDecoder(MeshoptDecoder);
  const vida=(n,f)=>vidaGL.load('modelo/vida/'+n+'.glb',g=>{f(g);renderer.shadowMap.needsUpdate=true;refresh();},undefined,e=>console.warn('modelo',n,e));
  for(const car of CARS)vida('carro_'+car.modelo,g=>{
    const [x,z]=car.c,a=car.rot*DEG,c=g.scene;
    c.traverse(o=>{if(!o.isMesh)return;const vidro=o.material.transparent;o.castShadow=!vidro||car.modelo==='fusca';o.receiveShadow=true;
      if(vidro){o.renderOrder=2;if(car.modelo==='fusca'){o.material.depthWrite=true;o.material.alphaTest=.04;}} // depois do terreno; no Fusca pneu e vidro dividem o material
      o.material.envMapIntensity=vidro?1.5:1.1;
      for(const k of ['map','normalMap'])if(o.material[k])o.material[k].anisotropy=8;});
    // acompanha a inclinação do terreno entre os eixos e entre as rodas
    c.position.set(x,groundY(x,z),z);
    noPiso(()=>{const e=1.3,l=.75,cx=Math.cos(a),sx=-Math.sin(a),h=(u,w)=>piso(x+cx*u-sx*w,z+sx*u+cx*w);
      const fd=h(e,l),fe=h(e,-l),td=h(-e,l),te=h(-e,-l),f=(fd+fe)/2,t=(td+te)/2,d=(fd+td)/2,q=(fe+te)/2;
      c.rotation.order='YZX';c.rotation.set(clamp(Math.atan2(q-d,2*l),-.12,.12),a,clamp(Math.atan2(f-t,2*e),-.12,.12));
      c.position.y=Math.max((f+t)/2,Math.max(fd,fe,td,te)-.1);renderer.shadowMap.needsUpdate=true;refresh();});
    scene.add(c);});
  const mixers=[];
  PEOPLE.forEach(([x,z,nome,rot],i)=>vida(nome,g=>{
    const p=g.scene;p.position.set(x,groundY(x,z),z);noPiso(()=>{p.position.y=piso(x,z);renderer.shadowMap.needsUpdate=true;refresh();});
    // quem tem alguém a menos de 1,8 m fica de frente para essa pessoa, conversando
    let par=null,best=1.8;PEOPLE.forEach(([u,w],j)=>{const d=Math.hypot(u-x,w-z);if(j!==i&&d<best){best=d;par=[u,w];}});
    p.rotation.y=par?Math.atan2(par[0]-x,par[1]-z):(rot||0)*DEG;
    p.traverse(o=>{if(!o.isMesh)return;o.castShadow=o.receiveShadow=true;o.frustumCulled=false;
      const m=o.material;if(m.map)m.map.anisotropy=8;if(/opacity/.test(m.name)){m.transparent=false;m.alphaTest=.4;m.side=T.DoubleSide;}});
    if(g.animations[0]){const mx=new T.AnimationMixer(p);mx.clipAction(g.animations[0]).play();mx.setTime(i*1.7%8);mixers.push(mx);}
    scene.add(p);}));
  const critters=[];
  {// galinhas e cachorros: malha real; as patas andam, o corpo balança e a galinha cisca, tudo no shader
   const sombraG=new T.CircleGeometry(1,20).rotateX(-Math.PI/2);
   const sombraM=new T.ShaderMaterial({transparent:true,depthWrite:false,vertexShader:'varying vec2 v;void main(){v=position.xz;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}',
     fragmentShader:'varying vec2 v;void main(){gl_FragColor=vec4(0.,0.,0.,.42*smoothstep(1.,.15,length(v)));}'});
   const bando=(nome,n,ave,mk)=>vida(nome,g=>{
     let src=null;g.scene.updateMatrixWorld(true);g.scene.traverse(o=>{if(o.isMesh&&!src)src=o;});
     // a malha vem quantizada: volta para metros em ponto flutuante antes de instanciar
     const geo=src.geometry.clone(),P=geo.attributes.position,F=new Float32Array(P.count*3),v=new T.Vector3();
     for(let k=0;k<P.count;k++){v.fromBufferAttribute(P,k).applyMatrix4(src.matrixWorld);v.toArray(F,k*3);}
     geo.setAttribute('position',new T.BufferAttribute(F,3));geo.computeBoundingSphere();
     const mov=new T.InstancedBufferAttribute(new Float32Array(n*3),3);mov.setUsage(T.DynamicDrawUsage);geo.setAttribute('aMov',mov);
     const mat=src.material.clone();mat.onBeforeCompile=sh=>{
       sh.vertexShader='attribute vec3 aMov;\n'+sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
         {float h=${ave?'.15':'.3'},k=clamp(1.-transformed.y/h,0.,1.);
          float lado=${ave?'sign(transformed.x)':'sign(transformed.x*transformed.z)'},s=sin(aMov.x+lado*1.5708);
          transformed.z+=s*k*aMov.y*${ave?'.07':'.13'};transformed.y+=max(0.,cos(aMov.x+lado*1.5708))*k*aMov.y*.03;
          ${ave?`float q=smoothstep(.15,.24,transformed.y),an=aMov.z*1.15*q;vec2 r=transformed.zy-vec2(0.,.2);
          transformed.zy=vec2(0.,.2)+vec2(r.x*cos(an)+r.y*sin(an),r.y*cos(an)-r.x*sin(an));`
          :`transformed.x+=smoothstep(.38,.6,transformed.y)*step(transformed.z,-.12)*sin(aMov.z)*.07;`}}`);};
     const m=new T.InstancedMesh(geo,mat,n);m.frustumCulled=false;m.receiveShadow=true;
     const sb=new T.InstancedMesh(sombraG,sombraM,n);sb.frustumCulled=false;
     for(let i=0;i<n;i++)critters.push({m,sb,mov,i,ave,fase:rnd(0,6.28),passo:0,cisca:0,...mk()});
     scene.add(m,sb);animate(0,performance.now());});
   const gal=()=>({x:rnd(81,104),z:rnd(18,41),a:rnd(0,6.28),s:rnd(.25,.5),e:rnd(.88,1.08),box:[80.5,17,105,42]});
   const cao=()=>({x:rnd(58,76),z:rnd(31.5,38),a:rnd(0,6.28),s:rnd(.6,1),e:rnd(.92,1.1),box:[56.5,31,76,38.6]});
   bando('Bird_Chicken_Brown_01',14,true,gal);bando('Bird_Chicken_White_01',10,true,gal);bando('Bird_Rooster_Brown_01',2,true,gal);
   bando('Dog_Beagle_01',3,false,cao);bando('Dog_GermanShepard_01',2,false,cao);}
  const co=new T.Object3D();
  function animate(dt,ts){
    for(const mx of mixers)mx.update(dt);
    const sujos=new Set();
    for(const p of critters){
      if(rng()<.012)p.a+=rnd(-1.6,1.6);
      const anda=Math.sin(ts*.001*p.s*3+p.fase)>(p.ave?.35:.45)?1:0,mv=p.s*dt*anda;
      p.dir=p.dir===undefined?p.a:p.dir+Math.atan2(Math.sin(p.a-p.dir),Math.cos(p.a-p.dir))*Math.min(1,dt*4); // vira aos poucos
      p.x+=Math.sin(p.dir)*mv;p.z+=Math.cos(p.dir)*mv;
      const [a,b,c,d]=p.box;if(p.x<a||p.x>c){p.a=-p.a;p.x=clamp(p.x,a,c);}if(p.z<b||p.z>d){p.a=Math.PI-p.a;p.z=clamp(p.z,b,d);}
      p.passo+=(anda-p.passo)*Math.min(1,dt*6);p.fase2=(p.fase2||0)+dt*p.s*(p.ave?26:11);
      const bica=p.ave&&!anda&&Math.sin(ts*.0011+p.fase*3)>0?Math.max(0,Math.sin(ts*.007+p.fase*5)):0;
      p.cisca+=(bica-p.cisca)*Math.min(1,dt*9);
      p.mov.setXYZ(p.i,p.fase2,p.passo,p.ave?p.cisca:ts*.012+p.fase);
      const y=groundY(p.x,p.z);
      co.position.set(p.x,y,p.z);co.rotation.set(0,p.dir,0);co.scale.setScalar(p.e);co.updateMatrix();p.m.setMatrixAt(p.i,co.matrix);
      co.position.y=y+.025;co.scale.set(p.ave?.15:.2,1,p.ave?.22:.42);co.updateMatrix();p.sb.setMatrixAt(p.i,co.matrix);
      sujos.add(p.m).add(p.sb);p.mov.needsUpdate=true;
    }
    for(const m of sujos)m.instanceMatrix.needsUpdate=true;
    if(windRotor)windRotor.rotation.z+=dt*1.6;
    waves.value=ts*.001;
  }
  animate(0,0);

  light('day');
  renderer.shadowMap.needsUpdate=true;

  // ---------- pós-processamento: oclusão de ambiente (GTAO), antisserrilhado e acabamento de cor ----------
  let composer=null,fxCam=null,fxW=0,fxH=0;
  const grade=new ShaderPass({uniforms:{tDiffuse:{value:null}},
    vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`uniform sampler2D tDiffuse;varying vec2 vUv;
      void main(){vec4 c=texture2D(tDiffuse,vUv);vec3 col=c.rgb;
        float l=dot(col,vec3(.2126,.7152,.0722));col=mix(vec3(l),col,1.07);
        col=mix(col,col*col*(3.-2.*col),.16);
        vec2 d=vUv-.5;col*=1.-dot(d,d)*.5;
        gl_FragColor=vec4(col,c.a);}`});
  function setupComposer(camera){
    const sz=renderer.getSize(new T.Vector2()),pr=renderer.getPixelRatio();
    const rt=new T.WebGLRenderTarget(sz.x*pr,sz.y*pr,{type:T.HalfFloatType,samples:HQ?4:0});
    composer=new EffectComposer(renderer,rt);composer.setSize(sz.x,sz.y);
    composer.addPass(new RenderPass(scene,camera));
    if(HQ){const ao=new GTAOPass(scene,camera,sz.x*pr,sz.y*pr);
      ao.updateGtaoMaterial({radius:1.6,distanceExponent:2,thickness:1.5,scale:1,samples:12,distanceFallOff:1});
      ao.updatePdMaterial({lumaPhi:10,depthPhi:2,normalPhi:3,radius:4,rings:2,samples:12});
      ao.blendIntensity=.7;
      // cartões de folha entram inteiros (sem recorte) no passe de normais e viram quadrados escuros: ficam de fora
      const ov=ao._overrideVisibility;ao._overrideVisibility=function(){ov.call(this);const v=this._visibilityCache;scene.traverse(o=>{if(o.visible&&o.isMesh&&o.material.alphaTest>.1){o.visible=false;v.push(o);}});};composer.addPass(ao);}
    composer.addPass(new OutputPass());composer.addPass(grade);
    fxCam=camera;fxW=sz.x;fxH=sz.y;
  }
  let last=0;
  const fwd=new T.Vector3();
  function render(camera,ts=0){
    const dt=Math.min(.05,Math.max(0,(ts-last)/1000));last=ts;
    {camera.getWorldDirection(fwd);const p=camera.position,gy=groundY(p.x,p.z),h=p.y-gy;
     const t=fwd.y<-.05?Math.min(160,h/-fwd.y):40;const tg=h<9?Math.min(t,HQ?15:9):t;grass.update(p.x+fwd.x*tg,p.z+fwd.z*tg,h);arvoresPerto(p.x,p.z,p.y);areas?.perto(p.x,p.z);sombraEm(p.x+fwd.x*Math.min(t,50),p.z+fwd.z*Math.min(t,50),h);telhasPerto(p.x,p.y,p.z);}
    animate(dt,ts);windU.value=ts/1000;
    if(!composer||fxCam!==camera)setupComposer(camera);
    const sz=renderer.getSize(new T.Vector2());
    if(sz.x!==fxW||sz.y!==fxH){composer.setSize(sz.x,sz.y);fxW=sz.x;fxH=sz.y;}
    composer.render(dt);dirty=false;
  }
  return {renderer,scene,render,refresh,light,setContext,setCutaway,groundY,north:NORTH,solids,isDirty:()=>dirty};
}
