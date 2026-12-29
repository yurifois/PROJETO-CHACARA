// Áreas realistas: pedaços da cena do Blender (tools/blender/realista_web.py) dentro da maquete ao vivo.
// A cor e a luz ambiente (céu + luz que rebate) vêm gravadas em textura; o sol continua ao vivo, com sombra.
const lerNum=(t,K)=>new K(Uint8Array.from(atob(t),c=>c.charCodeAt(0)).buffer);
for(const a of AREAS){a.h=lerNum(a.y,Int16Array);[a.x0,a.z0,a.x1,a.z1]=a.caixa;a.px=(a.x1-a.x0)/(a.nx-1);a.pz=(a.z1-a.z0)/(a.nz-1);}
const BORDA_AREA=6;
const suave=t=>{t=clamp(t,0,1);return t*t*(3-2*t);};
const bordaArea=(a,x,z)=>suave(Math.min(x-a.x0,a.x1-x,z-a.z0,a.z1-z)/BORDA_AREA);
// altura do terreno dentro da área; some na borda para emendar com o relevo geral
function relevoArea(x,z,y){
  for(const a of AREAS){if(x<=a.x0||x>=a.x1||z<=a.z0||z>=a.z1)continue;
    const u=(x-a.x0)/a.px,v=(z-a.z0)/a.pz,i=Math.min(a.nx-2,u|0),j=Math.min(a.nz-2,v|0),f=u-i,g=v-j,k=j*a.nx+i;
    const h=((a.h[k]*(1-f)+a.h[k+1]*f)*(1-g)+(a.h[k+a.nx]*(1-f)+a.h[k+a.nx+1]*f)*g)/1000;
    return h<y-1.6?y:y+(h-y)*bordaArea(a,x,z);} // buraco da piscina: quem anda usa o nível do deck
  return y;
}
const naArea=(x,z,m=0)=>AREAS.some(a=>x>a.x0+m&&x<a.x1-m&&z>a.z0+m&&z<a.z1-m);
const naConstrucao=(x,z)=>AREAS.some(a=>x>a.obj[0]&&x<a.obj[2]&&z>a.obj[1]&&z<a.obj[3]);
const semArvore=(x,z)=>AREAS.some(a=>a.semArvore.some(([x0,z0,x1,z1])=>x>x0&&x<x1&&z>z0&&z<z1)||a.clareira.some(([cx,cz,r])=>Math.hypot(x-cx,z-cz)<r));
const semGrama=(x,z)=>AREAS.some(a=>a.semGrama.some(([x0,z0,x1,z1])=>x>x0&&x<x1&&z>z0&&z<z1));

function areasRealistas({scene,HQ,refresh,MATS,orthoMat,OX,OZ,OW,OD,foliageMat,texturas,noite,sombra}){
  const loader=new T.TextureLoader(),luzU={value:new T.Vector3(1,1,1)};
  const textura=(url,srgb,flip)=>{const t=loader.load(url,()=>{sombra();refresh();});t.flipY=flip;if(srgb)t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t;};
  // luz ambiente gravada no lugar da luz genérica do céu; o reflexo do céu fica mais fraco nos cantos escuros
  const ESCALA=2*Math.PI*.8;
  const luzGravada=(sh,mistura='1.',minimo=0)=>{sh.uniforms.uLuz=luzU; // um mínimo de luz: parede na sombra não vira breu
    sh.fragmentShader='uniform vec3 uLuz;\n'+sh.fragmentShader.replace('#include <lights_fragment_maps>',`#include <lights_fragment_maps>
      #define PISO_LUZ ${minimo.toFixed(3)}
      {float mz=${mistura};vec3 lg=lightMapIrradiance+PISO_LUZ;irradiance=mix(irradiance-lightMapIrradiance,lg*uLuz,mz);iblIrradiance*=1.-mz;
       float oc=clamp(dot(lightMapIrradiance,vec3(.4))/1.1,0.,1.);radiance*=mix(1.,oc,mz);
       #ifdef USE_CLEARCOAT
       clearcoatRadiance*=mix(1.,oc,mz);
       #endif
      }`);};
  const RELEVO={madeira:['madeira',1.4,.5],reboco:['reboco',1.6,.5],tijolo:['tijolo',2,.6],pedra:['pedra',2.4,.35],terra:['terra',2,1]};
  function assado(cor,luz,tipo){
    const m=new T.MeshStandardMaterial({map:cor,lightMap:luz,lightMapIntensity:ESCALA,roughness:{madeira:.75,reboco:.92,tijolo:.88,pedra:.82,terra:.97,fibra:.28,liso:.45}[tipo]??.85,side:tipo==='fino'?T.DoubleSide:T.FrontSide});
    const r=RELEVO[tipo];
    m.onBeforeCompile=sh=>{luzGravada(sh,'1.',tipo==='fino'?1.3:.6); // lona e cortina deixam a luz atravessar
      if(r||tipo==='fibra'){sh.vertexShader='varying vec3 vPw,vNw;\n'+sh.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nvPw=(modelMatrix*vec4(transformed,1.)).xyz;vNw=normalize(mat3(modelMatrix)*objectNormal);');
        sh.fragmentShader='varying vec3 vPw,vNw;\n'+sh.fragmentShader;}
      if(r){sh.uniforms.tRel={value:texturas[r[0]]};sh.uniforms.uRel={value:new T.Vector2(1/r[1],r[2])};
        sh.fragmentShader='uniform sampler2D tRel;uniform vec2 uRel;\n'+sh.fragmentShader.replace('#include <normal_fragment_maps>',`{
          vec3 n0=normalize(vNw),b=pow(abs(n0),vec3(6.));b/=b.x+b.y+b.z;vec3 p=vPw*uRel.x;
          vec3 a=texture2D(tRel,p.zy).xyz*2.-1.,c=texture2D(tRel,p.xz).xyz*2.-1.,d=texture2D(tRel,p.xy).xyz*2.-1.;
          vec3 w=n0+(vec3(0.,a.y,a.x)*b.x+vec3(c.x,0.,c.y)*b.y+vec3(d.x,d.y,0.)*b.z)*uRel.y;
          normal=normalize((viewMatrix*vec4(normalize(w),0.)).xyz);}`);}
      if(tipo==='fibra'){sh.uniforms.uT=noite;sh.fragmentShader='uniform float uT;\n'+sh.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
        // luz dançando no fundo da piscina, só embaixo da água
        {vec2 p=vPw.xz*3.1;float t=uT,a=sin(p.x+sin(p.y*1.1+t*.95)*.91+t*.8),b=sin(p.y+sin(p.x*.84-t*.72)*1.13-t*.71),c=sin((p.x+p.y)*.86+sin(p.x*.69+p.y*.41+t*.83));
         float f=pow(max(0.,1.-abs(a*.46+b*.32+c*.22)),7.);diffuseColor.rgb*=1.+(f*.75-.1)*smoothstep(3.62,3.4,vPw.y);}`);}
    };
    m.customProgramCacheKey=()=>'assado'+tipo;return m;
  }
  const vidroEscuro=new T.MeshPhysicalMaterial({color:0x100d0b,roughness:.05,envMapIntensity:1.5,clearcoat:1,clearcoatRoughness:.02});
  const telaSombra=new T.MeshStandardMaterial({color:0x15181a,roughness:.95,transparent:true,opacity:.62,side:T.DoubleSide,depthWrite:false});
  // lona velha da horta (foto 0592): escorridos cinza-amarronzados descendo o arco, lodo e alguns rasgos
  const lonaVelha=new T.MeshStandardMaterial({color:0xaaa69c,roughness:.72,side:T.DoubleSide,emissive:0x14130f});
  lonaVelha.customProgramCacheKey=()=>'lonaVelha';
  lonaVelha.onBeforeCompile=sh=>{
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vLona;').replace('#include <begin_vertex>','#include <begin_vertex>\nvLona=(modelMatrix*vec4(position,1.)).xyz;');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>',`#include <common>
      varying vec3 vLona;
      float lh(vec2 p){p=fract(p*vec2(.1031,.1130));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.y*17.);}
      float ln(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(lh(i),lh(i+vec2(1,0)),f.x),mix(lh(i+vec2(0,1)),lh(i+vec2(1,1)),f.x),f.y);}
      float lf(vec2 p){return ln(p)*.5+ln(p*2.1+7.)*.3+ln(p*4.3+3.)*.2;}`)
    .replace('#include <color_fragment>',`#include <color_fragment>
      {float d=abs(vLona.z)+vLona.y*.8;
      float r=lf(vec2(vLona.x*6.5,d*.3)),fino=lf(vec2(vLona.x*21.,d*.7+9.)),lodo=lf(vLona.xz*.55+31.),pano=ln(vec2(floor(vLona.x/2.36),4.));
      if(vLona.y>0.&&lf(vec2(vLona.x*1.7,d*1.1)+77.)>.865)discard;
      diffuseColor.rgb*=mix(vec3(.80,.78,.74),vec3(1.1),pano);
      diffuseColor.rgb*=mix(vec3(.60,.56,.50),vec3(1.),smoothstep(.28,.64,r));
      diffuseColor.rgb*=mix(vec3(.70,.67,.61),vec3(1.),smoothstep(.26,.62,fino));
      diffuseColor.rgb*=mix(vec3(.60,.62,.50),vec3(1.),smoothstep(.32,.56,lodo));}`);};
  // folhas: coqueiros folíolo a folíolo e arbustos com a foto das plantas de verdade
  const folha=foliageMat(0xffffff);folha.alphaTest=0;folha.alphaToCoverage=false;folha.roughness=.5;folha.customProgramCacheKey=()=>'folhaCoco';
  const plantaMat=foliageMat(0xffffff);plantaMat.map=texturas.plantas;plantaMat.alphaTest=.35;plantaMat.customProgramCacheKey=()=>'plantaArea';
  function frondeGeo(semente,seca,n,sg){
    const DIM={0:[5.24,.87],1:[4.53,.9],2:[5.36,.93],3:[4.64,.79],4:[4.64,.64],5:[5.02,.86],20:[5.31,.84],21:[4.56,.84],22:[5.36,.65],60:[4.71,.8],61:[4.89,.79],62:[5.33,.66],80:[4.67,.79]}[semente]||[4.9,.8];
    const keep=seed;seed=semente*977+13;
    const [Lf]=DIM,cai=DIM[1]*(seca?1.5:1),S=34,P=[],N=[],C=[],I=[],pts=[V(0,0,0)];let ang=.62;
    for(let i=0;i<S;i++){ang-=cai*2/S*(.35+1.3*i/S);pts.push(pts[i].clone().add(V(Math.cos(ang),Math.sin(ang),0).multiplyScalar(Lf/S)));}
    const pt=t=>{const k=Math.min(S-1e-4,t*S),i=k|0;return [pts[i].clone().lerp(pts[i+1],k-i),pts[i+1].clone().sub(pts[i]).normalize()];};
    const poe=(v,n0,c)=>{P.push(v.x,v.y,v.z);N.push(n0.x,n0.y,n0.z);C.push(...c);return P.length/3-1;};
    const nr=sg>1?10:5,tal=seca?[.45,.33,.2]:[.42,.4,.16];
    for(let i=0;i<=nr;i++){const [p,d]=pt(i/nr),w=.04*(1-i/nr)+.006,up=V(-d.y,d.x,0),k=P.length/3;
      poe(p.clone().add(V(0,0,-w)),V(0,.4,-.9),tal);poe(p.clone().addScaledVector(up,w*.8),up,tal);poe(p.clone().add(V(0,0,w)),V(0,.4,.9),tal);
      if(i)for(const q of [0,1])I.push(k-3+q,k+q,k-2+q,k-2+q,k+q,k+1+q);}
    const larg=.0155*2*Math.min(3.4,96/n*.8);
    for(let i=0;i<n;i++){const t=.13+.87*i/n,[o,d]=pt(t),ll=1.05*Math.pow(Math.sin(Math.PI*Math.min(1,.22+.8*t)),.7)+.12;
      for(const sd of [-1,1]){const L=ll*rnd(.85,1.08),fr=.55+.5*t+rnd(-.12,.12);let v=d.clone().multiplyScalar(fr).add(V(0,rnd(-.05,.28),sd)).normalize(),p=o.clone();
        const q=rnd(.8,1.2),am=!seca&&rng()<.08,b=seca?[.27*q,.22*q,.145*q]:am?[.3,.32,.1]:[.105*q,.165*q,.045*q],k=P.length/3;
        for(let j=0;j<=sg;j++){const u=j/sg,lw=larg*(j===sg?.12:j?.9:.6),s=v.clone().cross(V(0,1,0));s.length()>.05?s.normalize():s.set(1,0,0);
          const n0=s.clone().cross(v).normalize();if(n0.y<0)n0.negate();n0.lerp(V(0,1,0),.35).normalize();const c=b.map(x=>x*(.8+.4*u));
          poe(p.clone().addScaledVector(s,lw/2),n0,c);poe(p.clone().addScaledVector(s,-lw/2),n0,c);
          if(j){const m=k+2*j;I.push(m-2,m-1,m,m,m-1,m+1);}
          for(let z=0;z<5/sg;z++){const uu=(j+z*sg/5)/sg;p.addScaledVector(v,L/5);v.y-=(.2+.45*uu)*(seca?2:1.35);v.normalize();}}
      }}
    seed=keep;const g=new T.BufferGeometry();for(const [a,b] of [['position',P],['normal',N],['color',C.map(x=>x*1.35)]])g.setAttribute(a,new T.Float32BufferAttribute(b,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(new Float32Array(P.length/3*2),2));g.setIndex(I);return g;
  }
  const cartoes=(L)=>{const P=[],N=[],U=[],C=[],I=[]; // L: [centro, lado, cima, normal, linha, coluna, tom]
    for(const [c,u,v,n,l,k,t] of L){const b=P.length/3;
      for(const [x,y] of [[-1,-1],[1,-1],[1,1],[-1,1]]){const q=c.clone().addScaledVector(u,x).addScaledVector(v,y);P.push(q.x,q.y,q.z);N.push(n.x,n.y,n.z);
        U.push((k+.5+x*.49)/4,1-(l+.5-y*.49)/4);const o=t*(y>0?1.1:.62);C.push(o,o,o);}I.push(b,b+1,b+2,b,b+2,b+3);}
    const g=new T.BufferGeometry();for(const [a,b,z] of [['position',P,3],['normal',N,3],['uv',U,2],['color',C,3]])g.setAttribute(a,new T.Float32BufferAttribute(b,z));g.setIndex(I);return g;};
  // flor: dois ou três cartões cruzados, de pé, altura 1
  const florGeo=(l,ks,larg)=>cartoes(ks.map((k,i)=>{const a=i/ks.length*Math.PI+.3;return [V(0,.5,0),V(Math.cos(a)*larg/2,0,Math.sin(a)*larg/2),V(0,.5,0),V(0,1,0),l,k,1.15];}));
  // arbusto: ramos em volta de um miolo, altura 1
  const arbustoGeo=(l,n,raio,k0,nk)=>{const keep=seed;seed=l*31+n;const L=[];
    for(let i=0;i<n;i++){const a=i*2.39996,f=(i+.5)/n,e=Math.acos(1-1.25*f),r=rnd(.35,.8),d=V(Math.sin(e)*Math.cos(a),Math.cos(e),Math.sin(e)*Math.sin(a)),c=V(d.x*raio*r,.42+d.y*.36*r,d.z*raio*r),
      up=d.clone().multiplyScalar(.8).add(V(0,.7,0)).normalize(),u=V(rnd(-1,1),rnd(-.2,.2),rnd(-1,1));u.addScaledVector(up,-u.dot(up)).normalize();
      L.push([c,u.multiplyScalar(.3),up.multiplyScalar(.3),d.clone().add(V(0,.6,0)).normalize(),l,k0+i%nk,rnd(1,1.3)*(.62+.5*r)]);}
    seed=keep;return cartoes(L);};
  const PLANTA={periwinkle_plant:[()=>florGeo(0,[0,1,2],1),.55],flower_heliophila:[()=>florGeo(1,[1,0],1.1),.8],flower_ursinia:[()=>florGeo(1,[2,3],1.3),1],
    searsia_lucida:[()=>arbustoGeo(2,HQ?46:22,.42,0,4),1],shrub_03:[()=>arbustoGeo(3,HQ?16:9,.22,0,2),1],shrub_02:[()=>arbustoGeo(3,HQ?18:10,.4,2,2),1]};
  const palmas=[];

  function carregar(a,gl){
    const g=new T.Group();scene.add(g);
    // ---- terreno da área: mesma foto do chão, relevo mais fino e luz gravada
    {const P=[],U=[],U1=[],C=[],I=[],B=[];
      for(let j=0;j<a.nz;j++)for(let i=0;i<a.nx;i++){const x=a.x0+i*a.px,z=a.z0+j*a.pz,b=bordaArea(a,x,z),h=a.h[j*a.nx+i]/1000,y=baseY(x,z);
        P.push(x,y+(h-y)*b,z);U.push((x-OX)/OW,1-(z-OZ)/OD);U1.push(i/(a.nx-1),1-j/(a.nz-1));C.push(1,1,1,1);B.push(b);
        if(i<a.nx-1&&j<a.nz-1){const k=j*a.nx+i;I.push(k,k+a.nx,k+1,k+1,k+a.nx,k+a.nx+1);}}
      const q=new T.BufferGeometry();q.setIndex(I);for(const [n,d,s] of [['position',P,3],['uv',U,2],['uv1',U1,2],['color',C,4],['aBorda',B,1]])q.setAttribute(n,new T.Float32BufferAttribute(d,s));q.computeVertexNormals();
      const m=orthoMat.clone(),base=orthoMat.onBeforeCompile;m.lightMap=textura(`modelo/areas/${a.nome}_chao_luz.webp`,true,true);m.lightMap.channel=1;m.lightMapIntensity=ESCALA;
      m.onBeforeCompile=sh=>{base(sh);sh.uniforms.uZona.value=AREAS.map(()=>new T.Vector4());luzGravada(sh,'vBorda');
        sh.vertexShader='attribute float aBorda;varying float vBorda;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvBorda=aBorda;');sh.fragmentShader='varying float vBorda;\n'+sh.fragmentShader;};
      m.customProgramCacheKey=()=>'chaoArea';
      const o=new T.Mesh(q,m);o.receiveShadow=true;o.renderOrder=1;g.add(o);}
    // ---- coqueiros: folhas por instância, com versão leve ao longe
    {const o=new T.Object3D(),M=new T.Matrix4(),C2=new T.Matrix4().set(1,0,0,0, 0,0,1,0, 0,-1,0,0, 0,0,0,1),C1=C2.clone().invert(); // Blender (z para cima) -> site
      const porTipo={};for(const f of a.frondes){const [k,...m]=f;M.set(m[0],m[3],m[6],m[9],m[1],m[4],m[7],m[10],m[2],m[5],m[8],m[11],0,0,0,1);M.premultiply(C2).multiply(C1);(porTipo[k]??=[]).push(M.clone());}
      for(const [k,L] of Object.entries(porTipo)){const seca=(k>=20&&k<60)||k>=80,nv=(HQ?[[44,3],[20,1]]:[[22,2],[12,1]]).map(([n,s])=>{const im=new T.InstancedMesh(frondeGeo(+k,seca,n,s),folha,L.length);im.castShadow=im.receiveShadow=true;im.frustumCulled=false;g.add(im);
          const c=new T.Color();L.forEach((m,i)=>{const t=rnd(.82,1.15);im.setMatrixAt(i,m);im.setColorAt(i,c.setRGB(t*rnd(.96,1.06),t,t*.95));});return im;});
        palmas.push({L:L.map(m=>({m,x:m.elements[12],z:m.elements[14]})),nv});}}
    // ---- flores e arbustos
    for(const [k,L] of Object.entries(a.plantas)){const d=PLANTA[k];if(!d||!L.length)continue;
      const im=new T.InstancedMesh(d[0](),plantaMat,L.length),o=new T.Object3D(),c=new T.Color();im.castShadow=im.receiveShadow=true;
      L.forEach(([x,z,y,h],i)=>{const s=h*d[1]*(k==='periwinkle_plant'?1.7:1);o.position.set(x,y-(k==='periwinkle_plant'?s*.3:.03),z);o.rotation.set(rnd(-.12,.12),rnd(0,6.28),rnd(-.12,.12));o.scale.set(s,s,s);o.updateMatrix();im.setMatrixAt(i,o.matrix);
        const t=rnd(.85,1.15);im.setColorAt(i,k[0]==='f'?c.setRGB(t,t,t*.9):k[0]==='p'?c.setRGB(t*.8,t*.86,t*.62):c.setRGB(t*.62,t*.74,t*.4));});im.computeBoundingSphere();g.add(im);}
    // ---- construções
    return new Promise(ok=>gl.load(`modelo/areas/${a.nome}.glb`,r=>{
      const t={};for(const k of a.grupos||['casa','piso'])t[k]=[textura(`modelo/areas/${a.nome}_${k}_cor${HQ?'':'-m'}.webp`,true,false),textura(`modelo/areas/${a.nome}_${k}_luz.webp`,true,false)];
      const cache={},telhados=[];r.scene.traverse(o=>{if(!o.isMesh)return;const n=o.material.name.replace(/^W_/,'').replace(/\.\d+$/,'');
        let p=o;while(p&&!/^web_/.test(p.name))p=p.parent;const k=p?p.name.replace(/^web_|_\d+$/g,''):'solto';
        o.castShadow=o.receiveShadow=true;
        if(t[k])o.material=cache[k+n]??=assado(...t[k],n);
        else if(n==='vidro_escuro'){o.material=vidroEscuro;}
        else if(n==='agua_real'){o.material=MATS.agua;o.castShadow=false;o.renderOrder=3;}
        else if(n==='plastico_estufa'){o.material=lonaVelha;o.castShadow=false;}
        else if(n==='tela_sombra'){o.material=telaSombra;o.renderOrder=2;}
        else if(n==='casca_coco')o.material=MATS.casca_coco;
        else if(n==='coco')o.material=MATS.coco;
        else{o.material=MATS[n]||new T.MeshStandardMaterial({color:0xcccccc});if(n.startsWith('vidro')){o.renderOrder=2;o.castShadow=false;}else if(o.material.transparent){o.renderOrder=2;o.castShadow=false;}}
        telhados.push([o,n]);});
      g.add(r.scene);sombra();refresh();ok({grupo:r.scene,telhados});},undefined,e=>{console.error('área',a.nome,e);ok(null);}));
  }
  let ux=1e9,uz=1e9;const PERTO=HQ?40:14;
  return {carregar,luz(r,g,b){luzU.value.set(r,g,b);},
    perto(x,z){if(Math.hypot(x-ux,z-uz)<2)return;ux=x;uz=z;
      for(const p of palmas){const n=[0,0];for(const f of p.L){const w=Math.hypot(f.x-x,f.z-z)<PERTO?0:1;p.nv[w].setMatrixAt(n[w]++,f.m);}p.nv.forEach((im,w)=>{im.count=n[w];im.instanceMatrix.needsUpdate=true;});}}};
}
