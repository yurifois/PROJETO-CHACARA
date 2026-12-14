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
  }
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
  const tmp=new T.Vector3();
  function updateLabels(){
    if(labelLayer.hidden)return;
    const w=stage.clientWidth,h=stage.clientHeight;
    for(const l of labels){
      tmp.copy(l.pos).project(camera);
      const d=camera.position.distanceTo(l.pos);
      const show=tmp.z<1&&Math.abs(tmp.x)<1.05&&Math.abs(tmp.y)<1.05&&(l.num||(l.cota?d<340:d<190));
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
  function tick(ts){
    const dt=Math.min(64,Math.max(0,ts-last));last=ts;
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
    }else if(mode==='pan')pan(dx,dy);else rotate(dx,dy);
    old.x=ev.clientX;old.y=ev.clientY;
  });
  for(const n of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(n,ev=>{pointers.delete(ev.pointerId);if(!pointers.size){mode=null;canvas.classList.remove('panning');}});
  canvas.addEventListener('auxclick',ev=>ev.preventDefault());
  canvas.addEventListener('mousedown',ev=>{if(ev.button===1)ev.preventDefault();});
  canvas.addEventListener('contextmenu',ev=>ev.preventDefault());
  canvas.addEventListener('wheel',ev=>{ev.preventDefault();
    const delta=ev.deltaMode===1?ev.deltaY*33:ev.deltaY;
    zoom(Math.exp(clamp(delta,-160,160)*.0016),ev.clientX,ev.clientY);},{passive:false});
  canvas.addEventListener('dblclick',ev=>{const p=groundPoint(ev.clientX,ev.clientY);if(p){dest.target.copy(p);dest.dist=Math.max(MIN_DIST,dest.dist*.5);}});
  canvas.addEventListener('keydown',ev=>{
    const a={ArrowLeft:()=>rotate(16,0),ArrowRight:()=>rotate(-16,0),ArrowUp:()=>rotate(0,14),ArrowDown:()=>rotate(0,-14),
      '+':()=>zoom(.8),'=':()=>zoom(.8),'-':()=>zoom(1.25),w:()=>pan(0,40),s:()=>pan(0,-40),a:()=>pan(40,0),d:()=>pan(-40,0),Home:()=>selectView('overview')}[ev.key];
    if(a){ev.preventDefault();a();}
  });

  viewButtons.forEach(b=>b.addEventListener('click',()=>selectView(b.dataset.view)));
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
  window.__fenix={camera,orbit,dest,selectView};
}
