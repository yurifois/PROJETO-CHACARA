const stage=document.getElementById('stage');
const loading=document.getElementById('loading');
let model;
try{
  model=createModel(stage);
  runViewer();
}catch(err){
  console.error(err);
  loading.textContent='Não foi possível iniciar o 3D. Abra a página em um navegador com WebGL 2 habilitado.';
}

function runViewer(){
  const camera=new T.PerspectiveCamera(40,1,.3,4000);
  const {renderer,render,light,setContext,groundY,north}=model;
  const canvas=renderer.domElement;
  const viewButtons=[...document.querySelectorAll('[data-view]')];
  const compass=document.getElementById('compass-needle');
  const MIN_DIST=6,MAX_DIST=900;

  const orbit={az:0,tilt:.8,dist:300,target:new T.Vector3()};
  const dest={az:0,tilt:.8,dist:300,target:new T.Vector3()};
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');

  function place(v){
    camera.position.set(v.target.x+v.dist*Math.sin(v.az)*Math.sin(v.tilt),
      v.target.y+v.dist*Math.cos(v.tilt),v.target.z+v.dist*Math.cos(v.az)*Math.sin(v.tilt));
    const floor=groundY(camera.position.x,camera.position.z)+1.6;
    if(camera.position.y<floor)camera.position.y=floor;
    camera.lookAt(v.target);
  }
  function fit(){
    const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;
    camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);
  }
  new ResizeObserver(fit).observe(stage);fit();

  function selectView(key,instant=false){
    const v=VIEWS[key];if(!v)return;
    const narrow=clamp(1.25/camera.aspect,1,1.7);
    dest.target.set(v.target[0],groundY(v.target[0],v.target[2])+v.target[1]-(key==='overview'||key==='top'||key==='desnivel'?2.5:0),v.target[2]);
    dest.dist=v.dist*narrow;
    const delta=((v.az-orbit.az+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;
    dest.az=orbit.az+delta;dest.tilt=v.tilt;
    if(instant){orbit.az=dest.az;orbit.tilt=dest.tilt;orbit.dist=dest.dist;orbit.target.copy(dest.target);}
    viewButtons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===key)));
    cutaway=key==='casa2planta';model.setCutaway(cutaway);
  }
  let cutaway=false;
  selectView('overview',true);

  // ---------- rótulos ----------
  const labelLayer=document.getElementById('labels');
  const labels=LABELS.map(l=>{
    const el=document.createElement('div');el.className='label'+(l.n?' numbered':'')+(l.cota?' cota':'');
    const y=groundY(l.p[0],l.p[1]);
    if(l.cota)el.innerHTML=`<span>cota +${Math.max(0,y-SLOPE.bottom).toFixed(1).replace('.',',')} m</span>`;
    else el.innerHTML=(l.n?`<b>${l.n}</b>`:'')+`<span>${l.t}</span>`;
    labelLayer.append(el);
    return {el,pos:new T.Vector3(l.p[0],y+l.h,l.p[1]),num:!!l.n,cota:!!l.cota};
  });
  // cômodos da casa 2 (planta baixa): só aparecem no modo "por dentro"
  {const h=HOUSES.find(x=>x.plan),r=h.rot*DEG,c=Math.cos(r),s=Math.sin(r);
   for(const rm of h.plan.rooms){
     const x=h.c[0]+rm.p[0]*c+rm.p[1]*s,z=h.c[1]-rm.p[0]*s+rm.p[1]*c;
     const el=document.createElement('div');el.className='label room';el.innerHTML=`<span>${rm.n}</span>`;labelLayer.append(el);
     labels.push({el,pos:new T.Vector3(x,groundY(x,z)+.4,z),room:true});}}
  const tmp=new T.Vector3();
  let updateLabels=function(){
    if(labelLayer.hidden)return;
    const w=stage.clientWidth,h=stage.clientHeight;
    for(const l of labels){
      tmp.copy(l.pos).project(camera);
      const d=camera.position.distanceTo(l.pos);
      const show=tmp.z<1&&Math.abs(tmp.x)<1.05&&Math.abs(tmp.y)<1.05&&(l.room?cutaway&&d<90:!cutaway&&(l.num||(l.cota?d<340:d<190)));
      l.el.style.opacity=show?'1':'0';
      if(show)l.el.style.transform=`translate(-50%,-100%) translate(${(tmp.x*.5+.5)*w}px,${(-tmp.y*.5+.5)*h}px)`;
    }
  }

  // ---------- bússola ----------
  function updateCompass(){
    const fx=-Math.sin(orbit.az),fz=-Math.cos(orbit.az),rx=Math.cos(orbit.az),rz=-Math.sin(orbit.az);
    const nx=north.x*rx+north.z*rz,ny=north.x*fx+north.z*fz;
    compass.style.transform=`rotate(${Math.atan2(nx,ny)}rad)`;
  }

  let last=0;
  // ---------- modo caminhar: câmera na altura dos olhos, WASD/setas ou botões, arrastar para olhar ----------
  const walk={on:false,x:0,z:0,yaw:0,pitch:0,keys:new Set(),hold:null};
  const walkBox=document.getElementById('walk-pad'),walkBtn=document.getElementById('toggle-walk');
  const ray=new T.Raycaster();
  function blocked(x,z,nx,nz){
    if(!model.solids.length)return false;
    const y=groundY(x,z)+1.1,d=Math.hypot(nx-x,nz-z);if(d<1e-4)return false;
    ray.set(new T.Vector3(x,y,z),new T.Vector3((nx-x)/d,0,(nz-z)/d));ray.far=d+.45;
    return ray.intersectObjects(model.solids,true).some(h=>!/agua|tela|plastico/.test(h.object.material.name||''));
  }
  function setWalk(on){
    walk.on=on;walkBtn.setAttribute('aria-pressed',String(on));walkBox.hidden=!on;stage.classList.toggle('walking',on);
    labelLayer.style.display=on?'none':'';pinLayer.style.display=on?'none':'';
    if(on){const t=orbit.target;walk.x=camera.position.x;walk.z=camera.position.z;
      // começa no chão, alguns metros antes do ponto que estava no centro da tela
      const dx=walk.x-t.x,dz=walk.z-t.z,d=Math.hypot(dx,dz)||1;walk.x=t.x+dx/d*Math.min(d,14);walk.z=t.z+dz/d*Math.min(d,14);
      walk.yaw=Math.atan2(t.x-walk.x,t.z-walk.z);walk.pitch=-.05;}
    else{const f=dirOf();dest.target.set(walk.x+f.x*12,groundY(walk.x,walk.z),walk.z+f.z*12);dest.dist=40;dest.tilt=1.05;dest.az=walk.yaw+Math.PI;
      orbit.target.copy(dest.target);orbit.dist=dest.dist;orbit.tilt=dest.tilt;orbit.az=dest.az;}
  }
  const dirOf=()=>({x:Math.sin(walk.yaw),z:Math.cos(walk.yaw)});
  walkBtn.addEventListener('click',()=>{if(tour.on){setTour(false);return;}setWalk(!walk.on);});
  document.addEventListener('keydown',e=>{if(!walk.on||e.target.closest?.('input,textarea'))return;
    const k=e.key.toLowerCase();if(['w','a','s','d','arrowup','arrowdown','arrowleft','arrowright','shift'].includes(k)){walk.keys.add(k);e.preventDefault();}
    if(k==='escape'){if(tour.on)setTour(false);else setWalk(false);}});
  document.addEventListener('keyup',e=>walk.keys.delete(e.key.toLowerCase()));
  walkBox.querySelectorAll('[data-move]').forEach(b=>{
    const start=e=>{e.preventDefault();walk.hold=b.dataset.move;},stop=()=>{walk.hold=null;};
    b.addEventListener('pointerdown',start);for(const n of ['pointerup','pointerleave','pointercancel'])b.addEventListener(n,stop);});
  walkBox.querySelector('[data-exit]').addEventListener('click',()=>setWalk(false));
  function stepWalk(dt){
    const K=walk.keys,h=walk.hold;let f=0,r=0,turn=0;
    if(K.has('w')||K.has('arrowup')||h==='f')f+=1;if(K.has('s')||K.has('arrowdown')||h==='b')f-=1;
    if(K.has('d')||h==='r')r+=1;if(K.has('a')||h==='l')r-=1;
    if(K.has('arrowleft')||h==='tl')turn+=1;if(K.has('arrowright')||h==='tr')turn-=1;
    walk.yaw+=turn*dt*.0018;
    const sp=(K.has('shift')?6:2.6)*dt/1000,d=dirOf();
    const nx=walk.x+(d.x*f-d.z*r)*sp,nz=walk.z+(d.z*f+d.x*r)*sp;
    if((f||r)&&!blocked(walk.x,walk.z,nx,nz)){walk.x=clamp(nx,-420,420);walk.z=clamp(nz,-420,420);}
    const eye=groundY(walk.x,walk.z)+1.65;
    camera.position.set(walk.x,eye,walk.z);
    camera.lookAt(walk.x+Math.sin(walk.yaw)*Math.cos(walk.pitch),eye+Math.sin(walk.pitch),walk.z+Math.cos(walk.yaw)*Math.cos(walk.pitch));
  }
  // ---------- tour virtual: caminhada guiada pelo terreno todo (TOUR em data.js), com paradas comentadas ----------
  const tour={on:false,idx:0,target:0,playing:false,curve:null,len:0,s:0,dwell:0,speed:1,lastDrag:0,arrived:false};
  const tourBox=document.getElementById('tour'),tourBtn=document.getElementById('open-tour'),fade=document.getElementById('tour-fade');
  const tq=sel=>tourBox.querySelector(sel);
  const tourList=tq('.tour-list');
  TOUR.forEach((st,i)=>{const b=document.createElement('button');b.type='button';b.textContent=(i+1)+'. '+st.t;
    b.addEventListener('click',()=>{jumpTo(i);tourList.hidden=true;});tourList.appendChild(b);});
  const yawTo=(x,z,[lx,lz])=>Math.atan2(lx-x,lz-z);
  function angDiff(a,b){let d=(b-a)%(Math.PI*2);if(d>Math.PI)d-=Math.PI*2;if(d<-Math.PI)d+=Math.PI*2;return d;}
  function showStop(){
    const st=TOUR[tour.target],moving=tour.curve&&!tour.arrived;
    tq('.tour-n').textContent=(tour.target+1)+' / '+TOUR.length;
    tq('.tour-t').textContent=(moving?'A caminho: ':'')+st.t;
    tq('.tour-txt').textContent=st.txt;
    tq('[data-t="play"]').textContent=tour.playing?'❚❚ Pausar':'▶ '+(tour.arrived&&tour.idx===TOUR.length-1?'Recomeçar':'Continuar');
    tq('[data-t="play"]').setAttribute('aria-pressed',String(tour.playing));
    [...tourList.children].forEach((b,i)=>b.setAttribute('aria-current',String(i===tour.target)));
  }
  function legTo(i,fromStart){
    const st=TOUR[i],pts=[[walk.x,walk.z]];
    let via=st.via||[];
    if(!fromStart){ // retomando de um ponto qualquer: segue só o resto do caminho
      let best=-1,bd=1e9;via.forEach(([x,z],k)=>{const d=Math.hypot(x-walk.x,z-walk.z);if(d<bd){bd=d;best=k;}});
      if(best>=0){const [bx,bz]=via[best],[nx,nz]=via[best+1]||st.p;
        // se o ponto mais perto já ficou para trás, pula ele
        if(Math.hypot(nx-walk.x,nz-walk.z)<Math.hypot(nx-bx,nz-bz))best++;via=via.slice(best);}
    }
    for(const v of via)pts.push(v);pts.push(st.p);
    const clean=pts.filter((q,k)=>k===0||Math.hypot(q[0]-pts[k-1][0],q[1]-pts[k-1][1])>.5);
    if(clean.length<2){arrive(i);return;}
    tour.curve=new T.CatmullRomCurve3(clean.map(([x,z])=>new T.Vector3(x,0,z)),false,'centripetal');
    tour.len=tour.curve.getLength();tour.s=0;tour.target=i;tour.arrived=false;showStop();
  }
  function arrive(i){tour.idx=tour.target=i;tour.arrived=true;tour.curve=null;tour.dwell=0;showStop();}
  function placeStop(i){const st=TOUR[i];tour.snap=true;walk.x=st.p[0];walk.z=st.p[1];walk.yaw=yawTo(walk.x,walk.z,st.look);walk.pitch=st.pitch||0;}
  function jumpTo(i){
    fade.classList.add('on');
    setTimeout(()=>{placeStop(i);arrive(i);fade.classList.remove('on');},260);
  }
  function setTour(on){
    tour.on=on;tourBox.hidden=!on;tourList.hidden=true;stage.closest('.viewer').classList.toggle('touring',on);
    if(on){if(!walk.on)setWalk(true);walkBox.hidden=true;placeStop(0);arrive(0);tour.playing=true;showStop();}
    else{tour.playing=false;tour.curve=null;if(walk.on)setWalk(false);}
  }
  tourBtn.addEventListener('click',()=>setTour(!tour.on));
  tq('[data-t="exit"]').addEventListener('click',()=>setTour(false));
  tq('[data-t="prev"]').addEventListener('click',()=>jumpTo(Math.max(0,tour.target-(tour.arrived?1:0)-(tour.arrived?0:1))));
  tq('[data-t="next"]').addEventListener('click',()=>jumpTo(Math.min(TOUR.length-1,tour.arrived?tour.idx+1:tour.target)));
  tq('[data-t="list"]').addEventListener('click',()=>{tourList.hidden=!tourList.hidden;});
  tq('[data-t="play"]').addEventListener('click',()=>{
    tour.playing=!tour.playing;
    if(tour.playing&&tour.arrived&&tour.idx===TOUR.length-1){placeStop(0);arrive(0);}
    else if(tour.playing&&!tour.arrived&&!tour.curve)legTo(tour.target,false);
    showStop();});
  const spBtn=tq('[data-t="speed"]');
  spBtn.addEventListener('click',()=>{tour.speed=tour.speed===1?2:tour.speed===2?4:1;spBtn.textContent=tour.speed+'×';});
  function stepTour(dt){
    const manual=walk.keys.size||walk.hold;
    if(manual){ // a pessoa assumiu o controle: anda livre e o tour espera
      if(tour.curve&&!tour.arrived){tour.curve=null;}
      if(tour.playing){tour.playing=false;showStop();}
      stepWalk(dt);return;}
    const sec=dt/1000,dragging=performance.now()-tour.lastDrag<1800;
    if(tour.playing&&tour.curve){
      tour.s=Math.min(tour.len,tour.s+3.2*tour.speed*sec);
      const u=tour.s/tour.len,pnt=tour.curve.getPointAt(u),tan=tour.curve.getTangentAt(u);
      walk.x=pnt.x;walk.z=pnt.z;
      const st=TOUR[tour.target],left=tour.len-tour.s;
      let want=Math.atan2(tan.x,tan.z);
      if(left<10)want+=angDiff(want,yawTo(walk.x,walk.z,st.look))*(1-left/10);
      if(!dragging){walk.yaw+=angDiff(walk.yaw,want)*Math.min(1,sec*2.2);walk.pitch+=(-.04-walk.pitch)*Math.min(1,sec*2);}
      if(tour.s>=tour.len)arrive(tour.target);
    }else if(tour.arrived&&!dragging){
      const st=TOUR[tour.idx];
      walk.yaw+=angDiff(walk.yaw,yawTo(walk.x,walk.z,st.look))*Math.min(1,sec*2.5);
      walk.pitch+=((st.pitch||0)-walk.pitch)*Math.min(1,sec*2.5);
    }
    if(tour.playing&&tour.arrived){
      tour.dwell+=sec*tour.speed;
      if(tour.dwell>6&&tour.idx<TOUR.length-1)legTo(tour.idx+1,true);
      else if(tour.dwell>6){tour.playing=false;showStop();}
    }
    const eye=groundY(walk.x,walk.z)+1.65;
    camera.position.set(walk.x,tour.snap?eye:camera.position.y+(eye-camera.position.y)*Math.min(1,sec*6),walk.z);tour.snap=false;
    const y=camera.position.y;
    camera.lookAt(walk.x+Math.sin(walk.yaw)*Math.cos(walk.pitch),y+Math.sin(walk.pitch),walk.z+Math.cos(walk.yaw)*Math.cos(walk.pitch));
  }

  function tick(ts){
    const dt=Math.min(64,Math.max(0,ts-last));last=ts;
    if(walk.on){camera.fov!==62&&(camera.fov=62,camera.updateProjectionMatrix());tour.on?stepTour(dt):stepWalk(dt);updateLabels();updateCompass();render(camera,ts);requestAnimationFrame(tick);return;}
    if(camera.fov!==40){camera.fov=40;camera.updateProjectionMatrix();}
    const k=reduce.matches?1:1-Math.exp(-dt/110);
    orbit.az+=(dest.az-orbit.az)*k;orbit.tilt+=(dest.tilt-orbit.tilt)*k;
    orbit.dist+=(dest.dist-orbit.dist)*k;orbit.target.lerp(dest.target,k);
    place(orbit);updateLabels();updateCompass();
    render(camera,ts);
    requestAnimationFrame(tick);
  }
  place(orbit);render(camera,0);
  stage.dataset.ready='true';loading.hidden=true;
  requestAnimationFrame(tick);

  // ---------- controles: girar, aproximar no cursor, arrastar ----------
  const raycaster=new T.Raycaster(),ndc=new T.Vector2();
  function groundPoint(clientX,clientY){
    const r=canvas.getBoundingClientRect();
    ndc.set((clientX-r.left)/r.width*2-1,-(clientY-r.top)/r.height*2+1);
    raycaster.setFromCamera(ndc,camera);
    const o=raycaster.ray.origin,d=raycaster.ray.direction;
    if(d.y>-.02)return null;
    let t=(dest.target.y-o.y)/d.y;
    for(let i=0;i<4;i++){const p=o.clone().addScaledVector(d,t);t=(groundY(p.x,p.z)-o.y)/d.y;}
    return o.clone().addScaledVector(d,t);
  }
  const clampTarget=()=>{dest.target.x=clamp(dest.target.x,-420,420);dest.target.z=clamp(dest.target.z,-420,420);
    dest.target.y=groundY(dest.target.x,dest.target.z);};
  function zoom(factor,clientX,clientY){
    const nd=clamp(dest.dist*factor,MIN_DIST,MAX_DIST),real=nd/dest.dist;
    if(clientX!==undefined){
      const p=groundPoint(clientX,clientY);
      if(p){dest.target.lerp(p,1-real);clampTarget();}
    }
    dest.dist=nd;
  }
  const rotate=(dx,dy)=>{dest.az-=dx*.0055;dest.tilt=clamp(dest.tilt-dy*.0045,.02,1.42);};
  function pan(dx,dy){
    const s=2*dest.dist*Math.tan(camera.fov*Math.PI/360)/Math.max(200,stage.clientHeight);
    const rx=Math.cos(dest.az),rz=-Math.sin(dest.az),fx=-Math.sin(dest.az),fz=-Math.cos(dest.az);
    dest.target.x+=(-dx*rx+dy*fx)*s;dest.target.z+=(-dx*rz+dy*fz)*s;clampTarget();
  }
  const pointers=new Map();let mode=null;
  canvas.addEventListener('pointerdown',ev=>{
    pointers.set(ev.pointerId,{x:ev.clientX,y:ev.clientY});
    mode=(ev.button===1||ev.button===2||ev.shiftKey||ev.ctrlKey)?'pan':'rotate';
    try{canvas.setPointerCapture(ev.pointerId);}catch{}
    canvas.focus({preventScroll:true});
    if(ev.button===1)ev.preventDefault();
    canvas.classList.toggle('panning',mode==='pan');
  });
  canvas.addEventListener('pointermove',ev=>{
    const old=pointers.get(ev.pointerId);if(!old)return;
    const dx=ev.clientX-old.x,dy=ev.clientY-old.y;
    if(pointers.size===2){
      const other=[...pointers].find(([id])=>id!==ev.pointerId)[1];
      const prev=Math.hypot(old.x-other.x,old.y-other.y),now=Math.hypot(ev.clientX-other.x,ev.clientY-other.y);
      if(prev>3&&now>3)zoom(prev/now,(ev.clientX+other.x)/2,(ev.clientY+other.y)/2);
      pan(dx/2,dy/2);
    }else if(walk.on){tour.lastDrag=performance.now();walk.yaw-=dx*.004;walk.pitch=clamp(walk.pitch-dy*.004,-1.2,1.2);}
    else if(mode==='pan')pan(dx,dy);else rotate(dx,dy);
    old.x=ev.clientX;old.y=ev.clientY;
  });
  for(const n of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(n,ev=>{pointers.delete(ev.pointerId);if(!pointers.size){mode=null;canvas.classList.remove('panning');}});
  canvas.addEventListener('auxclick',ev=>ev.preventDefault());
  canvas.addEventListener('mousedown',ev=>{if(ev.button===1)ev.preventDefault();});
  canvas.addEventListener('contextmenu',ev=>ev.preventDefault());
  canvas.addEventListener('wheel',ev=>{ev.preventDefault();if(walk.on){const d=dirOf(),st=clamp(-ev.deltaY*.01,-2,2);const nx=walk.x+d.x*st,nz=walk.z+d.z*st;if(!blocked(walk.x,walk.z,nx,nz)){walk.x=nx;walk.z=nz;}return;}
    const delta=ev.deltaMode===1?ev.deltaY*33:ev.deltaY;
    zoom(Math.exp(clamp(delta,-160,160)*.0016),ev.clientX,ev.clientY);},{passive:false});
  canvas.addEventListener('dblclick',ev=>{const p=groundPoint(ev.clientX,ev.clientY);if(p){dest.target.copy(p);dest.dist=Math.max(MIN_DIST,dest.dist*.5);}});
  canvas.addEventListener('keydown',ev=>{if(walk.on)return;
    const a={ArrowLeft:()=>rotate(16,0),ArrowRight:()=>rotate(-16,0),ArrowUp:()=>rotate(0,14),ArrowDown:()=>rotate(0,-14),
      '+':()=>zoom(.8),'=':()=>zoom(.8),'-':()=>zoom(1.25),w:()=>pan(0,40),s:()=>pan(0,-40),a:()=>pan(40,0),d:()=>pan(-40,0),Home:()=>selectView('overview')}[ev.key];
    if(a){ev.preventDefault();a();}
  });

  viewButtons.forEach(b=>b.addEventListener('click',()=>{if(tour.on)setTour(false);if(walk.on)setWalk(false);selectView(b.dataset.view);}));
  document.querySelector('.wordmark').addEventListener('click',ev=>{ev.preventDefault();selectView('overview');});
  document.getElementById('zoom-in').addEventListener('click',()=>zoom(.72));
  document.getElementById('zoom-out').addEventListener('click',()=>zoom(1.38));
  document.getElementById('reset').addEventListener('click',()=>selectView('overview'));
  const lights=[...document.querySelectorAll('[data-light]')];
  lights.forEach(b=>b.addEventListener('click',()=>{light(b.dataset.light);lights.forEach(e=>e.setAttribute('aria-pressed',String(e===b)));}));
  const satBtn=document.getElementById('toggle-sat');
  satBtn.addEventListener('click',()=>{const on=satBtn.getAttribute('aria-pressed')!=='true';satBtn.setAttribute('aria-pressed',String(on));setContext(on);
    document.getElementById('attribution').hidden=!on;});
  const labBtn=document.getElementById('toggle-labels');
  labBtn.addEventListener('click',()=>{const on=labBtn.getAttribute('aria-pressed')!=='true';labBtn.setAttribute('aria-pressed',String(on));labelLayer.hidden=!on;});

  const viewer=stage.parentElement;
  const fs=document.getElementById('fullscreen'),fsExit=document.getElementById('fullscreen-exit');
  if(!document.fullscreenEnabled)fs.hidden=true;
  fs.addEventListener('click',()=>viewer.requestFullscreen().catch(()=>{}));
  fsExit.addEventListener('click',()=>document.exitFullscreen().catch(()=>{}));
  canvas.addEventListener('webglcontextlost',ev=>{ev.preventDefault();loading.textContent='O navegador perdeu a conexão com o 3D. Recarregue a página.';loading.hidden=false;});
  // ---------- visita 360°: panoramas renderizados na Unreal Engine 5 ----------
  const pinLayer=document.getElementById('pins');
  const pins=PANOS.map(p=>{
    const b=document.createElement('button');b.type='button';b.className='pin';
    b.innerHTML=`<b>360°</b><span>${p.t}</span>`;b.title=`Ver ${p.t} em 360°`;
    b.addEventListener('click',()=>openPano(p.id));pinLayer.append(b);
    const y=p.h>5?groundY(p.x,p.z)+Math.min(p.h,22):groundY(p.x,p.z)+4;
    return {el:b,pos:new T.Vector3(p.x,y,p.z),drone:p.h>5};
  });
  const tmp2=new T.Vector3();
  function updatePins(){
    if(pinLayer.hidden)return;
    const w=stage.clientWidth,h=stage.clientHeight;
    for(const p of pins){
      tmp2.copy(p.pos).project(camera);
      const d=camera.position.distanceTo(p.pos);
      const show=!p.drone&&tmp2.z<1&&Math.abs(tmp2.x)<1&&Math.abs(tmp2.y)<1&&d<260; // drones ficam só na lista da visita
      p.el.style.visibility=show?'visible':'hidden';
      if(show)p.el.style.transform=`translate(-50%,-100%) translate(${(tmp2.x*.5+.5)*w}px,${(-tmp2.y*.5+.5)*h}px)`;
    }
  }
  const panoBox=document.getElementById('pano'),panoList=document.getElementById('pano-list');
  PANOS.forEach(p=>{const b=document.createElement('button');b.type='button';b.dataset.pano=p.id;b.textContent=p.t;
    b.addEventListener('click',()=>openPano(p.id));panoList.append(b);});
  const big=renderer.capabilities.maxTextureSize>=8192&&!matchMedia('(pointer: coarse)').matches;
  let pv=null;
  function panoViewer(){
    const r=new T.WebGLRenderer({antialias:false});r.setPixelRatio(Math.min(devicePixelRatio,2));
    r.outputColorSpace=T.SRGBColorSpace;
    document.getElementById('pano-stage').append(r.domElement);
    const sc=new T.Scene(),cam=new T.PerspectiveCamera(75,1,.1,100);
    const mat=new T.MeshBasicMaterial({side:T.DoubleSide});
    sc.add(new T.Mesh(new T.SphereGeometry(50,96,64).scale(-1,1,1),mat));
    const st={lon:0,lat:0,fov:75,open:false};
    const fitP=()=>{const w=panoBox.clientWidth,h=panoBox.clientHeight;if(!w)return;cam.aspect=w/h;cam.updateProjectionMatrix();r.setSize(w,h,false);};
    new ResizeObserver(fitP).observe(panoBox);
    const draw=()=>{if(!st.open)return;cam.fov=st.fov;cam.updateProjectionMatrix();
      const th=Math.PI/2-st.lat;cam.lookAt(Math.cos(st.lon)*Math.sin(th),Math.cos(th),Math.sin(st.lon)*Math.sin(th));
      r.render(sc,cam);requestAnimationFrame(draw);};
    const cv=r.domElement,pts=new Map();
    cv.addEventListener('pointerdown',e=>{pts.set(e.pointerId,{x:e.clientX,y:e.clientY});cv.setPointerCapture(e.pointerId);});
    cv.addEventListener('pointermove',e=>{const o=pts.get(e.pointerId);if(!o)return;
      const k=st.fov/75*.0042;st.lon-=(e.clientX-o.x)*k;st.lat=clamp(st.lat+(e.clientY-o.y)*k,-1.45,1.45);o.x=e.clientX;o.y=e.clientY;});
    for(const n of ['pointerup','pointercancel'])cv.addEventListener(n,e=>pts.delete(e.pointerId));
    cv.addEventListener('wheel',e=>{e.preventDefault();st.fov=clamp(st.fov*Math.exp(clamp(e.deltaY,-120,120)*.0012),30,95);},{passive:false});
    const loader=new T.TextureLoader();
    return {st,fitP,draw,load(url,done){loader.load(url,t=>{t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;
      if(mat.map)mat.map.dispose();mat.map=t;mat.needsUpdate=true;done();});}};
  }
  function openPano(id){
    const p=PANOS.find(q=>q.id===id);if(!p)return;
    pv=pv||panoViewer();
    panoBox.hidden=false;pv.st.open=true;pv.fitP();
    document.getElementById('pano-title').textContent=p.t;
    const msg=document.getElementById('pano-loading');msg.hidden=false;
    panoList.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pano===id)));
    pv.load(`pano/${id}${big?'':'-4k'}.jpg`,()=>{msg.hidden=true;});
    // u = 0,5 da imagem olha para +x da maquete; u cresce para +z
    pv.st.lon=Math.atan2(p.look[1]-p.z,p.look[0]-p.x)+Math.PI;pv.st.lat=p.h>5?-.5:0;pv.st.fov=75;
    requestAnimationFrame(pv.draw);
  }
  function closePano(){if(pv)pv.st.open=false;panoBox.hidden=true;}
  document.getElementById('pano-close').addEventListener('click',closePano);
  document.addEventListener('keydown',e=>{if(e.key==='Escape'){closePano();closeFilm();}});
  document.getElementById('open-pano').addEventListener('click',()=>openPano(PANOS[0].id));

  // ---------- filme ----------
  const film=document.getElementById('film'),video=film.querySelector('video');
  function closeFilm(){video.pause();film.hidden=true;}
  document.getElementById('open-film').addEventListener('click',()=>{film.hidden=false;if(!video.src)video.src='filme.mp4';video.play().catch(()=>{});});
  document.getElementById('film-close').addEventListener('click',closeFilm);

  const _lab=updateLabels;updateLabels=()=>{_lab();updatePins();};
  labBtn.addEventListener('click',()=>{pinLayer.hidden=labelLayer.hidden;});
  window.__fenix={camera,orbit,dest,selectView,openPano,tour,walk,solids:model.solids,groundY};
}

