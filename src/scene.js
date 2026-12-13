const V = (x,y,z) => new T.Vector3(x,y,z);
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const rad=Math.PI/180;
let seed=384708;
const rng=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const rnd=(a,b)=>a+(b-a)*rng();
const center=(x,y,z)=>V(x-site.WIDTH/2,y,z-site.DEPTH/2);

function createModel(host){
  const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=false;
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.13;
  renderer.domElement.tabIndex=0;
  renderer.domElement.setAttribute('aria-label','Vista 3D. Use as setas para girar ou os botões para navegar.');
  host.replaceChildren(renderer.domElement);
  const scene=new T.Scene();
  scene.background=new T.Color('#b2ae99');
  scene.fog=new T.FogExp2('#b2ae99',.00065);
  const siteRoot=new T.Group();
  siteRoot.position.set(-site.WIDTH/2,0,-site.DEPTH/2);
  scene.add(siteRoot);
  const sun=new T.DirectionalLight('#ffdab1',2.9);
  const sunOffset=V(-110,112,-80);
  sun.castShadow=true;
  sun.position.copy(sunOffset);
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.camera.left=sun.shadow.camera.bottom=-158;
  sun.shadow.camera.right=sun.shadow.camera.top=158;
  sun.shadow.camera.near=12;sun.shadow.camera.far=355;
  sun.shadow.normalBias=.033;sun.shadow.bias=-.000095;sun.shadow.radius=2.1;
  scene.add(sun,sun.target);
  const sky=new T.HemisphereLight('#dceafb','#827460',1.16);
  scene.add(sky);
  const background=new T.Color('#c2c4bb');
  let skyTexture=null;
  scene.backgroundRotation.y=scene.environmentRotation.y=Math.PI;
  scene.backgroundIntensity=.87;
  let dirty=true;
  const refresh=()=>{dirty=true;};
  const loader=new T.TextureLoader();
  const hdr=new HDRLoader();
  hdr.load(assets['qwantani_afternoon_puresky-hdri.hdr'],tex=>{
    const pmrem=new T.PMREMGenerator(renderer);
    tex.mapping=T.EquirectangularReflectionMapping;
    scene.environment=pmrem.fromEquirectangular(tex).texture;
    scene.environmentIntensity=.66;
    skyTexture=tex;
    pmrem.dispose();refresh();
  },undefined,()=>refresh());

  const photo=(name,repeat=1,srgb=true)=>{
    const tex=loader.load(assets[name],refresh);
    tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.setScalar(repeat);
    if(srgb)tex.colorSpace=T.SRGBColorSpace;
    tex.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
    return tex;
  };
  const canvasTexture=(width,height,paint,color=true)=>{
    const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
    paint(canvas.getContext('2d'),width,height);
    const result=new T.CanvasTexture(canvas);
    if(color)result.colorSpace=T.SRGBColorSpace;
    result.wrapS=result.wrapT=T.RepeatWrapping;
    result.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
    return result;
  };
  const standard=(color,props={})=>new T.MeshStandardMaterial({color,roughness:.84,...props});
  const concrete=photo('concrete_layers_02-Diffuse.jpg');
  const concreteNor=photo('concrete_layers_02-nor_gl.jpg',1,false);
  const concreteRough=photo('concrete_layers_02-Rough.jpg',1,false);
  const wood=photo('brown_planks_03-Diffuse.jpg');
  const woodNor=photo('brown_planks_03-nor_gl.jpg',1,false);
  const woodRough=photo('brown_planks_03-Rough.jpg',1,false);
  const plaster=photo('white_plaster_02-Diffuse.jpg',3.2);
  const plasterNormal=photo('white_plaster_02-nor_gl.jpg',3.2,false);
  const plasterRough=photo('white_plaster_02-Rough.jpg',3.2,false);
  const naturalRoof=photo('roof_tiles-Diffuse.jpg');
  const roofNormal=photo('roof_tiles-nor_gl.jpg',1,false);
  const roofRoughness=photo('roof_tiles-Rough.jpg',1,false);
  const limestone=photo('travertine-Color.jpg');
  const limestoneNormal=photo('travertine-NormalGL.jpg',1,false);
  const limestoneRough=photo('travertine-Roughness.jpg',1,false);
  const grass=photo('grass_ground-Diffuse.jpg',112);
  const grassNor=photo('grass_ground-nor_gl.jpg',112,false);
  const rock=photo('aerial_grass_rock-Diffuse.jpg',4);
  const roofTexture=canvasTexture(384,384,(ctx,w,h)=>{
    ctx.fillStyle='#d3c3ae';ctx.fillRect(0,0,w,h);
    for(let i=0;i<17500;i++){
      const n=Math.round(rnd(59,241));ctx.fillStyle=`rgba(${n},${n*.79},${n*.63},${rnd(.04,.32)})`;
      ctx.fillRect(rnd(0,w),rnd(0,h),rnd(1,4),rnd(1,3));
    }
  });
  const leafSurface=canvasTexture(128,128,(ctx,w,h)=>{
    const shade=ctx.createLinearGradient(0,0,w,0);
    shade.addColorStop(0,'#a6b294');shade.addColorStop(.48,'#faf9e9');
    shade.addColorStop(.51,'#c9d9a5');shade.addColorStop(1,'#93af91');
    ctx.fillStyle=shade;ctx.fillRect(0,0,w,h);
    for(let i=0;i<10;i++){
      const y=15+i*10;ctx.beginPath();ctx.moveTo(2,y-9);ctx.lineTo(64,y+10);ctx.lineTo(126,y-9);
      ctx.strokeStyle='#ddebcc65';ctx.lineWidth=.95;ctx.stroke();
    }
    ctx.strokeStyle='#e2edc8';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(64,3);ctx.lineTo(64,125);ctx.stroke();
  });
  const paverTexture=canvasTexture(256,256,(ctx,w,h)=>{
    ctx.fillStyle='#87735e';ctx.fillRect(0,0,w,h);
    for(let i=0;i<8;i++)for(let j=0;j<8;j++){
      const v=Math.round(rnd(146,202));ctx.fillStyle=`rgb(${v},${v*.92},${v*.78})`;
      ctx.fillRect(i*32+1,j*32+1,30,30);
    }
    for(let j=0;j<6500;j++){
      ctx.fillStyle=j%2?'#211a171c':'#fff4d721';ctx.fillRect(rnd(0,w),rnd(0,h),1.4,1.6);
    }
  });
  const tileMosaic=canvasTexture(256,256,(ctx,w,h)=>{
    ctx.fillStyle='#91b2a6';ctx.fillRect(0,0,w,h);
    for(let i=0;i<32;i++)for(let j=0;j<32;j++){
      const v=Math.round(rnd(127,175));ctx.fillStyle=`rgb(${v*.35},${v*.90},${v})`;
      ctx.fillRect(i*8+.6,j*8+.6,7,7);
    }
  });
  const waterBump=canvasTexture(192,192,(ctx,w,h)=>{
    const data=ctx.createImageData(w,h);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const u=x/w*Math.PI*2,v=y/h*Math.PI*2,i=(y*w+x)*4;
      data.data[i]=128+21*Math.sin(6*u+2*v+Math.cos(v*2))*Math.sin(v*3-u)+11*Math.cos(9*v-3*u);
      data.data[i+1]=128+20*Math.cos(4*u-7*v+Math.sin(u*2))*Math.cos(u*2+v)+14*Math.sin(7*u+11*v);
      data.data[i+2]=251;data.data[i+3]=255;
    }
    ctx.putImageData(data,0,0);
  },false);
  const roofColors=[0xa85834,0xb36c4a,0xb46d49,0x965237,0xbd7351,0x9c6049,0xbb7557];
  const stone=standard(0xe6d3ae,{map:concrete,normalMap:concreteNor,roughnessMap:concreteRough,normalScale:new T.Vector2(.35,.35)});
  const wallSurface={map:plaster,normalMap:plasterNormal,roughnessMap:plasterRough,normalScale:new T.Vector2(.36,.36)};
  const pale=standard(0xf8ecd6,wallSurface);
  const warm=standard(0xe7c49d,wallSurface);
  const sand=standard(0xddc5aa,wallSurface);
  const woodM=standard(0xc5a483,{map:wood,normalMap:woodNor,roughnessMap:woodRough,normalScale:new T.Vector2(.41,.41)});
  const bark=standard(0x604736,{map:wood,normalMap:woodNor,normalScale:new T.Vector2(.50,.50)});
  const slate=standard(0x493c2d,{roughness:.9});
  const rail=standard(0x282921,{roughness:.5,metalness:.36});
  const glass=new T.MeshPhysicalMaterial({color:0x546b67,roughness:.18,metalness:.18,clearcoat:1,envMapIntensity:1.25});
  const porchGlass=new T.MeshPhysicalMaterial({color:0x87958c,roughness:.13,metalness:.06,clearcoat:.83,
    envMapIntensity:1.30,opacity:.47,transparent:true,depthWrite:false});
  const windowShade=standard(0x3c4035,{roughness:.83});
  const curtain=standard(0xb5aa91,{roughness:.96});
  const concretePaver=standard(0xe7d8be,{map:paverTexture});
  const deckStone=standard(0xf0e4cf,{map:limestone,normalMap:limestoneNormal,roughnessMap:limestoneRough,normalScale:new T.Vector2(.49,.49)});
  const foundation=standard(0x8b8373,wallSurface);
  const roofBacking=standard(0x90492f,{map:roofTexture,side:T.DoubleSide});
  const roofFinish=standard(0xd3a488,{map:naturalRoof,normalMap:roofNormal,roughnessMap:roofRoughness,normalScale:new T.Vector2(.30,.30),side:T.DoubleSide});
  const clay=standard(0xffffff,{map:roofTexture,side:T.DoubleSide});
  const roofMetal=standard(0xffffff,{roughness:.58,metalness:.20,side:T.DoubleSide});
  const white=standard(0xece7d9);
  const greenFrame=standard(0x324535,{roughness:.47,metalness:.28});
  const foliage=standard(0xffffff,{map:leafSurface,roughness:.88,side:T.DoubleSide});
  const grassBlade=standard(0xffffff,{roughness:.95,side:T.DoubleSide});
  const earth=standard(0x84704a,{map:rock,roughness:.99});
  const baseEdge=standard(0x4e4939,{roughness:.93});
  const trail=standard(0xffffff,{map:rock,vertexColors:true,side:T.DoubleSide,roughness:1,polygonOffset:true,polygonOffsetFactor:-1});

  const boxG=new T.BoxGeometry(1,1,1);
  const branchG=new T.CylinderGeometry(.56,1,1,7,1);
  const tubeG=new T.CylinderGeometry(1,1,1,8,1,false);
  const leafG=new T.BufferGeometry();
  leafG.setAttribute('position',new T.Float32BufferAttribute([0,0,-.53,.28,0,-.13,.24,0,.22,0,.08,.56,-.24,0,.22,-.28,0,-.13,0,.09,.03],3));
  leafG.setAttribute('uv',new T.Float32BufferAttribute([.5,0,1,.30,.9,.67,.5,1,.1,.67,0,.30,.5,.52],2));
  leafG.setIndex([0,1,6,1,2,6,2,3,6,3,4,6,4,5,6,5,0,6]);leafG.computeVertexNormals();
  const bladeG=new T.BufferGeometry();
  bladeG.setAttribute('position',new T.Float32BufferAttribute([-.08,0,0,.08,0,0,.04,.54,.08,-.04,.54,.08,0,1,.29],3));
  bladeG.setIndex([0,1,2,0,2,3,3,2,4]);bladeG.computeVertexNormals();
  const tileG=new T.CylinderGeometry(.55,.55,1,7,1,true,Math.PI*.50,Math.PI);
  tileG.rotateX(Math.PI/2);
  tileG.rotateZ(Math.PI);
  const pose=new T.Object3D(), up=V(0,1,0), color=new T.Color();
  const batches=new Map();
  function record(geo,mat,p,sz,q,col,shadow=true){
    const key=`${geo.uuid}:${mat.uuid}:${shadow}`;
    let batch=batches.get(key);
    if(!batch){batch={geo,mat,shadow,matrices:[],colors:[]};batches.set(key,batch);}
    pose.position.copy(p);pose.scale.copy(sz);pose.quaternion.copy(q);pose.updateMatrix();
    batch.matrices.push(pose.matrix.clone());batch.colors.push(col);
  }
  function push(geo,mat,p,sz,yaw=0,col=null,shadow=true){
    record(geo,mat,p,sz,new T.Quaternion().setFromAxisAngle(up,yaw),col,shadow);
  }
  function bar(start,end,r,mat=bark,sz=branchG){
    const dir=end.clone().sub(start),len=dir.length();
    if(len<.002)return;
    const quat=new T.Quaternion().setFromUnitVectors(up,dir.normalize());
    record(sz,mat,start.clone().lerp(end,.5),V(r,len,r),quat,null);
  }
  function slab(x,y,z,w,h,d,mat,rot=0){push(boxG,mat,V(x,y,z),V(w,h,d),rot);}
  function mesh(geometry,material){const mesh=new T.Mesh(geometry,material);mesh.castShadow=mesh.receiveShadow=true;siteRoot.add(mesh);return mesh;}
  function planeGrid(w,d,segX,segZ,x,z,mat,height,tint){
    const geo=new T.PlaneGeometry(w,d,segX,segZ);geo.rotateX(-Math.PI/2);
    const p=geo.attributes.position,colors=[];
    for(let i=0;i<p.count;i++){
      const px=p.getX(i)+x,pz=p.getZ(i)+z;
      p.setXYZ(i,px,height(px,pz),pz);
      if(tint)colors.push(...tint(px,pz).toArray());
    }
    if(tint)geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    geo.computeVertexNormals();return mesh(geo,mat);
  }
  const greens=['#296622','#537e30','#658d3d','#859743'].map(c=>new T.Color(c));
  const fieldGreen=new T.Color('#669247');
  const harvest=(x,z)=>clamp(.52+.19*Math.sin(x*.122+Math.cos(z*.115)*2)+.19*Math.sin(x*.036+z*.072)+.10*Math.cos(z*.24+x*.2),0,1);
  const tintGround=(x,z)=>{
    const t=harvest(x,z)*2.999;
    const n=Math.floor(t);
    const field=ease(-1,2,signedDistance(site.HIGH_FIELD,x,z));
    return greens[n].clone().lerp(greens[n+1],t-n).lerp(new T.Color('#c9bf79'),.15).lerp(fieldGreen,.58*field);
  };
  const groundM=standard(0xf4f7e0,{map:grass,normalMap:grassNor,vertexColors:true,normalScale:new T.Vector2(.85,.85),roughness:1});
  groundM.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
      vec3 photoTone=texture2D(map,vMapUv).rgb;
      float brightness=dot(photoTone,vec3(.2126,.7152,.0722));
      diffuseColor.rgb*=clamp(.36+brightness*2.65,.38,1.21);
    #endif`);
  };
  const [poolX,poolZ,poolWidth,poolDepth,poolAngle]=site.POOL;
  const poolRotation=-poolAngle*rad;
  const poolCos=Math.cos(poolRotation),poolSin=Math.sin(poolRotation);
  const terrainHeight=(x,z)=>{
    const dx=x-poolX,dz=z-poolZ;
    const u=dx*poolCos-dz*poolSin, v=dx*poolSin+dz*poolCos;
    const edge=Math.max(Math.abs(u)/(poolWidth/2+.88),Math.abs(v)/(poolDepth/2+.88));
    return grade(x,z)-1.55*(1-ease(1,1.26,edge));
  };
  const terrain=planeGrid(251,200,180,146,121,95,groundM,terrainHeight,tintGround);
  terrain.castShadow=false;
  terrain.geometry.computeBoundingBox();
  const baseTop=Math.min(-2.3,terrain.geometry.boundingBox.min.y-.12);
  const plinthTop=baseTop-1.16, plinthThickness=.76, baseBottom=plinthTop-.18;
  slab(121,(baseTop+baseBottom)/2,95,251,baseTop-baseBottom,200,baseEdge);
  slab(121,plinthTop-plinthThickness/2,95,252.4,plinthThickness,201.4,slate);
  function skirt(){
    const p=[], uv=[],bounds=[[-4.5,-5],[246.5,-5],[246.5,195],[-4.5,195],[-4.5,-5]];
    for(let k=0;k<4;k++)for(let i=0;i<60;i++){
      const [x,z]=bounds[k],[x1,z1]=bounds[k+1];
      const u=i/60,v=(i+1)/60,ax=x+(x1-x)*u,az=z+(z1-z)*u,bx=x+(x1-x)*v,bz=z+(z1-z)*v;
      const bottom=baseTop-.015;
      p.push(ax,grade(ax,az),az,ax,bottom,az,bx,bottom,bz,ax,grade(ax,az),az,bx,bottom,bz,bx,grade(bx,bz),bz);
      uv.push(u*23,1,u*23,0,v*23,0,u*23,1,v*23,0,v*23,1);
    }
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.computeVertexNormals();
    mesh(g,standard(0x80704e,{map:rock,side:T.DoubleSide}));
  }
  skirt();
  const groundStage=new T.Mesh(new T.PlaneGeometry(2400,2400),standard(0xd0cbb5,{roughness:1}));
  groundStage.rotation.x=-Math.PI/2;groundStage.position.y=plinthTop-plinthThickness-.02;groundStage.receiveShadow=true;scene.add(groundStage);

  const roadPaths=[];
  function track(points,width,colorHex,sides=7,offset=.069){
    const spline=new T.CatmullRomCurve3(points.map(([x,z])=>V(x,0,z)));
    const n=Math.max(12,Math.ceil(spline.getLength()*1.4)),g=new T.BufferGeometry(),p=[],uv=[],cs=[],idx=[];
    const col=new T.Color(colorHex);
    for(let i=0;i<=n;i++){
      const t=i/n,k=spline.getPointAt(t),d=spline.getTangentAt(t);roadPaths.push([k.x,k.z,width*.60]);
      for(let j=0;j<=sides;j++){
        const f=j/sides, pNoise=(Math.sin(i*.71)+Math.sin(i*.23))*.12;
        const l=(f-.5)*(width+pNoise),x=k.x-d.z*l,z=k.z+d.x*l;
        p.push(x,grade(x,z)+offset,z);uv.push(f*.88,t*spline.getLength()/9);
        const shoulder=Math.abs(f-.5)*2;
        cs.push(...col.clone().lerp(new T.Color('#869151'),Math.pow(shoulder,8)*.42).multiplyScalar(.90+.10*Math.sin(i*.69+j*.46)+rnd(.02,.12)).toArray());
        if(i<n&&j<sides){const a=i*(sides+1)+j;idx.push(a,a+sides+1,a+1,a+1,a+sides+1,a+sides+2);}
      }
    }
    g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setAttribute('color',new T.Float32BufferAttribute(cs,3));g.setIndex(idx);g.computeVertexNormals();
    const m=mesh(g,trail);m.castShadow=false;
  }
  track([[241,-5],[240.8,30],[241,90],[241.9,135],[241,165],[241.2,195]],8.9,'#d3aa76');
  track([...site.DRIVE].reverse().concat([[237.92,99]]),4.8,'#cdb28a',7,.077);
  track(site.DRIVE_POOL,4.35,'#cbb187');
  const [hydroX,hydroZ,hydroW,hydroD]=site.HYDRO;
  track([[125,106],[111,95],[88,91],[65,85],[49,78]],2.4,'#b5a47e');

  function house(spec,options={}){
    const [cx,cz,w,d,angle,base,rise]=spec;
    const a=-angle*rad,cos=Math.cos(a),sin=Math.sin(a),bottom=grade(cx,cz)+.12;
    const location=(x,y,z)=>V(cx+x*cos+z*sin,bottom+y,cz-x*sin+z*cos);
    const bx=(x,y,z,sx,sy,sz,material)=>push(boxG,material,location(x,y,z),V(sx,sy,sz),a);
    const wall=options.wall??pale;
    bx(0,-.06,0,w+.35,1.10,d+.40,stone);
    bx(0,base/2+.18,0,w,base,d,wall);
    bx(0,.31,0,w+.12,.34,d+.12,stone);
    const e=base+.24, rw=w+.82, rd=d+.89;
    bx(0,e-.07,0,rw,.15,rd,woodM);
    const coords=[[-rw/2,e,-rd/2],[rw/2,e,-rd/2],[rw/2,e,rd/2],[-rw/2,e,rd/2],[-rw/2,e+rise,0],[rw/2,e+rise,0]];
    const surfaces=[[0,1,5,4],[3,4,5,2],[0,4,3],[1,2,5]],p=[],uv=[];
    for(const face of surfaces)for(let i=1;i+1<face.length;i++)for(const k of [0,i,i+1]){
      const point=coords[face[k]];p.push(...location(...point).toArray());
      uv.push(options.pool?point[0]/2:(point[0]/rw+.5)*3,options.pool?point[2]/2:(point[2]/rd+.5)*2);
    }
    const roofG=new T.BufferGeometry();roofG.setAttribute('position',new T.Float32BufferAttribute(p,3));roofG.setAttribute('uv',new T.Float32BufferAttribute(uv,2));roofG.computeVertexNormals();
    mesh(roofG,options.metal?slate:options.pool?roofFinish:roofBacking);
    const columns=Math.floor(rw/(options.metal?.34:.42));
    const rows=options.metal?1:Math.ceil(Math.hypot(rd/2,rise)/.53);
    const tileLen=Math.hypot(rd/2,rise)/rows;
    for(const side of [-1,1]){
      for(let i=0;i<columns;i++)for(let j=0;j<rows;j++){
        const u=(j+.5)/rows,x=-rw/2+(i+.5)*(rw/columns),z=side*u*rd/2,y=e+(1-u)*rise+.027;
        const q=new T.Quaternion().setFromEuler(new T.Euler(side*Math.atan2(rise,rd/2),a,0,'YXZ'));
        const c=options.metal?color.setHex([0x665748,0x65584b,0x71614f][i%3]):color.setHex(roofColors[Math.floor(rng()*roofColors.length)]);
        record(tileG,options.metal?roofMetal:clay,location(x,y,z),V((rw/columns)*1.15,options.metal?.075:.15,tileLen*1.09),q,c.clone(),false);
      }
      bar(location(-rw/2,e+.03,side*rd/2),location(rw/2,e+.03,side*rd/2),.064,slate,tubeG);
    }
    bar(location(-rw/2,e+rise+.06,0),location(rw/2,e+rise+.06,0),.128,options.metal?slate:roofBacking,tubeG);
    function window(x,z,side,wid,height,sy){
      const v=z+side*.041,y=sy;
      bx(x,y,v,wid+.27,height+.27,.15,stone);
      if(options.pool){
        bx(x,y,v+side*.081,wid,height,.032,windowShade);
        for(const edge of [-1,1])for(let j=0;j<8;j++){
          bx(x+edge*(wid*.25+j*.027),y,v+side*(.105+(j%2)*.013),.028,height-.035,.024,curtain);
        }
        bx(x,y,v+side*.136,wid,height,.016,porchGlass);
      }else bx(x,y,v+side*.081,wid,height,.052,glass);
      bx(x,y,v+side*.130,.065,height,.022,rail);
      bx(x,y,v+side*.130,wid,.061,.022,rail);
      bx(x,y-height*.54,v+side*.14,wid+.31,.11,.31,stone);
      if(options.shutters){
        bx(x-wid*.72,y,v+side*.095,wid*.29,height+.04,.065,woodM);
        bx(x+wid*.72,y,v+side*.095,wid*.29,height+.04,.065,woodM);
      }
    }
    for(const side of [-1,1]){
      const width=Math.min(1.85,w*.26),nums=w>11?[-.34,-.10,.21,.39]:[-.31,.28];
      if(options.kind==='storage'){
        bx(0,1.19,side*(d/2+.08),w*.68,2.10,.21,woodM);
        for(const t of [-.30,0,.30])bx(w*t,1.19,side*(d/2+.20),.067,2.08,.041,rail);
        bx(0,1.27,side*(d/2+.23),.35,.09,.055,rail);
      }else if(options.kind==='coop'){
        bx(0,1.62,side*(d/2+.08),w*.74,1.20,.14,woodM);
        for(let k=0;k<=15;k++)bx(w*(-.34+k*.0453),1.62,side*(d/2+.16),.036,1.02,.04,rail);
        bx(0,1.63,side*(d/2+.16),w*.74,.079,.057,rail);
        bx(0,.13,side*(d/2+.46),.60,.22,.87,woodM);
      }else if(options.kind==='kennel'){
        bx(0,1.08,side*(d/2+.089),w*.68,1.83,.13,greenFrame);
        for(let k=0;k<=16;k++)bx(w*(-.32+k*.04),1.09,side*(d/2+.171),.043,1.73,.039,rail);
        for(const h of [.32,1.07,1.91])bx(0,h,side*(d/2+.171),w*.69,.039,.051,rail);
      }else for(const n of nums)window(w*n,side*d/2,side,width,Math.min(1.33,base*.50),base*.56+.18);
      if(options.detail!==false&&!options.kind){
        bx(.02,1.30,side*(d/2+.074),1.03,2.14,.17,woodM);
        bx(.39,1.31,side*(d/2+.165),.082,.06,.095,rail);
        bx(0,.03,side*(d/2+.65),2.30,.38,1.35,stone);
      }
      const corner=-w/2-.076;
      bx(corner,base*.62,0,.15,1.28,1.75,stone);
      bx(corner-.082,base*.62,0,.063,1.11,1.58,glass);
      bx(corner-.126,base*.62,0,.025,1.11,.065,rail);
      bx(w/2+.091,base/2,side*(d*.36),.11,base,.11,slate);
    }
    if(options.porch){
      const side=options.porch, dep=Math.min(3.55,d*.35),z=side*(d/2+dep*.5);
      const floorW=w+1.10;
      bx(0,.08,z,floorW,.52,dep,options.pool?deckStone:concretePaver);
      bx(0,-.06,side*(d/2+dep+.36),floorW,.20,.72,stone);
      bx(0,e-.30,z,floorW,.24,dep+.29,woodM);
      bx(0,e-.14,z,floorW,.095,dep+.30,roofBacking);
      for(const t of [-.44,-.145,.145,.44]){
        bx(floorW*t,(e-.35)/2,side*(d/2+dep-.28),.27,e-.31,.27,woodM);
        bx(floorW*t,.26,side*(d/2+dep-.28),.41,.30,.41,stone);
      }
      if(options.pool){
        bx(0,-.335,z,floorW-.12,1.31,dep-.11,foundation);
        const count=Math.ceil(floorW/.61),step=floorW/count;
        for(let i=0;i<count;i++){
          const x=(i+.5)*step-floorW/2;
          bx(x,e-.51,z,.077,.13,dep+.20,woodM);
          bx(x,.341,z,step-.010,.035,dep-.028,deckStone);
        }
        bx(0,e-.48,side*(d/2+dep-.26),floorW,.25,.23,woodM);
        for(const t of [-.29,0,.29]){
          bx(floorW*t,e-.53,z,.23,.11,.23,rail);
          bx(floorW*t,e-.604,z,.18,.039,.18,white);
        }
        bx(0,e-.17,side*(d/2+dep+.12),floorW+.19,.12,.15,rail);
      }
      const zz=side*(d/2+dep*.55);
      bx(-w*.21,.88,zz,1.9,.10,.90,woodM);
      for(const x of [-w*.21-.73,-w*.21+.73])bx(x,.53,zz,.095,.65,.71,rail);
      for(const x of [-w*.21-.60,-w*.21+.60])for(const k of [-1,1]){
        bx(x,.52,zz+k*.73,.46,.11,.43,woodM);
        bx(x,.72,zz+k*.92,.46,.45,.059,woodM);
      }
    }
  }
  const options={C1:{wall:warm,shutters:true,porch:1},C2:{wall:sand,shutters:true,porch:1},
    C3:{wall:pale,shutters:true,porch:-1,pool:true},C4:{wall:stone,shutters:true,porch:1}};
  for(const [code,buildings] of Object.entries(site.BUILDINGS)){
    buildings.forEach((spec,i)=>house(spec,code==='S'?{wall:i===0?pale:warm,porch:i===0?1:0,metal:i===1||i===3,
      detail:i<2,kind:[null,'storage','coop','kennel'][i]}:
      i===0?options[code]:{wall:options[code].wall,metal:code==='C1',detail:false}));
  }

  function fence(points,interval,height,material=woodM,wire=true,postSink=.07){
    for(let k=1;k<points.length;k++){
      const [x,z]=points[k-1],[nx,nz]=points[k];
      const distance=Math.hypot(nx-x,nz-z),count=Math.ceil(distance/interval);
      for(let i=0;i<=count;i++){
        const p=i/count,px=x+(nx-x)*p,pz=z+(nz-z)*p,y=grade(px,pz);
        slab(px,y+height*(.5-postSink),pz,.18,height,.19,material,.03*k);
        if(i===count)continue;
        const q=(i+1)/count,mx=x+(nx-x)*q,mz=z+(nz-z)*q,my=grade(mx,mz);
        for(const h of wire?[.29,.55,.83]:[.42,.80])bar(V(px,y+height*h,pz),V(mx,my+height*h,mz),wire?.022:.059,wire?rail:material,tubeG);
      }
    }
  }
  const pillarHeight=2.5;
  const perimeter=[[235,95],[235,0],[0,0],[0,190],[235,190],[235,103]];
  fence(perimeter,5.1,pillarHeight,greenFrame,true,0);
  fence([[33,77],[33,51],[64,49],[66,78],[33,77]],3.45,1.61,woodM,false);
  fence([[34,62],[45,62],[45,75]],2.2,1.33,woodM,false);
  fence([[57,67],[65,67],[65,77],[57,77],[57,67]],1.85,1.37,greenFrame);

  function buildHedge(path){
    let leafSeed=83471;
    const random=()=>((leafSeed=(Math.imul(1664525,leafSeed)+1013904223)>>>0)/4294967296);
    const palette=['#2b4223','#344d28','#425e32','#4c6838','#58753d','#678543','#758d4e','#829457'];
    const hedgeTexture=canvasTexture(512,512,(ctx,w,h)=>{
      ctx.fillStyle='#2b4024';ctx.fillRect(0,0,w,h);
      for(let i=0;i<2900;i++){
        const x=random()*w,y=random()*h,length=3.2+random()*7.4, width=length*(.34+random()*.24);
        const tone=Math.floor(random()*palette.length);
        ctx.save();ctx.translate(x,y);ctx.rotate(random()*Math.PI*2);
        ctx.beginPath();ctx.moveTo(-length,0);
        ctx.quadraticCurveTo(-length*.13,-width*1.65,length,0);
        ctx.quadraticCurveTo(length*.06,width*1.78,-length,0);
        ctx.fillStyle=palette[tone];ctx.fill();
        ctx.strokeStyle='#c1cb9b24';ctx.lineWidth=.48;
        ctx.beginPath();ctx.moveTo(-length*.76,0);ctx.quadraticCurveTo(0,width*.29,length*.70,0);ctx.stroke();
        ctx.restore();
      }
    });
    const leafColors=palette.map(tone=>new T.Color(tone));
    const leafMaterial=standard(0xffffff,{map:leafSurface,roughness:.80,side:T.DoubleSide});
    const profile=[[-.72,-.09],[-.96,.38],[-1.04,1.20],[-1.00,2.08],[-.76,2.56],[-.36,2.78],
      [.32,2.77],[.73,2.60],[.99,2.14],[1.04,1.25],[.96,.40],[.71,-.09]];
    const segments=path.slice(1).map(([bx,bz],i)=>{
      const [ax,az]=path[i],length=Math.hypot(bx-ax,bz-az);
      const direction=V((bx-ax)/length,0,(bz-az)/length);
      return {ax,az,length,direction,normal:V(-direction.z,0,direction.x)};
    });
    const positions=[],uv=[],indices=[],row=profile.length;
    let distance=0,rings=0;
    for(const [i,{ax,az,length,direction,normal}] of segments.entries()){
      const count=Math.ceil(length/.66);
      for(let j=0;j<=count;j++){
        if(i>0&&j===0)continue;
        const at=j*length/count, along=distance+at, x=ax+direction.x*at,z=az+direction.z*at;
        const corner=j===count?segments[i+1]?.normal:null;
        const offset=corner?normal.clone().add(corner):normal;
        const leaves=(i===0&&at<16||i===segments.length-1&&length-at<16)?5:2;
        for(const [k,[width,height]] of profile.entries()){
          const edge=width*(1+.085*Math.sin(along*3.25+k*.86)+.046*Math.sin(along*8.3+k));
          const px=x+offset.x*edge, pz=z+offset.z*edge;
          const py=grade(px,pz)+height+(height/2.8)*(.085*Math.sin(along*4.3+k)+.048*Math.sin(along*10.4));
          positions.push(px,py,pz);uv.push(along/1.24,k/(row-1)*3.4);
          if(rings>0&&k<row-1){
            const current=rings*row+k, last=current-row;
            indices.push(last,last+1,current,last+1,current+1,current);
          }
          if(k===0||k===row-1)continue;
          const axis=V(normal.x*Math.sign(width),height>2.45?.85:.24,normal.z*Math.sign(width)).normalize();
          for(let n=0;n<leaves;n++){
            const shift=(random()-.5)*.50, lift=.007+random()*.055, size=.075+random()*.105;
            const rotation=new T.Quaternion().setFromUnitVectors(up,axis);
            rotation.multiply(new T.Quaternion().setFromAxisAngle(up,random()*Math.PI*2));
            const point=V(px+axis.x*lift+direction.x*shift,py+axis.y*lift+(random()-.5)*.12,pz+axis.z*lift+direction.z*shift);
            record(leafG,leafMaterial,point,V(size,size,size*1.38),rotation,leafColors[Math.floor(random()*leafColors.length)],false);
          }
        }
        rings++;
      }
      distance+=length;
    }
    for(const ring of [0,rings-1]){
      const cap=positions.length/3;
      for(const [i,[width,height]] of profile.entries()){
        const j=(ring*row+i)*3;
        positions.push(positions[j],positions[j+1],positions[j+2]);
        uv.push((width+1.1)/1.24,(height+.1)/1.24);
      }
      for(let i=1;i<row-1;i++)indices.push(cap,cap+i,cap+i+1);
    }
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geometry.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geometry.setIndex(indices);geometry.computeVertexNormals();
    mesh(geometry,standard(0xffffff,{map:hedgeTexture,bumpMap:hedgeTexture,bumpScale:.024,roughness:.89,side:T.DoubleSide}));
  }
  buildHedge(perimeter);

  const gateY=grade(235,99),gateWidth=7.24;
  const gateGreen=standard(0x46694b,{roughness:.58,metalness:.20});
  const gateRib=standard(0x527a55,{roughness:.60,metalness:.19});
  const gateRoof=standard(0xa07a5f,{map:naturalRoof,normalMap:roofNormal,roughnessMap:roofRoughness,
    roughness:.95,envMapIntensity:.30,normalScale:new T.Vector2(.26,.26)});
  const roofRun=1.32,roofRise=.40,roofThickness=.12;
  const roofSlope=Math.atan2(roofRise,roofRun);
  const ridge=gateY+3-roofThickness*Math.cos(roofSlope)/2;
  for(const z of [95.1,102.9]){
    slab(235,gateY+(pillarHeight-.14)/2,z,.53,pillarHeight-.14,.56,stone);
    slab(235,gateY+pillarHeight-.07,z,.66,.14,.69,pale);
    slab(235,gateY+2.49,z,2.14,.16,.18,greenFrame);
    for(const side of [-1,1])bar(V(235,gateY+2.84,z),V(235+side*1.06,gateY+2.52,z),.054,greenFrame,tubeG);
  }
  for(const side of [-1,1]){
    slab(235+side*.64,gateY+2.49,99,.16,.16,8.34,greenFrame);
    const rotation=new T.Quaternion().setFromAxisAngle(V(0,0,1),-side*roofSlope);
    const span=Math.hypot(roofRun,roofRise);
    record(boxG,gateRoof,V(235+side*roofRun/2,ridge-roofRise/2,99),V(span,roofThickness,8.75),rotation);
    for(let z=94.72;z<=103.28;z+=.22){
      record(boxG,roofBacking,V(235+side*roofRun/2,ridge-roofRise/2+.059,z),V(span,.028,.042),rotation);
    }
  }
  slab(235,gateY+2.965,99,.18,.07,8.79,slate);
  slab(235,gateY+1.18,99,.11,2.20,gateWidth,gateGreen);
  for(let i=1;i<36;i++)slab(235.06,gateY+1.18,99-gateWidth/2+i*gateWidth/36,.036,1.99,.041,gateRib);
  for(const y of [.13,2.23])slab(235.01,gateY+y,99,.17,.10,gateWidth,greenFrame);
  const gateRailEnd=110.5;
  bar(V(235,grade(235,95.33)+.04,95.33),V(235,grade(235,gateRailEnd)+.04,gateRailEnd),.036,rail,tubeG);
  const motorY=grade(234.57,103.49);
  slab(234.57,motorY+.07,103.49,.59,.14,.51,stone);
  slab(234.57,motorY+.27,103.49,.39,.30,.35,greenFrame);

  function buildPool(){
    const [x,z,w,d]=site.POOL,a=poolRotation,bed=grade(x,z)+.26;
    const tr=(u,y,v)=>V(x+u*poolCos+v*poolSin,bed+y,z-u*poolSin+v*poolCos);
    const b=(u,y,v,width,h,depth,m)=>push(boxG,m,tr(u,y,v),V(width,h,depth),a);
    const tile=standard(0xbadbd5,{map:tileMosaic,roughness:.61});
    const deckW=w+4.8,deckD=d+4.1;
    const borderW=(deckW-w)/2,borderD=(deckD-d)/2;
    const stoneTones=[0xe7d7bc,0xf4e8d7,0xdcc9ad,0xf4eee1,0xece0ce].map(tone=>new T.Color(tone));
    function stoneRun(u,v,width,depth,top){
      const nx=Math.ceil(width/.62),nz=Math.ceil(depth/.51),sx=width/nx,sz=depth/nz;
      for(let i=0;i<nx;i++)for(let j=0;j<nz;j++){
        push(boxG,deckStone,tr(u-width/2+(i+.5)*sx,top-.035,v-depth/2+(j+.5)*sz),
          V(sx-.010,.07,sz-.010),a+((i+j)%2)*Math.PI,stoneTones[(i*13+j*19)%stoneTones.length]);
      }
    }
    for(const side of [-1,1]){
      const deckU=side*(w/2+borderW/2),deckV=side*(d/2+borderD/2);
      b(0,-.09,deckV,deckW,.57,borderD,foundation);
      b(deckU,-.09,0,borderW,.57,d,foundation);
      stoneRun(0,deckV,deckW,borderD,.249);
      stoneRun(deckU,0,borderW,d,.249);
      stoneRun(side*(w/2+.055),0,.29,d+.37,.292);
      stoneRun(0,side*(d/2+.055),w-.18,.29,.292);
      b(0,-.59,side*d/2,w,1.51,.13,tile);
      b(side*w/2,-.59,0,.13,1.51,d,tile);
    }
    b(0,-1.26,0,w,.13,d,tile);
    const surface=createPoolWater(w-.12,d-.12,waterBump,matchMedia('(pointer: coarse)').matches?350:672);
    if(!renderer.extensions.has('EXT_color_buffer_float'))surface.getRenderTarget().texture.type=T.UnsignedByteType;
    surface.rotateY(a);surface.rotateX(-Math.PI/2);surface.position.copy(tr(0,.113,0));
    siteRoot.add(surface);
    for(let i=0;i<4;i++){
      const top=.042-i*.243;
      b(w/2-.19-i*.285,(top-1.18)/2,-d/2+.70,.289,top+1.18,1.29,tile);
    }
    const fabric=canvasTexture(128,128,(ctx,width,height)=>{
      ctx.fillStyle='#eee8db';ctx.fillRect(0,0,width,height);
      for(let i=0;i<width;i+=3){
        ctx.fillStyle=i%2?'#4b433225':'#fff8ed80';
        ctx.fillRect(i,0,1,height);ctx.fillRect(0,i,width,1);
      }
    });
    const linen=standard(0xf3e7d2,{map:fabric,bumpMap:fabric,bumpScale:.024,side:T.DoubleSide});
    const canvas=standard(0xd6c6a9,{map:fabric,bumpMap:fabric,bumpScale:.021,side:T.DoubleSide});
    function cushion(width,length){
      const x=width/2,z=length/2,r=.07;
      const shape=new T.Shape();
      shape.moveTo(-x+r,-z);shape.lineTo(x-r,-z);
      shape.quadraticCurveTo(x,-z,x,-z+r);shape.lineTo(x,z-r);
      shape.quadraticCurveTo(x,z,x-r,z);shape.lineTo(-x+r,z);
      shape.quadraticCurveTo(-x,z,-x,z-r);shape.lineTo(-x,-z+r);
      shape.quadraticCurveTo(-x,-z,-x+r,-z);
      const geo=new T.ExtrudeGeometry(shape,{depth:.055,bevelSegments:3,bevelSize:.018,bevelThickness:.019,curveSegments:6});
      geo.translate(0,0,-.028);geo.rotateX(-Math.PI/2);return geo;
    }
    const seat=cushion(.59,1.02),back=cushion(.59,.73);
    const backTilt=new T.Quaternion().setFromEuler(new T.Euler(-.49,a,0,'YXZ'));
    for(const u of [-3.7,-1.8,1.85]){
      const v=d/2+1.06;
      for(const side of [-1,1]){
        b(u+side*.30,.38,v,.051,.056,1.65,woodM);
        for(const end of [-.64,.66])b(u+side*.26,.318,v+end,.041,.14,.044,rail);
        bar(tr(u+side*.29,.40,v+.21),tr(u+side*.29,.77,v+.86),.024,woodM,tubeG);
      }
      for(let i=0;i<9;i++)b(u,.405,v-.70+i*.112,.57,.028,.087,woodM);
      push(seat,linen,tr(u,.453,v-.24),V(1,1,1),a);
      record(back,linen,tr(u,.606,v+.53),V(1,1,1),backTilt);
    }
    for(const [u,v] of [[-w/2-1.05,1.10],[w/2+1.06,1.42]]){
      const radius=1.26,pos=[],uv=[],idx=[];
      for(let ring=0;ring<=6;ring++)for(let i=0;i<=48;i++){
        const theta=i*Math.PI/24,r=ring/6;
        const xx=Math.cos(theta)*radius*r,zz=Math.sin(theta)*radius*r;
        const sag=.365*(1-r**.72)-.052*Math.sin(theta*4)**2*r*r;
        pos.push(...tr(u+xx,2.31+sag,v+zz).toArray());uv.push(xx+.5,zz+.5);
        if(ring<6&&i<48){const k=ring*49+i;idx.push(k,k+1,k+49,k+49,k+1,k+50);}
      }
      const canopy=new T.BufferGeometry();
      canopy.setAttribute('position',new T.Float32BufferAttribute(pos,3));
      canopy.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
      canopy.setIndex(idx);canopy.computeVertexNormals();mesh(canopy,canvas);
      bar(tr(u,.29,v),tr(u,2.711,v),.035,woodM,tubeG);
      for(let i=0;i<8;i++){
        const theta=i*Math.PI/4;
        bar(tr(u,2.61,v),tr(u+Math.cos(theta)*radius,2.29,v+Math.sin(theta)*radius),.017,woodM,tubeG);
      }
      b(u,.284,v,.49,.085,.43,stone);
    }
    return surface;
  }
  const poolWater=buildPool();
  buildPoolConnection({slab,stone,pale});

  function hydroponics(){
    const [x,z,w,d]=[hydroX,hydroZ,hydroW,hydroD];
    const y=grade(x,z);
    const pipes=standard(0xeaece1,{roughness:.4});
    const siding=standard(0xa4a59a,{roughness:.85,side:T.DoubleSide});
    const roofing=standard(0x654b3a,{roughness:.82,metalness:.10});
    const eave=3.05,rise=1.55,overhang=.38;
    const roofRun=d/2+overhang;
    const roofSlope=Math.atan2(rise,roofRun);
    slab(x,y-.06,z,w,.29,d,concretePaver);
    slab(x,y+eave/2,z+d/2,w,eave,.12,siding);
    for(const side of [-1,1]){
      const doorWidth=2.6,wallWidth=(w-doorWidth)/2;
      slab(x+side*(doorWidth+wallWidth)/2,y+eave/2,z-d/2,wallWidth,eave,.12,siding);
      slab(x+side*w/2,y+eave/2,z,.12,eave,d,siding);
      const gable=new T.BufferGeometry().setFromPoints([
        V(x+side*w/2,y+eave,z-d/2),V(x+side*w/2,y+eave,z+d/2),V(x+side*w/2,y+eave+rise,z)
      ]);
      gable.computeVertexNormals();
      mesh(gable,siding);
      const roofRotation=new T.Quaternion().setFromAxisAngle(V(1,0,0),side*roofSlope);
      const roofSpan=Math.hypot(roofRun,rise);
      const roofY=y+eave+rise/2, roofZ=z+side*roofRun/2;
      record(boxG,roofing,V(x,roofY,roofZ),V(w+2*overhang,.13,roofSpan),roofRotation);
      for(let rib=-w/2;rib<=w/2;rib+=.5){
        record(boxG,roofing,V(x+rib,roofY+.083,roofZ),V(.038,.038,roofSpan),roofRotation);
      }
    }
    const doorHeight=2.38;
    slab(x,y+(eave+doorHeight)/2,z-d/2,2.6,eave-doorHeight,.12,siding);
    slab(x,y+eave+rise+.045,z,w+2*overhang,.14,.25,roofing);
    const benchLength=w-4.7, plantCount=Math.floor(benchLength/.32);
    for(const offset of [-d/4,d/4]){
      const r=z+offset;
      for(let k=0;k<3;k++){
        const p=r+(k-1)*.32;
        slab(x,y+.91,p,benchLength,.14,.24,pipes);
        for(let j=0;j<plantCount;j++){
          const tx=x-benchLength/2+(j+.5)*benchLength/plantCount;
          for(let q=0;q<4;q++){
            const a=q*1.57+j;
            push(leafG,foliage,V(tx+Math.cos(a)*.09,y+1.027+rnd(.02,.1),p+Math.sin(a)*.08),V(.16,.20,.21),a,
              new T.Color().setHSL(rnd(.20,.29),rnd(.58,.72),rnd(.27,.46)),false);
          }
        }
      }
      for(const px of [-.43,-.14,.14,.43].map(fraction=>fraction*benchLength)){
        slab(x+px,y+.39,r,.11,.83,.10,greenFrame);
        slab(x+px,y+.76,r,.095,.16,1.06,greenFrame);
      }
    }
    const tank=mesh(new T.CylinderGeometry(.69,.73,1.6,22),greenFrame);
    const tankX=x-w/2+1, tankZ=z+d/2-1;
    tank.position.set(tankX,y+.82,tankZ);
    bar(V(tankX,y+1.50,tankZ),V(tankX+.6,y+1.5,tankZ),.050,pipes,tubeG);
  }
  hydroponics();
  buildFenixWaterTank({mesh,slab,stone,standard});

  const leafTones=[0x3b592c,0x527633,0x678341,0x355932,0x778842,0x869750].map(c=>new T.Color(c));
  function tree(x,z,r,index){
    const h=r*rnd(1.03,1.50)+1.95,base=grade(x,z),fork=V(x+rnd(-.45,.45),base+h*.46,z+rnd(-.35,.40));
    const trunk=V(x,base-.12,z),axis=V(fork.x+.18,base+h*.78,fork.z-.13);
    bar(trunk,fork,h*.038);bar(fork,axis,h*.023);
    const palm=index%31===0||((x>152&&x<182)&&(z>115&&z<140)&&index%2===0);
    if(palm){
      bar(fork,V(x,base+h,z),h*.019);
      for(let j=0;j<11;j++){
        const a=j*Math.PI*2/11,dir=V(Math.cos(a),0,Math.sin(a));
        const start=V(x,base+h,z),end=start.clone().addScaledVector(dir,r*1.32);end.y-=h*.17;
        const mid=start.clone().lerp(end,.46);mid.y+=h*.16;
        bar(start,mid,.031);bar(mid,end,.026);
        for(let i=0;i<22;i++){
          const t=i/22,p=start.clone().lerp(end,t);p.y+=h*.20*Math.sin(Math.PI*t);
          const size=(.20+.59*Math.sin(t*Math.PI))*r*.42;
          for(const s of [-1,1]){
            const q=new T.Quaternion().setFromEuler(new T.Euler(s*.39,-a+s*.80,.11,'YXZ'));
            record(leafG,foliage,p.clone(),V(size*.42,size,size*1.65),q,leafTones[(i+j)%4],true);
          }
        }
      }
      return;
    }
    const angle=rnd(0,6.28),bunches=10,close=(x>89&&x<220&&z>82)||x<68&&z>42&&z<88;
    const count=close?118:69;
    for(let j=0;j<bunches;j++){
      const a=angle+j*2.399,reach=r*rnd(.27,.88),k=j<3?.91:rnd(.58,.79);
      const end=V(x+Math.cos(a)*reach,base+h*k,z+Math.sin(a)*reach);
      const origin=fork.clone().lerp(axis,j<3?.54:rnd(0,.33));
      bar(origin,end,h*rnd(.009,.020));
      const cr=r*rnd(.27,.48);
      for(let i=0;i<count;i++){
        const u=rnd(-1,1),az=rnd(0,6.28),l=Math.cbrt(rng())*cr, rr=Math.sqrt(1-u*u)*l;
        const p=V(end.x+rr*Math.cos(az),end.y+.73*u*l,end.z+rr*Math.sin(az));
        const sz=h*rnd(.034,.071),q=new T.Quaternion().setFromEuler(new T.Euler(rnd(-2,2),rnd(0,6.28),rnd(-1,1)));
        record(leafG,foliage,p,V(sz,sz,sz*1.27),q,leafTones[(index+j+Math.floor(rng()*4))%leafTones.length],true);
      }
    }
  }
  const onRoad=(x,z,padding=0)=>roadPaths.some(([px,pz,r])=>(px-x)**2+(pz-z)**2<(r+padding)**2);
  const inOpenField=(x,z)=>signedDistance(site.LOW_FIELD,x,z)>=0||signedDistance(site.HIGH_FIELD,x,z)>=0;
  const nearHydro=(x,z,padding=0)=>Math.abs(x-hydroX)<hydroW/2+padding&&Math.abs(z-hydroZ)<hydroD/2+padding;
  const [porchX,porchZ,porchWidth,houseDepth,porchAngle]=site.BUILDINGS.C3[0];
  const porchDepth=Math.min(3.55,houseDepth*.35),porchOffset=houseDepth/2+porchDepth/2;
  const porches=[[porchX-porchOffset*Math.sin(-porchAngle*rad),porchZ-porchOffset*Math.cos(-porchAngle*rad),porchWidth+1.1,porchDepth+.6,porchAngle]];
  const hardSurfaces=[...Object.values(site.BUILDINGS).flat(),site.DECK,...porches].map(([x,z,w,d,angle])=>{
    const a=-angle*rad;
    return {x,z,w:w/2,d:d/2,cos:Math.cos(a),sin:Math.sin(a)};
  });
  const nearStructure=(x,z,padding)=>hardSurfaces.some(({x:px,z:pz,w,d,cos,sin})=>{
    const dx=x-px,dz=z-pz;
    return Math.abs(dx*cos-dz*sin)<w+padding&&Math.abs(dx*sin+dz*cos)<d+padding;
  });
  const canPlant=(x,z,padding)=>!onRoad(x,z,padding)&&!inOpenField(x,z)&&!nearHydro(x,z,padding)&&!nearStructure(x,z,padding);
  buildFenixBamboo({bar,push,tubeG,leafG,standard,foliage,onRoad});
  site.TREES.forEach(([x,z,r],i)=>{
    if(inOpenField(x,z)||nearHydro(x,z,r*.65))return;
    if(canPlant(x,z,.50))tree(x,z,r,i);
    else{
      for(const offset of [3.1,-3.1,5.2,-5.2]){
        if(x+offset>2&&x+offset<232&&canPlant(x+offset,z,.64)){tree(x+offset,z,r,i);break;}
      }
    }
  });
  const shrubAreas=[[145,142,10,5],[174,140,4,3],[180,148,3,9],[139,82,9,4],[112,128,12,3],
    [91,121,6,2],[51,80,12,2],[166,122,9,2],[124,153,12,2],[225,103,2,9],[220,96,2,8]];
  for(const [x,z,wx,wz] of shrubAreas){
    for(let i=0;i<13;i++){
      const px=x+rnd(-wx,wx),pz=z+rnd(-wz,wz),height=rnd(.38,1.00),y=grade(px,pz);
      if(!canPlant(px,pz,.60))continue;
      for(let j=0;j<48;j++){
        const a=j*2.399,r=height*Math.sqrt(rng())*.61;
        const q=new T.Quaternion().setFromEuler(new T.Euler(rnd(-1.2,1.2),a,rnd(-1.1,1.1)));
        const size=height*rnd(.18,.32);
        record(leafG,foliage,V(px+Math.cos(a)*r,y+height*rnd(.27,.91),pz+Math.sin(a)*r),V(size,size,size*1.42),q,leafTones[j%5],true);
      }
    }
  }
  const fernColor=photo('fern-color.jpg');
  const fernAlpha=photo('fern-alpha.jpg',1,false);
  const fernNormal=photo('fern-normal.jpg',1,false);
  const fernRough=photo('fern-roughness.jpg',1,false);
  for(const texture of [fernColor,fernAlpha,fernNormal,fernRough]){
    texture.flipY=false;
    texture.wrapS=texture.wrapT=T.ClampToEdgeWrapping;
  }
  const fernMaterial=standard(0xffffff,{map:fernColor,alphaMap:fernAlpha,normalMap:fernNormal,roughnessMap:fernRough,
    alphaTest:.48,alphaToCoverage:true,side:T.DoubleSide,normalScale:new T.Vector2(.52,.52)});
  const fernMeshes=fernGeometry.map(data=>{
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(data.position,3));
    geometry.setAttribute('normal',new T.Float32BufferAttribute(data.normal,3));
    geometry.setAttribute('uv',new T.Float32BufferAttribute(data.uv,2));
    geometry.setIndex(data.index);
    return geometry;
  });
  const fernSites=[[158.5,128.6,1.49],[159.1,129.2,1.18],[157.7,129.7,1.29],[158.5,135.6,1.38],
    [178.0,129.5,1.57],[177.5,128.7,1.18],[178.5,133.6,1.11],[176.9,137.4,1.54],
    [157.3,141.1,1.42],[157.9,141.9,1.28],[232.8,93.8,1.33],[233.4,104.4,1.17],[235.95,104.8,.91]];
  for(const [i,[x,z,s]] of fernSites.entries()){
    push(fernMeshes[i%fernMeshes.length],fernMaterial,V(x,grade(x,z)+.015,z),V(s,s,s),i*1.33);
  }
  const masked=Object.values(site.BUILDINGS).flat().map(([x,z,w,d])=>[x,z,w*.55+2,d*.59+2]);
  masked.push([168,132,8,5],[hydroX,hydroZ,hydroW/2+.5,hydroD/2+.5],[49,64,17,14]);
  const grassTint=[0x688344,0x78964f,0x55723a,0x92a763,0xacaa72,0xb5b67b].map(c=>new T.Color(c));
  for(let i=0;i<12700;i++){
    const x=rnd(0,235),z=rnd(0,190);
    if(harvest(x,z)>rnd(.35,1.08)||masked.some(([px,pz,a,b])=>Math.abs(px-x)<a&&Math.abs(pz-z)<b))continue;
    if(onRoad(x,z))continue;
    const y=grade(x,z),tint=grassTint[i%grassTint.length];
    for(let j=0;j<3;j++){
      const length=rnd(.07,.20);
      push(bladeG,grassBlade,V(x+rnd(-.13,.13),y-.01,z+rnd(-.13,.13)),V(.26,length,length*.63),i*.83+j*2.15,tint,false);
    }
  }

  for(const {geo,mat,matrices,colors,shadow} of batches.values()){
    const inst=new T.InstancedMesh(geo,mat,matrices.length);
    for(let i=0;i<matrices.length;i++){
      inst.setMatrixAt(i,matrices[i]);
      if(colors[i])inst.setColorAt(i,colors[i]);
    }
    inst.castShadow=shadow;inst.receiveShadow=true;siteRoot.add(inst);
  }

  const poolCenter=center(poolX,.38,poolZ);
  const waterMotion=matchMedia('(prefers-reduced-motion: reduce)');
  const waterUniforms=poolWater.material.uniforms;
  let shadowRadius=158,lastWaterFrame=0;
  function light(mode){
    const day=mode==='day';
    sun.color.set(day?'#fff4e8':'#ffe0b5');sun.intensity=day?2.85:2.72;
    sunOffset.set(-111,day?119:84,-80);
    sun.position.copy(sun.target.position).add(sunOffset);
    sky.intensity=day?1.23:1.06;
    scene.backgroundIntensity=day?.91:.78;
    background.set(day?'#c1c7bd':'#bcb8a7');scene.fog.color.copy(background);
    waterUniforms.sunRay.value.copy(sunOffset).normalize();
    renderer.toneMappingExposure=day?1.04:1.02;
    renderer.shadowMap.needsUpdate=true;refresh();
  }
  light('gold');
  function render(camera,target,now=performance.now()){
    const distance=camera.position.distanceTo(target);
    const near=distance<58;
    const poolNear=camera.position.distanceTo(poolCenter)<37&&near;
    if(!dirty&&(!poolNear||waterMotion.matches||now-lastWaterFrame<58))return;
    scene.background=near&&skyTexture?skyTexture:background;
    const requestedRadius=near?42:158;
    if(shadowRadius!==requestedRadius||near&&sun.target.position.distanceTo(target)>3.0){
      shadowRadius=requestedRadius;
      if(near)sun.target.position.copy(target);else sun.target.position.set(0,0,0);
      sun.position.copy(sun.target.position).add(sunOffset);
      sun.shadow.camera.left=sun.shadow.camera.bottom=-shadowRadius;
      sun.shadow.camera.right=sun.shadow.camera.top=shadowRadius;
      sun.shadow.camera.updateProjectionMatrix();
      renderer.shadowMap.needsUpdate=true;
    }
    waterUniforms.planarReflection.value=poolNear?1:0;
    waterUniforms.clock.value=waterMotion.matches?0:now/1000;
    poolWater.userData.refreshReflection=dirty;
    if(poolNear)lastWaterFrame=now;
    renderer.render(scene,camera);
    dirty=false;
  }
  return {renderer,render,refresh,light};
}
