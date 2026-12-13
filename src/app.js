const views={
  overview:{target:[120,-24,94],az:.48,tilt:.88,distance:350},
  pool:{target:[168.9,1.25,138.5],az:2.41,tilt:1.49,distance:20.1},
  porch:{target:[168,2.16,139.65],az:-2.82,tilt:1.51,distance:14.7},
  houses:{target:[117,1.35,108],az:.56,tilt:.97,distance:102},
  hydro:{target:[142,2,151],az:2.55,tilt:.98,distance:69},
  relief:{target:[182,-.8,55],az:1.65,tilt:1.10,distance:70},
  service:{target:[50,1.5,61],az:2.52,tilt:1.06,distance:45},
  entry:{target:[234,1.2,99],az:1.13,tilt:1.24,distance:17.5},
};
const stage=document.getElementById('stage');
const loading=document.getElementById('loading');
let model;
try{
  model=createModel(stage);
  runViewer();
}catch(err){
  console.error(err);
  loading.textContent='Não foi possível iniciar o 3D. Abra o arquivo em um navegador com WebGL 2 habilitado.';
}

function runViewer(){
  const camera=new T.PerspectiveCamera(42,1,.16,1200);
  const {renderer,render,refresh,light}=model;
  const canvas=renderer.domElement;
  const viewButtons=[...document.querySelectorAll('[data-view]')];
  let active='overview',lastFrame=0;
  const orbit={az:views.overview.az,tilt:views.overview.tilt,dist:views.overview.distance,target:center(...views.overview.target)};
  const dest={az:orbit.az,tilt:orbit.tilt,dist:orbit.dist,target:orbit.target.clone()};
  const densityMatch=matchMedia('(prefers-reduced-motion: reduce)');
  function applyCamera(){
    const v=orbit;
    camera.position.set(v.target.x+v.dist*Math.sin(v.az)*Math.sin(v.tilt),
      Math.max(v.target.y+v.dist*Math.cos(v.tilt),1.25),v.target.z+v.dist*Math.cos(v.az)*Math.sin(v.tilt));
    camera.lookAt(v.target);
    refresh();
  }
  function overviewDistance(){return Math.max(350,Math.min(710,360/Math.max(.50,camera.aspect*.9)));}
  function fit(){
    const {clientWidth:w,clientHeight:h}=stage;
    if(!w||!h)return;
    camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);
    if(active==='overview'&&dest.dist===orbit.dist)orbit.dist=dest.dist=overviewDistance();
    applyCamera();
  }
  new ResizeObserver(fit).observe(stage);
  fit();
  function selectView(key){
    const data=views[key];if(!data)return;
    active=key;
    dest.target.copy(center(...data.target));
    dest.dist=key==='overview'?overviewDistance():data.distance*Math.max(1,1.04/camera.aspect);
    let delta=((data.az-orbit.az+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;
    dest.az=orbit.az+delta;
    dest.tilt=data.tilt;
    viewButtons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.view===key)));
  }
  function tick(ts){
    const dt=Math.min(64,Math.max(0,ts-lastFrame));lastFrame=ts;
    const k=densityMatch.matches?1:1-Math.exp(-dt/115);
    if(Math.abs(dest.az-orbit.az)>1e-5||Math.abs(dest.tilt-orbit.tilt)>1e-5||Math.abs(dest.dist-orbit.dist)>.002||dest.target.distanceToSquared(orbit.target)>.00002){
      orbit.az+=(dest.az-orbit.az)*k;orbit.tilt+=(dest.tilt-orbit.tilt)*k;
      orbit.dist+=(dest.dist-orbit.dist)*k;orbit.target.lerp(dest.target,k);applyCamera();
    }
    render(camera,orbit.target,ts);
    requestAnimationFrame(tick);
  }
  applyCamera();render(camera,orbit.target);
  stage.dataset.ready='true';loading.hidden=true;
  requestAnimationFrame(tick);

  const pointers=new Map();
  const zoom=factor=>{dest.dist=clamp(dest.dist*factor,4.0,740);};
  const rotate=(dx,dy)=>{dest.az-=dx*.0052;dest.tilt=clamp(dest.tilt-dy*.0046,.19,1.55);};
  function pan(dx,dy){
    const dxWorld=dest.dist*.0016;
    dest.target.x=clamp(dest.target.x-dx*Math.cos(dest.az)*dxWorld-dy*Math.sin(dest.az)*dxWorld,-141,141);
    dest.target.z=clamp(dest.target.z+dx*Math.sin(dest.az)*dxWorld-dy*Math.cos(dest.az)*dxWorld,-124,124);
  }
  canvas.addEventListener('pointerdown',ev=>{
    if(ev.button!==0&&ev.button!==1&&ev.button!==2)return;
    pointers.set(ev.pointerId,[ev.clientX,ev.clientY]);
    canvas.setPointerCapture(ev.pointerId);canvas.focus({preventScroll:true});
  });
  canvas.addEventListener('pointermove',ev=>{
    if(!pointers.has(ev.pointerId))return;
    const old=pointers.get(ev.pointerId),p=[ev.clientX,ev.clientY],dx=p[0]-old[0],dy=p[1]-old[1];
    if(pointers.size===2){
      const other=[...pointers].find(([id])=>id!==ev.pointerId)[1];
      const prev=Math.hypot(old[0]-other[0],old[1]-other[1]);
      const now=Math.hypot(p[0]-other[0],p[1]-other[1]);
      if(prev>3&&now>3)zoom(prev/now);
    }else if(ev.buttons===2||ev.buttons===4||ev.shiftKey){pan(dx,dy);}
    else{rotate(dx,dy);}
    pointers.set(ev.pointerId,p);
  });
  for(const name of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(name,ev=>pointers.delete(ev.pointerId));
  canvas.addEventListener('contextmenu',ev=>ev.preventDefault());
  canvas.addEventListener('wheel',ev=>{ev.preventDefault();zoom(Math.exp(clamp(ev.deltaY,-120,120)*.0024));},{passive:false});
  canvas.addEventListener('keydown',ev=>{
    const action={ArrowLeft:()=>rotate(14,0),ArrowRight:()=>rotate(-14,0),ArrowUp:()=>rotate(0,12),ArrowDown:()=>rotate(0,-12),'+':()=>zoom(.82),'-':()=>zoom(1.22),Home:()=>selectView(active)}[ev.key];
    if(action){ev.preventDefault();action();}
  });
  viewButtons.forEach(button=>button.addEventListener('click',()=>selectView(button.dataset.view)));
  document.querySelector('.wordmark').addEventListener('click',ev=>{ev.preventDefault();selectView('overview');});
  document.getElementById('zoom-in').addEventListener('click',()=>zoom(.78));
  document.getElementById('zoom-out').addEventListener('click',()=>zoom(1.28));
  document.getElementById('reset').addEventListener('click',()=>selectView(active));
  const lights=[...document.querySelectorAll('[data-light]')];
  lights.forEach(button=>button.addEventListener('click',()=>{
    light(button.dataset.light);
    lights.forEach(entry=>entry.setAttribute('aria-pressed',String(button===entry)));
  }));
  const viewer=stage.parentElement;
  const fullscreen=document.getElementById('fullscreen');
  const fullscreenExit=document.getElementById('fullscreen-exit');
  if(!document.fullscreenEnabled)fullscreen.hidden=true;
  fullscreen.addEventListener('click',()=>viewer.requestFullscreen().catch(()=>{}));
  fullscreenExit.addEventListener('click',()=>document.exitFullscreen().catch(()=>{}));
  document.addEventListener('fullscreenchange',()=>{
    if(document.fullscreenElement===viewer)fullscreenExit.focus({preventScroll:true});
    else if(document.activeElement===fullscreenExit||document.activeElement===document.body)fullscreen.focus({preventScroll:true});
  });
  canvas.addEventListener('webglcontextlost',ev=>{
    ev.preventDefault();loading.textContent='O navegador perdeu a conexão com o 3D. Recarregue esta página.';loading.hidden=false;
  });
}
