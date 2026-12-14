const V=(x,y,z)=>new T.Vector3(x,y,z);
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const DEG=Math.PI/180;
let seed=20261214;
const rng=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const rnd=(a,b)=>a+(b-a)*rng();

// Relevo: plano inclinado com 5,1 m de desnível do topo (casa 1) ao fundo (portão 2) e ondulação suave.
const [OX,OZ,OW,OD]=siteData.geo.orthoRect;
function slopeY(x,z){return SLOPE.top+(SLOPE.bottom-SLOPE.top)*(z-LOT.z0)/(LOT.z1-LOT.z0);}
function groundY(x,z){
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
  renderer.toneMappingExposure=1.05;
  renderer.domElement.tabIndex=0;
  renderer.domElement.setAttribute('aria-label','Maquete 3D da Chácara Fênix. Arraste para girar, use a roda para aproximar e segure a roda para mover.');
  host.replaceChildren(renderer.domElement);

  const scene=new T.Scene();
  const skyColor=new T.Color('#c9d4d6');
  scene.background=skyColor.clone();
  scene.fog=new T.Fog(skyColor.clone(),520,1250);

  let dirty=true;const refresh=()=>{dirty=true;};
  const loader=new T.TextureLoader();
  const maxAniso=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
  const tex=(name,repeat=1,srgb=true)=>{
    const t=loader.load(assets[name],()=>{renderer.shadowMap.needsUpdate=true;refresh();});
    t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.setScalar(repeat);
    if(srgb)t.colorSpace=T.SRGBColorSpace;t.anisotropy=maxAniso;return t;
  };
  const canvasTex=(w,h,paint,repeat=1)=>{
    const c=document.createElement('canvas');c.width=w;c.height=h;paint(c.getContext('2d'),w,h);
    const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;
    t.repeat.setScalar(repeat);t.anisotropy=maxAniso;return t;
  };
  new HDRLoader().load(assets['qwantani_afternoon_puresky-hdri.hdr'],hdr=>{
    const pm=new T.PMREMGenerator(renderer);hdr.mapping=T.EquirectangularReflectionMapping;
    scene.environment=pm.fromEquirectangular(hdr).texture;scene.environmentIntensity=.55;pm.dispose();refresh();
  });

  // ---------- luz ----------
  const sun=new T.DirectionalLight('#fff1dc',3.1);
  sun.castShadow=true;
  const shadowSize=renderer.capabilities.maxTextureSize>=8192?4096:2048;
  sun.shadow.mapSize.set(shadowSize,shadowSize);
  Object.assign(sun.shadow.camera,{left:-150,right:150,top:130,bottom:-130,near:10,far:600});
  sun.shadow.bias=-.0004;sun.shadow.normalBias=.06;
  sun.target.position.set(3,2,-1);
  const hemi=new T.HemisphereLight('#dfe9f2','#6f6a52',1.05);
  scene.add(sun,sun.target,hemi);
  function light(mode){
    const golden=mode==='gold';
    const dir=bearingDir(golden?262:75).multiplyScalar(golden?190:110);
    dir.y=golden?82:235;
    sun.position.copy(sun.target.position).add(dir);
    sun.color.set(golden?'#ffc98f':'#fff3e2');sun.intensity=golden?2.7:3.2;
    hemi.intensity=golden?.8:1.05;hemi.color.set(golden?'#ffd9b6':'#dfe9f2');
    const sky=golden?'#e2c9a8':'#c9d4d6';scene.background.set(sky);scene.fog.color.set(sky);
    renderer.toneMappingExposure=golden?1.0:1.05;
    renderer.shadowMap.needsUpdate=true;refresh();
  }

  // ---------- materiais ----------
  const std=(color,props={})=>new T.MeshStandardMaterial({color,roughness:.88,...props});
  const corrugated=(base,stripe,rust=0)=>canvasTex(256,256,(g,w,h)=>{
    g.fillStyle=base;g.fillRect(0,0,w,h);
    for(let x=0;x<w;x+=8){const grd=g.createLinearGradient(x,0,x+8,0);grd.addColorStop(0,stripe);grd.addColorStop(.5,'rgba(255,255,255,.18)');grd.addColorStop(1,stripe);g.fillStyle=grd;g.fillRect(x,0,8,h);}
    for(let i=0;i<rust*90;i++){g.fillStyle=`rgba(${110+rnd(0,60)|0},${45+rnd(0,25)|0},25,${rnd(.08,.35)})`;g.fillRect(rnd(0,w),rnd(0,h),rnd(2,14),rnd(10,70));}
  });
  const roofTiles=tex('roof_tiles-Diffuse.jpg',1);
  const planks=tex('brown_planks_03-Diffuse.jpg',1);
  const concreteMap=tex('concrete_layers_02-Diffuse.jpg',1);
  const M={
    tile:std(0xd98a62,{map:roofTiles,roughness:.8}),
    fadedtile:std(0xe7ddd4,{map:roofTiles,roughness:.85}),
    rust:std(0xffffff,{map:corrugated('#6a3f33','#563026',1.4),roughness:.72,metalness:.2}),
    fibro:std(0xffffff,{map:corrugated('#7f7e78','#6c6c67',.3),roughness:.9}),
    bluemetal:std(0xffffff,{map:corrugated('#7f9fb6','#6b8aa1'),roughness:.55,metalness:.35}),
    metallight:std(0xffffff,{map:corrugated('#d6d6d0','#c3c3bc'),roughness:.5,metalness:.3}),
    tarp:std(0x3d8bd0,{roughness:.6}),
    wood:std(0x9c7a56,{map:planks,roughness:.85}),
    shade:std(0x24282a,{roughness:.95,side:T.DoubleSide}),
    woodwall:std(0x6e4b37),brick:std(0xb5683f),beige:std(0xdccfb4),white:std(0xebe8df),
    mint:std(0xcadfca),olive:std(0x8e9468),plank:std(0x8b6a49,{map:planks}),
    plinth:std(0xb7ae9e,{map:concreteMap}),
    paving:std(0xcdbda3,{roughness:.95}),
    deck:std(0xeedcc0,{roughness:.9}),
    glass:std(0x27343a,{roughness:.15,metalness:.4}),
    frame:std(0xf2efe8),door:std(0x5a3a26,{map:planks}),
    post:std(0x5c4330,{map:planks}),
    iron:std(0x2c2f30,{roughness:.5,metalness:.6}),
    green:std(0x2f6b3d,{roughness:.5,metalness:.4}),
    concrete:std(0xcfcbc2,{map:concreteMap}),
    brickChimney:std(0xa45a3a),
    tank:std(0xeef0ee,{roughness:.5}),
    tankBlue:std(0x2f6fb5,{roughness:.45}),
    poolTile:std(0x67cfe2,{roughness:.35}),
    water:new T.MeshPhysicalMaterial({color:0x3fc3df,roughness:.05,metalness:0,transparent:true,opacity:.82,clearcoat:1}),
    greenhouse:std(0xe6e9e0,{transparent:true,opacity:.5,roughness:.6,side:T.DoubleSide,depthWrite:false}),
    rib:std(0xdedfda,{metalness:.5,roughness:.4}),
    bench:std(0x8a6e4e,{map:planks}),
    leafBench:std(0x5f9a45),
    lattice:std(0x8f9496,{metalness:.7,roughness:.45}),
  };
  for(const m of [M.tile,M.fadedtile])m.map.repeat.set(.42,.42);
  
  const mesh=(geo,mat,parent=scene,cast=true)=>{const m=new T.Mesh(geo,mat);m.castShadow=cast;m.receiveShadow=true;parent.add(m);return m;};
  const box=(w,h,d,mat,x,y,z,parent=scene,cast=true)=>{const m=mesh(new T.BoxGeometry(w,h,d),mat,parent,cast);m.position.set(x,y,z);return m;};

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
  const orthoTex=tex('ortho.jpg');orthoTex.wrapS=orthoTex.wrapT=T.ClampToEdgeWrapping;orthoTex.anisotropy=renderer.capabilities.getMaxAnisotropy();
  const orthoMat=std(0x7d7d7d,{map:orthoTex,roughness:1,vertexColors:true,transparent:true,envMapIntensity:.4});
  const ortho=mesh(terrainGrid(OX,OZ,OW,OD,320,180,null,22),orthoMat,scene,false);
  ortho.renderOrder=1;
  const H=siteData.geo.contextHalf;
  const satTex=tex('context.jpg');satTex.wrapS=satTex.wrapT=T.ClampToEdgeWrapping;
  const contextMat=std(0x8a8a8a,{map:satTex,roughness:1,polygonOffset:true,polygonOffsetFactor:2,polygonOffsetUnits:2});
  const context=mesh(terrainGrid(-H,-H,2*H,2*H,48,48,-.15,0),contextMat,scene,false);
  const plainBase=new T.Color('#c8c2a6');
  function setContext(on){contextMat.map=on?satTex:null;contextMat.color.set(on?0x8a8a8a:plainBase);contextMat.needsUpdate=true;refresh();}

  // ---------- construções ----------
  function roofGeometry(type,w,d,axis,pitch,mat){
    // footprint centrado; retorna geometria (uv em metros) e altura do cume
    const P=[],U=[];
    const quad=(a,b,c,e,ua,ub,uc,ue)=>{P.push(...a,...b,...c,...a,...c,...e);U.push(...ua,...ub,...uc,...ua,...uc,...ue);};
    const tri=(a,b,c,ua,ub,uc)=>{P.push(...a,...b,...c);U.push(...ua,...ub,...uc);};
    const swap=axis==='z';
    const L=swap?d:w,S=swap?w:d;   // L ao longo do cume, S através
    const hw=L/2,hd=S/2;let rise;
    const pt=(a,y,c)=>swap?[c,y,a]:[a,y,c];
    if(type==='shed'){
      rise=S*pitch;
      quad(pt(-hw,rise,-hd),pt(-hw,0,hd),pt(hw,0,hd),pt(hw,rise,-hd),[0,0],[0,S],[L,S],[L,0]);
    }else if(type==='gable'){
      rise=hd*pitch;const sl=Math.hypot(hd,rise);
      quad(pt(-hw,rise,0),pt(-hw,0,hd),pt(hw,0,hd),pt(hw,rise,0),[0,0],[0,sl],[L,sl],[L,0]);
      quad(pt(hw,rise,0),pt(hw,0,-hd),pt(-hw,0,-hd),pt(-hw,rise,0),[0,0],[0,sl],[L,sl],[L,0]);
    }else{ // hip
      rise=hd*pitch;const r=Math.max(0,hw-hd),sl=Math.hypot(hd,rise);
      quad(pt(-r,rise,0),pt(-hw,0,hd),pt(hw,0,hd),pt(r,rise,0),[hw-r,0],[0,sl],[L,sl],[hw+r,0]);
      quad(pt(r,rise,0),pt(hw,0,-hd),pt(-hw,0,-hd),pt(-r,rise,0),[hw-r,0],[0,sl],[L,sl],[hw+r,0]);
      tri(pt(hw,0,hd),pt(hw,0,-hd),pt(r,rise,0),[0,sl],[S,sl],[hd,0]);
      tri(pt(-hw,0,-hd),pt(-hw,0,hd),pt(-r,rise,0),[0,sl],[S,sl],[hd,0]);
    }
    const g=new T.BufferGeometry();
    // corrige o sentido das faces para a normal apontar para cima
    for(let i=0;i<P.length;i+=9){
      const a=V(P[i],P[i+1],P[i+2]),b=V(P[i+3],P[i+4],P[i+5]),c=V(P[i+6],P[i+7],P[i+8]);
      if(b.clone().sub(a).cross(c.clone().sub(a)).y<0){for(let k=0;k<3;k++){const t=P[i+3+k];P[i+3+k]=P[i+6+k];P[i+6+k]=t;}
        const j=i/9*6;for(let k=0;k<2;k++){const t=U[j+2+k];U[j+2+k]=U[j+4+k];U[j+4+k]=t;}}
    }
    g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));
    g.computeVertexNormals();
    return {geo:g,rise,L,S,swap};
  }
  function gableEnds(w,d,axis,rise,wallMat,group,y){
    const swap=axis==='z',L=swap?d:w,S=swap?w:d;
    const shape=new T.Shape([new T.Vector2(-S/2,0),new T.Vector2(S/2,0),new T.Vector2(0,rise)]);
    for(const s of [-1,1]){
      const m=mesh(new T.ShapeGeometry(shape),wallMat,group);m.material=wallMat;m.material.side=T.DoubleSide;
      m.position.y=y;
      if(swap){m.position.z=s*L/2;}else{m.rotation.y=Math.PI/2;m.position.x=s*L/2;}
    }
  }
  function openings(group,w,d,h,count,doorCount=1){
    // janelas e portas nas duas fachadas mais longas
    const long=w>=d,len=long?w:d,depth=long?d:w;
    const n=Math.max(1,count??Math.floor(len/3.4));
    let doors=doorCount;
    for(const side of [1,-1]){
      for(let i=0;i<n;i++){
        const t=-len/2+len*(i+.5)/n;const isDoor=side===1&&doors>0&&(i%Math.ceil(n/Math.max(1,doorCount))===0);
        if(isDoor)doors--;
        const ww=isDoor?.95:1.25,hh=isDoor?2.1:1.05,yy=isDoor?1.05:1.55;
        const geo=new T.BoxGeometry(long?ww:.06,hh,long?.06:ww);
        const m=mesh(geo,isDoor?M.door:M.glass,group,false);
        const off=depth/2+.02;
        if(long)m.position.set(t,yy,side*off);else m.position.set(side*off,yy,t);
        const fr=mesh(new T.BoxGeometry(long?ww+.14:.04,hh+.14,long?.04:ww+.14),M.frame,group,false);
        fr.position.copy(m.position);if(long)fr.position.z-=side*.015;else fr.position.x-=side*.015;
      }
    }
  }
  function building(s){
    const {cx,cz,w,d,rot}=rectOf(s);
    const g=new T.Group();g.position.set(cx,groundY(cx,cz),cz);g.rotation.y=rot*DEG;scene.add(g);
    const ov=s.open?.15:.45,ww=w-2*ov,dd=d-2*ov;
    box(w-.1,.9,d-.1,M.plinth,0,-.3,0,g);
    if(!s.open){
      const wallMat=M[s.wall]||M.white;
      box(ww,s.h,dd,wallMat,0,s.h/2+.15,0,g);
      if(!s.id.startsWith('casinhola')&&!s.id.includes('tools')&&!s.id.includes('coop'))openings(g,ww,dd,s.h,null,s.doors||1);
      else openings(g,ww,dd,s.h,1,1);
    }else{
      for(const [px,pz] of [[-1,-1],[1,-1],[-1,1],[1,1]])box(.14,s.h,.14,M.post,px*(w/2-.3),s.h/2+.15,pz*(d/2-.3),g);
    }
    const roof=roofGeometry(s.roof,w,d,s.axis||(w>=d?'x':'z'),s.pitch,M[s.roofMat]);
    const rm=mesh(roof.geo,M[s.roofMat],g);rm.position.y=s.h+.15;rm.material.side=T.DoubleSide;
    if(s.roof==='gable'&&!s.open)gableEnds(ww,dd,s.axis||(w>=d?'x':'z'),roof.rise,M[s.wall]||M.white,g,s.h+.15);
    if(s.roof==='gable'&&s.patches){
      for(const p of s.patches){
        const hd=roof.S/2,rise=roof.rise,sides=p.side?[p.side]:[1,-1];
        for(const sd of sides){
          const P=[];const a0=p.from,a1=p.to;
          const q=(a,c)=>{const y=rise*(1-Math.abs(c)/hd)+.05;return roof.swap?[c,y,a]:[a,y,c];};
          const c0=sd*(p.c0??.05),c1=sd*(p.c1??(hd-.15));
          P.push(...q(a0,c0),...q(a0,c1),...q(a1,c1),...q(a0,c0),...q(a1,c1),...q(a1,c0));
          const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(P,3));geo.computeVertexNormals();
          const pm=mesh(geo,M[p.mat],g,false);pm.position.y=s.h+.15;pm.material.side=T.DoubleSide;
        }
      }
    }
    return g;
  }
  HOUSES.forEach(building);

  // tanque azul sobre a lavanderia entre as casas 3 e 4
  {const y=groundY(14.5,-24.45)+3.6;const t=mesh(new T.CylinderGeometry(.85,.75,1.15,20),M.tankBlue);t.position.set(14.5,y+.5,-24.45);
   box(2.2,.15,2.2,M.concrete,14.5,y-.1,-24.45);}
  // varandas das casas 3 e 4 e da casa 2 (pilares)
  for(const [x,z] of [[9.0,-25.5],[9.0,-19],[9.0,-12.5],[16,-14.8],[22,-14.8],[28.5,-14.8]])box(.16,2.7,.16,M.post,x,groundY(x,z)+1.35,z);

  // garagem da casa 1 e sombrite da casa 2
  for(const c of CARPORTS){
    const {cx,cz,w,d,rot}=rectOf(c);const g=new T.Group();g.position.set(cx,groundY(cx,cz),cz);g.rotation.y=rot*DEG;scene.add(g);
    for(const [px,pz] of [[-1,-1],[1,-1],[-1,1],[1,1],[0,-1],[0,1]])box(.14,c.h,.14,M.iron,px*(w/2-.25),c.h/2,pz*(d/2-.25),g);
    const r=roofGeometry('shed',w,d,'x',.06,M[c.mat]);const m=mesh(r.geo,M[c.mat],g);m.position.y=c.h;m.material.side=T.DoubleSide;
  }

  // pisos externos (pedra, concreto)
  for(const [x0,z0,x1,z1] of PAVED){const cx=(x0+x1)/2,cz=(z0+z1)/2;const p=box(x1-x0,.5,z1-z0,M.paving,cx,groundY(cx,cz)-.12,cz,scene,false);p.receiveShadow=true;}

  // ---------- piscina da casa 1 ----------
  {
    const [wx0,wz0,wx1,wz1]=POOL.water;const y0=groundY(-53,-41)+.08;
    const shape=new T.Shape(POOL.deck.map(([x,z])=>new T.Vector2(x,-z)));
    const hole=new T.Path([[wx0,wz0],[wx1,wz0],[wx1,wz1],[wx0,wz1]].map(([x,z])=>new T.Vector2(x,-z)));shape.holes.push(hole);
    const dg=new T.ExtrudeGeometry(shape,{depth:.35,bevelEnabled:false});dg.rotateX(-Math.PI/2);
    const deck=mesh(dg,M.deck,scene,false);deck.position.y=y0-.25;
    const pw=wx1-wx0,pd=wz1-wz0,pcx=(wx0+wx1)/2,pcz=(wz0+wz1)/2;
    const basin=mesh(new T.BoxGeometry(pw,1.4,pd),[M.poolTile,M.poolTile,M.poolTile,M.poolTile,M.poolTile,M.poolTile].map(m=>{const c=m.clone();c.side=T.BackSide;return c;}),scene,false);
    basin.position.set(pcx,y0-.6,pcz);
    const water=mesh(new T.PlaneGeometry(pw,pd),M.water,scene,false);water.rotation.x=-Math.PI/2;water.position.set(pcx,y0-.05,pcz);
    // espreguiçadeiras
    for(const dz of [-.8,.8]){const c=box(.7,.25,1.9,M.frame,-49.6,y0+.3,-39.9+dz*1.1);c.rotation.y=Math.PI/2;}
    // canteiro com mureta branca e flores
    const [fx0,fz0,fx1,fz1]=FLOWERBED;const fcx=(fx0+fx1)/2,fcz=(fz0+fz1)/2;
    box(fx1-fx0,.45,.12,M.frame,fcx,groundY(fcx,fz0)+.22,fz0);box(fx1-fx0,.45,.12,M.frame,fcx,groundY(fcx,fz1)+.22,fz1);
    const flowers=new T.InstancedMesh(new T.IcosahedronGeometry(.22,0),std(0xffffff),120);
    const fc=[0xc73b7a,0xe8a3c5,0xf2e2ef,0x9b2f5e,0xff8c5a].map(c=>new T.Color(c));const o=new T.Object3D();
    for(let i=0;i<120;i++){const x=rnd(fx0+.3,fx1-.3),z=rnd(fz0+.3,fz1-.3);o.position.set(x,groundY(x,z)+.35,z);o.scale.setScalar(rnd(.6,1.3));o.updateMatrix();flowers.setMatrixAt(i,o.matrix);flowers.setColorAt(i,fc[i%5]);}
    scene.add(flowers);
  }

  // ---------- horta hidropônica (estufa em túnel) ----------
  {
    const [x0,z0,x1,z1]=GREENHOUSE.r;const w=x1-x0,d=z1-z0,cx=(x0+x1)/2,cz=(z0+z1)/2,y=groundY(cx,cz);
    const g=new T.Group();g.position.set(cx,y,cz);scene.add(g);
    const r=d/2-.2,sy=GREENHOUSE.h/r;
    const shell=mesh(new T.CylinderGeometry(r,r,w-.4,28,1,true,0,Math.PI),M.greenhouse,g,false);shell.rotation.z=Math.PI/2;shell.scale.set(sy,1,1);
    shell.renderOrder=3;
    for(let i=0;i<=10;i++){const rib=mesh(new T.TorusGeometry(r,.05,4,20,Math.PI),M.rib,g);rib.rotation.y=Math.PI/2;rib.scale.set(1,sy,1);rib.position.x=-w/2+.2+(w-.4)*i/10;}
    for(const zz of [-2.3,0,2.3]){box(w-2,.75,.9,M.bench,0,.45,zz,g);box(w-2.2,.12,.7,M.leafBench,0,.88,zz,g,false);}
  }

  // ---------- pergolado ----------
  {
    const [x0,z0,x1,z1]=PERGOLA.r;const cx=(x0+x1)/2,cz=(z0+z1)/2,y=groundY(cx,cz),hh=PERGOLA.h;
    for(const px of [x0+.3,cx,x1-.3])for(const pz of [z0+.3,z1-.3])box(.2,hh,.2,M.post,px,y+hh/2,pz);
    for(const pz of [z0+.3,z1-.3])box(x1-x0,.22,.14,M.post,cx,y+hh,pz);
    for(let x=x0+.2;x<x1;x+=.55)box(.08,.16,z1-z0+.5,M.post,x,y+hh+.18,cz);
  }

  // ---------- caixa-d’água ----------
  {const [x,z]=WATER_TOWER.c,y=groundY(x,z);
   mesh(new T.CylinderGeometry(WATER_TOWER.radius,WATER_TOWER.radius,WATER_TOWER.h,28),M.tank).position.set(x,y+WATER_TOWER.h/2,z);
   mesh(new T.ConeGeometry(WATER_TOWER.radius+.05,.6,28),M.tank).position.set(x,y+WATER_TOWER.h+.3,z);}

  // ---------- cata-vento ----------
  let windRotor;
  {const [x,z]=WINDMILL.c,y=groundY(x,z),hh=WINDMILL.h;const g=new T.Group();g.position.set(x,y,z);scene.add(g);
   const base=1.7,top=.25;
   for(const [sx,sz] of [[-1,-1],[1,-1],[1,1],[-1,1]]){const a=V(sx*base,0,sz*base),b=V(sx*top,hh,sz*top);
     const leg=mesh(new T.CylinderGeometry(.05,.07,a.distanceTo(b),5),M.lattice,g);leg.position.copy(a).add(b).multiplyScalar(.5);leg.quaternion.setFromUnitVectors(V(0,1,0),b.clone().sub(a).normalize());}
   for(let k=1;k<6;k++){const t=k/6,s=base+(top-base)*t;for(const ang of [0,1,2,3]){const bar=mesh(new T.BoxGeometry(2*s,.05,.05),M.lattice,g,false);bar.position.set(0,hh*t,0);bar.rotation.y=ang*Math.PI/2;bar.translateZ(s);}}
   windRotor=new T.Group();windRotor.position.set(0,hh+.2,.45);g.add(windRotor);
   for(let i=0;i<14;i++){const b=mesh(new T.BoxGeometry(.32,1.45,.03),M.lattice,windRotor);b.position.set(Math.sin(i/14*2*Math.PI)*.95,Math.cos(i/14*2*Math.PI)*.95,0);b.rotation.z=-i/14*2*Math.PI;b.rotation.y=.35;}
   box(.12,.12,2.2,M.lattice,0,hh+.2,-.7,g);box(.05,1,1.1,M.lattice,0,hh+.3,-1.8,g);
   g.rotation.y=bearingDir(110).x>0?.6:-.6;}

  // ---------- churrasqueira ----------
  {const [x0,z0,x1,z1]=BBQ.r;const cx=(x0+x1)/2,cz=(z0+z1)/2,y=groundY(cx,cz);const w=x1-x0,d=z1-z0;
   box(w,.25,d,M.concrete,cx,y,cz);
   box(w-.3,1.1,.15,M.concrete,cx,y+.55,z0+.15);box(.15,1.1,d-.3,M.concrete,x0+.15,y+.55,cz);
   box(2.6,1.0,.9,M.concrete,cx,y+.5,z0+.7);
   for(const [px,pz] of [[x0+.2,z0+.2],[x1-.2,z0+.2],[x0+.2,z1-.2],[x1-.2,z1-.2]])box(.16,2.5,.16,M.post,px,y+1.25,pz);
   const r=roofGeometry('gable',w,d,'x',.5,M.tile);const rm=mesh(r.geo,M.tile);rm.position.set(cx,y+2.5,cz);rm.material.side=T.DoubleSide;
   const [sx0,sz0,sx1,sz1]=BBQ.shade;const scx=(sx0+sx1)/2,scz=(sz0+sz1)/2;
   for(const [px,pz] of [[sx0+.2,sz1-.2],[sx1-.2,sz1-.2]])box(.12,2.3,.12,M.iron,px,y+1.15,pz);
   const sh=box(sx1-sx0,.04,sz1-sz0,M.shade,scx,y+2.3,scz);sh.rotation.x=-.06;
   const [chx,chz]=BBQ.chimney;box(.7,4.3,.7,M.brickChimney,chx,y+2.15,chz);}

  // ---------- muros, cercas, canil, galinheiro ----------
  function wallLine(points,hh,th,mat,closed=false){
    const pts=closed?[...points,points[0]]:points;
    for(let i=0;i<pts.length-1;i++){const [ax,az]=pts[i],[bx,bz]=pts[i+1];const L=Math.hypot(bx-ax,bz-az),cx=(ax+bx)/2,cz=(az+bz)/2;
      const m=box(L,hh,th,mat,cx,groundY(cx,cz)+hh/2-.05,cz);m.rotation.y=-Math.atan2(bz-az,bx-ax);}
  }
  wallLine(GARDEN_WALL,1.55,.16,M.concrete);
  const meshTex=canvasTex(64,64,(g,w,h)=>{g.clearRect(0,0,w,h);g.strokeStyle='rgba(210,214,210,.95)';g.lineWidth=2.2;
    for(let i=-w;i<w*2;i+=16){g.beginPath();g.moveTo(i,0);g.lineTo(i+h,h);g.stroke();g.beginPath();g.moveTo(i,h);g.lineTo(i+h,0);g.stroke();}});
  const meshMat=new T.MeshStandardMaterial({map:meshTex,transparent:true,alphaTest:.25,side:T.DoubleSide,roughness:.6,metalness:.4});
  function fence(points,hh=1.8){
    for(let i=0;i<points.length-1;i++){const [ax,az]=points[i],[bx,bz]=points[i+1];const L=Math.hypot(bx-ax,bz-az);
      const n=Math.max(1,Math.round(L/2.6));
      for(let k=0;k<=n;k++){const x=ax+(bx-ax)*k/n,z=az+(bz-az)*k/n;box(.12,hh+.1,.12,M.post,x,groundY(x,z)+hh/2,z);}
      const cx=(ax+bx)/2,cz=(az+bz)/2;const pl=new T.PlaneGeometry(L,hh);
      const mm=meshMat.clone();mm.map=meshTex.clone();mm.map.needsUpdate=true;mm.map.repeat.set(L/1.1,hh/1.1);
      const m=mesh(pl,mm,scene,false);m.position.set(cx,groundY(cx,cz)+hh/2,cz);m.rotation.y=-Math.atan2(bz-az,bx-ax);
    }
  }
  fence(FENCE_S6);fence(FENCE_S7,2.0);
  // canil: 6 baias, três de cada lado, de frente umas para as outras
  {const [x0,z0,x1,z1]=KENNEL.r;const cx=(x0+x1)/2,cz=(z0+z1)/2,y=groundY(cx,cz),w=x1-x0,rowD=3.5,n=KENNEL.cells;
   box(w,.25,z1-z0,M.concrete,cx,y,cz);
   for(const side of [-1,1]){
     const back=side<0?z0+.1:z1-.1,front=side<0?z0+rowD:z1-rowD,rc=(back+front)/2;
     box(w,1.9,.15,M.white,cx,y+.95,back);
     for(let k=0;k<=n;k++){const x=x0+w*k/n;box(.15,1.9,rowD,M.white,clamp(x,x0+.08,x1-.08),y+.95,rc);}
     const fr=mesh(new T.PlaneGeometry(w,1.6),meshMat,scene,false);fr.position.set(cx,y+.95,front);
     const roof=mesh(new T.BoxGeometry(w+.3,.08,rowD+.5),M.tile);roof.position.set(cx,y+2.15,rc);roof.rotation.x=side*.16;
     roof.material=M.tile.clone();roof.material.map=M.tile.map.clone();roof.material.map.needsUpdate=true;roof.material.map.repeat.set(1.4,.6);
   }}

  // ---------- portões ----------
  {const [gx,gz]=GATE1.c,y=groundY(gx,gz),hw=GATE1.width/2;
   for(const s of [-1,1])box(.28,3.1,.28,M.post,gx,y+1.55,gz+s*hw);
   const r=roofGeometry('gable',2.2,GATE1.width+1.2,'z',.55,M.tile);const rm=mesh(r.geo,M.tile);rm.position.set(gx,y+3.1,gz);rm.material.side=T.DoubleSide;
   for(let i=0;i<=26;i++){const zz=gz-hw+.2+i*(GATE1.width-.4)/26;box(.04,1.9,.04,M.iron,gx+.05,y+1.05,zz);}
   box(.08,.1,GATE1.width-.3,M.iron,gx+.05,y+2.0,gz);box(.08,.1,GATE1.width-.3,M.iron,gx+.05,y+.2,gz);
   // cerca de madeira e placa
   for(const [za,zb] of [[-24,gz-hw],[gz+hw,12]]){
     const L=zb-za,n=Math.round(L/2.4);
     for(let k=0;k<=n;k++){const z=za+L*k/n;box(.16,1.5,.16,M.post,gx,groundY(gx,z)+.75,z);}
     for(const hy of [.45,.8,1.15])box(.06,.14,L,M.post,gx-.06,groundY(gx,(za+zb)/2)+hy,(za+zb)/2);}
   const sign=canvasTex(512,256,(g,w,h)=>{g.fillStyle='#f3f1ea';g.fillRect(0,0,w,h);g.strokeStyle='#59605a';g.lineWidth=10;g.strokeRect(6,6,w-12,h-12);
     g.fillStyle='#4c5a51';g.textAlign='center';g.font='italic 600 62px Georgia';g.fillText('Chácara',w/2,96);g.font='800 92px Arial';g.fillStyle='#9a4b2f';g.fillText('FÊNIX',w/2,200);});
   const sm=new T.MeshStandardMaterial({map:sign,roughness:.7});
   const sp=mesh(new T.PlaneGeometry(1.4,.7),sm);sp.position.set(gx+2.3,y+1.15,gz+hw+1.2);sp.rotation.y=-Math.PI/2;
   box(.05,1.1,.05,M.iron,gx+2.33,y+.55,gz+hw+.6);box(.05,1.1,.05,M.iron,gx+2.33,y+.55,gz+hw+1.8);}
  {const [gx,gz]=GATE2.c,y=groundY(gx,gz),hw=GATE2.width/2,hh=GATE2.height;
   for(const s of [-1,1])box(.35,hh+.2,.35,M.concrete,gx+s*(hw+.2),y+hh/2,gz);
   for(let i=0;i<=30;i++){const xx=gx-hw+i*GATE2.width/30;box(.05,hh-.3,.05,M.green,xx,y+hh/2,gz);}
   for(const hy of [.25,hh/2,hh-.25])box(GATE2.width,.12,.08,M.green,gx,y+hy,gz);}

  // ---------- árvores (posições reais das copas detectadas na ortofoto) ----------
  function crownGeo(variant){
    const parts=[];const sd=seed;seed=1000+variant*77;
    const blobs=[[0,-.05,0,.82]];
    for(let i=0;i<6;i++){const a=i/6*Math.PI*2+rnd(-.4,.4),r=rnd(.38,.55);blobs.push([Math.cos(a)*r,rnd(-.2,.25),Math.sin(a)*r,rnd(.42,.58)]);}
    blobs.push([rnd(-.2,.2),.42,rnd(-.2,.2),rnd(.45,.55)]);
    for(const [bx,by,bz,bs] of blobs){
      const g=new T.IcosahedronGeometry(1,2);const p=g.attributes.position;
      const ph=rnd(0,6);
      for(let i=0;i<p.count;i++){const v=V(p.getX(i),p.getY(i),p.getZ(i));const n=1+.09*Math.sin(v.x*2.6+ph)*Math.sin(v.y*2.2+ph*.7)+.06*Math.sin(v.z*3.1+v.x*1.3);
        v.multiplyScalar(n*bs).add(V(bx,by,bz));p.setXYZ(i,v.x,v.y,v.z);}
      g.computeVertexNormals();
      const q=g.toNonIndexed(),pp=q.attributes.position,col=[];const tint=rnd(.86,1.08);
      for(let i=0;i<pp.count;i++){const s=(.58+.42*clamp((pp.getY(i)+.9)/1.6,0,1))*tint;col.push(s,s*rnd(.98,1.03),s);}
      q.setAttribute('color',new T.Float32BufferAttribute(col,3));parts.push(q);
    }
    seed=sd;return mergeGeometries(parts);
  }
  const leafMat=std(0xffffff,{vertexColors:true,roughness:.92});
  const trunkMat=std(0x5d4a3a);
  const trees=siteData.trees;
  const variants=[0,1,2].map(crownGeo);
  const crowns=variants.map(g=>new T.InstancedMesh(g,leafMat,trees.length));
  const counts=[0,0,0];
  const trunks=new T.InstancedMesh(new T.CylinderGeometry(.55,.85,1,6).translate(0,.5,0),trunkMat,trees.length);
  {const o=new T.Object3D(),c=new T.Color();let ti=0;
   for(const [x,z,r,cr,cg,cb] of trees){
     const y=groundY(x,z);const rr=Math.max(1.3,r);
     const h=clamp(rr*1.55+2.6,3.2,17)*rnd(.88,1.14);
     const k=(Math.abs(Math.round(x*7+z*13)))%3;
     o.position.set(x,y+h-rr*.72,z);o.rotation.set(0,rnd(0,6.28),0);o.scale.set(rr,rr*rnd(.7,.88),rr);o.updateMatrix();
     crowns[k].setMatrixAt(counts[k],o.matrix);
     c.setRGB(cr/255,cg/255,cb/255,T.SRGBColorSpace);
     const hsl={};c.getHSL(hsl);c.setHSL(hsl.h+rnd(-.015,.015),clamp(hsl.s*1.25,0,.8),clamp(hsl.l*1.18+.02,.08,.42));
     crowns[k].setColorAt(counts[k]++,c);
     o.position.set(x,y-.1,z);o.rotation.set(0,0,0);const tr=.12+rr*.035;o.scale.set(tr,h-rr*.9,tr);o.updateMatrix();trunks.setMatrixAt(ti++,o.matrix);
   }
   crowns.forEach((m,i)=>{m.count=counts[i];m.castShadow=true;m.receiveShadow=true;m.instanceColor.needsUpdate=true;scene.add(m);});
   trunks.count=ti;trunks.castShadow=true;scene.add(trunks);}

  // palmeiras (coqueiros) da casa 1
  {const frondGeo=(()=>{const P=[],segs=8,L=3.4;for(let i=0;i<segs;i++){const t0=i/segs,t1=(i+1)/segs;
      const f=t=>[t*L,-1.1*t*t*L*.45,0],w=t=>.55*Math.sin(Math.PI*Math.min(1,t*1.15+.05));
      const a=f(t0),b=f(t1),wa=w(t0),wb=w(t1);
      P.push(a[0],a[1],-wa,b[0],b[1],-wb,b[0],b[1],wb,a[0],a[1],-wa,b[0],b[1],wb,a[0],a[1],wa);}
      const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.computeVertexNormals();return g;})();
   const fronds=new T.InstancedMesh(frondGeo,std(0x46682f,{side:T.DoubleSide,roughness:.85}),PALMS.length*13);
   const ptrunk=new T.InstancedMesh(new T.CylinderGeometry(.16,.24,1,7).translate(0,.5,0),std(0x8a7a64),PALMS.length);
   const o=new T.Object3D();let fi=0;
   PALMS.forEach(([x,z],i)=>{const y=groundY(x,z),h=rnd(6.5,9.5);
     o.position.set(x,y,z);o.rotation.set(rnd(-.06,.06),0,rnd(-.06,.06));o.scale.set(1,h,1);o.updateMatrix();ptrunk.setMatrixAt(i,o.matrix);
     const top=V(0,h,0).applyEuler(o.rotation).add(V(x,y,z));
     for(let k=0;k<13;k++){o.position.copy(top);o.rotation.set(0,k/13*Math.PI*2+rnd(-.2,.2),rnd(.15,.55));o.scale.setScalar(rnd(.85,1.15));o.updateMatrix();fronds.setMatrixAt(fi++,o.matrix);}
   });
   fronds.castShadow=ptrunk.castShadow=true;scene.add(fronds,ptrunk);}

  // ---------- humanização: carros, pessoas, cães e galinhas ----------
  for(const car of CARS){const [x,z]=car.c,y=groundY(x,z);const g=new T.Group();g.position.set(x,y,z);g.rotation.y=car.rot*DEG;scene.add(g);
    const paint=std(car.color,{metalness:.55,roughness:.35});
    box(4.4,.75,1.8,paint,0,.65,0,g);box(2.4,.6,1.62,M.glass,-.2,1.3,0,g);box(2.3,.08,1.6,paint,-.2,1.62,0,g);
    for(const [wx,wz] of [[1.4,.85],[1.4,-.85],[-1.4,.85],[-1.4,-.85]]){const wh=mesh(new T.CylinderGeometry(.34,.34,.24,14),M.iron,g);wh.rotation.x=Math.PI/2;wh.position.set(wx,.34,wz);}}
  {const shirts=[0xb84a3a,0x2f5d8a,0xe0b84a,0xf2f0ea,0x497a52,0x8a4a7a];
   PEOPLE.forEach(([x,z],i)=>{const y=groundY(x,z);const g=new T.Group();g.position.set(x,y,z);g.rotation.y=rnd(0,6.28);scene.add(g);
     box(.36,.85,.22,std(0x3a4150),0,.45,0,g);box(.44,.62,.26,std(shirts[i%shirts.length]),0,1.18,0,g);
     mesh(new T.SphereGeometry(.13,10,8),std(0xc89a78),g).position.set(0,1.64,0);});}
  const critters=[];
  {const chickenGeo=new T.SphereGeometry(.2,8,6).scale(1,.85,1.35);const chickens=new T.InstancedMesh(chickenGeo,std(0xffffff),26);
   const cols=[0xf3efe4,0x9a5a2e,0x2d2a28,0xd79a52].map(c=>new T.Color(c));
   for(let i=0;i<26;i++){const p={m:chickens,i,x:rnd(81,104),z:rnd(18,41),a:rnd(0,6.28),s:rnd(.25,.55),box:[80.5,17,105,42],y:.2};critters.push(p);chickens.setColorAt(i,cols[i%4]);}
   const dogGeo=new T.BoxGeometry(.32,.45,.85);const dogs=new T.InstancedMesh(dogGeo,std(0xffffff),5);
   const dcols=[0x9a6a3c,0x2b2725,0xd8c3a0,0x6b4a2c,0xeeeae0].map(c=>new T.Color(c));
   for(let i=0;i<5;i++){critters.push({m:dogs,i,x:rnd(58,76),z:rnd(31.5,38),a:rnd(0,6.28),s:rnd(.6,1.1),box:[56.5,31,76,38.6],y:.35});dogs.setColorAt(i,dcols[i]);}
   scene.add(chickens,dogs);}
  const co=new T.Object3D();
  function animate(dt,ts){
    for(const p of critters){
      if(rng()<.012)p.a+=rnd(-1.6,1.6);
      const mv=(Math.sin(ts*.001*p.s*3+p.i)>.2)?p.s*dt:0;
      p.x+=Math.sin(p.a)*mv;p.z+=Math.cos(p.a)*mv;
      const [a,b,c,d]=p.box;if(p.x<a||p.x>c){p.a=-p.a;p.x=clamp(p.x,a,c);}if(p.z<b||p.z>d){p.a=Math.PI-p.a;p.z=clamp(p.z,b,d);}
      co.position.set(p.x,groundY(p.x,p.z)+p.y,p.z);co.rotation.set(0,p.a,0);co.updateMatrix();p.m.setMatrixAt(p.i,co.matrix);
    }
    for(const m of new Set(critters.map(p=>p.m)))m.instanceMatrix.needsUpdate=true;
    if(windRotor)windRotor.rotation.z+=dt*1.6;
  }
  animate(0,0);

  light('day');
  renderer.shadowMap.needsUpdate=true;
  let last=0;
  function render(camera,ts=0){
    const dt=Math.min(.05,Math.max(0,(ts-last)/1000));last=ts;
    animate(dt,ts);
    renderer.render(scene,camera);dirty=false;
  }
  return {renderer,scene,render,refresh,light,setContext,groundY,north:NORTH,isDirty:()=>dirty};
}
