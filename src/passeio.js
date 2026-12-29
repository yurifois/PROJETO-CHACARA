// ---------- passeio realista: imagens renderizadas (Blender/Cycles) ligadas por voos em vídeo ----------
{
  const PARADAS=[
    {id:'aerea',t:'Vista aérea',txt:'A chácara inteira vista de cima. Toque em um dos pontos para voar até lá.'},
    {id:'portao',t:'Portão de entrada',txt:'Entrada em pedra irregular, cerca de tábuas e cerca viva alta dos dois lados.',pin:[9,90],foco:.5},
    {id:'casa1_oeste',t:'Casa 1',txt:'A casa principal, com a varanda envidraçada, o pergolado e os coqueiros na frente.',pin:[19,45],foco:.42},
    {id:'foto604',t:'Piscina',txt:'Piscina de fibra com deck de pedra, chuveirão, espreguiçadeiras e o canteiro de flores.',pin:[29.5,56],foco:.45},
    {id:'horta',t:'Horta hidropônica',txt:'Estufa em túnel com as bancadas da hidroponia por dentro.',pin:[35.2,33],foco:.5},
    {id:'caseiro',t:'Casa do caseiro',txt:'A casa do caseiro, ao lado dos depósitos e cercada pela mata.',pin:[95,38],foco:.45},
    {id:'casas34',t:'Casas 3 e 4',txt:'A casa 3, com a garagem coberta, e a casa 4 logo à direita.',pin:[58.5,38],foco:.45},
    {id:'casa2',t:'Casa 2',txt:'Casa de madeira com varanda voltada para o gramado e quintal murado.',pin:[67.9,62],foco:.3},
  ];
  const VOOS=new Set(/*VOOS*/[]);            // preenchido por package.mjs com os vídeos que existem em public/passeio
  const GIRO=/*GIRO*/0;                       // quantos quadros tem a volta completa (0 = ainda não existe)
  const HORAS={dia:'Dia',tarde:'Entardecer',noite:'Noite'};
  const $=s=>box.querySelector(s),box=document.getElementById('passeio');
  const calmo=matchMedia('(prefers-reduced-motion: reduce)').matches,menor=Math.min(screen.width,screen.height)<600;
  const imgs=[...box.querySelectorAll('.ps-img')],video=$('video'),pinos=$('.ps-pinos');
  let atual=0,hora='dia',frente=0,vez=0,foco=.5,pular=null;
  const url=(i,h=hora)=>`passeio/${PARADAS[i].id}-${h}${menor?'-m':''}.jpg`;
  const carregada=src=>new Promise((ok,erro)=>{const im=new Image();im.onload=()=>ok(src);im.onerror=erro;im.src=src;});

  // a imagem preenche a tela; em tela estreita sobra dos lados e dá para arrastar
  function ajustar(){
    const w=box.clientWidth,h=box.clientHeight,L=Math.max(w,h*16/9),A=L*9/16;if(!w)return;
    const x=-(L-w)*foco,y=-(A-h)/2;
    box.style.setProperty('--px',foco*100+'%');box.classList.toggle('larga',L-w>40);
    [...pinos.children].forEach(b=>{const p=PARADAS[b.dataset.i].pin;b.style.transform=`translate(-50%,-100%) translate(${x+L*p[0]/100}px,${Math.min(y+A*p[1]/100,h-215)}px)`;});
  }
  async function mostrar(i,h,lento){
    const src=await carregada(url(i,h)),n=1-frente;
    imgs[n].style.backgroundImage=`url("${src}")`;
    imgs[n].style.transitionDuration=imgs[frente].style.transitionDuration=lento?'.9s':'.25s';
    void imgs[n].offsetWidth;imgs[n].classList.add('on');imgs[frente].classList.remove('on');frente=n;
  }
  function focar(alvo,ms){
    const de=foco,t0=performance.now(),eu=vez;
    if(!ms||calmo){foco=alvo;ajustar();return;}
    const passo=t=>{if(eu!==vez)return;const u=Math.min(1,(t-t0)/ms),e=u*u*(3-2*u);foco=de+(alvo-de)*e;ajustar();if(u<1)requestAnimationFrame(passo);};
    requestAnimationFrame(passo);
  }
  function rota(a,b){                          // voo direto se existir; senão passa pela vista aérea
    const n=(x,y)=>PARADAS[x].id+'~'+PARADAS[y].id;
    if(VOOS.has(n(a,b)))return [n(a,b)];
    return VOOS.has(n(a,0))&&VOOS.has(n(0,b))?[n(a,0),n(0,b)]:[];
  }
  function voar(nome,eu){
    return new Promise(fim=>{
      let feito=false,guarda;
      const acaba=()=>{if(feito)return;feito=true;clearTimeout(guarda);video.onended=video.onerror=video.onplaying=pular=null;fim();};
      pular=acaba;guarda=setTimeout(acaba,9000); // internet lenta: não deixa a pessoa esperando
      video.onended=video.onerror=acaba;
      video.onplaying=()=>{clearTimeout(guarda);if(eu===vez){video.classList.add('on');box.classList.remove('carregando');}};
      video.src=`passeio/${nome}${menor?'-m':''}.mp4`;video.play().catch(acaba);
    });
  }
  function textos(){
    const p=PARADAS[atual];$('.ps-n').textContent=atual?`${atual} / ${PARADAS.length-1}`:'Chácara Fênix';$('.ps-t').textContent=p.t;$('.ps-txt').textContent=p.txt;
    $('.ps-lista').querySelectorAll('button').forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===atual));if(i===atual)$('.ps-lista').scrollTo({left:b.offsetLeft-($('.ps-lista').clientWidth-b.offsetWidth)/2,behavior:calmo?'auto':'smooth'});});
    box.querySelectorAll('[data-hora]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.hora===hora)));
    box.classList.toggle('no-alto',atual===0);
  }
  async function ir(i){
    if(i===atual||!PARADAS[i])return;
    await giroZero();
    const eu=++vez,de=atual;if(pular)pular();
    const trechos=hora==='dia'&&!calmo?rota(de,i):[];
    atual=i;textos();box.classList.add('voando');
    carregada(url(i)).catch(()=>{});
    const alvo=PARADAS[i].foco??.5;let saltou=false;
    if(trechos.length){
      box.classList.add('carregando');focar(alvo,trechos.length*4500);
      for(const n of trechos){await voar(n,eu);if(eu!==vez)return;if(box.dataset.pular){saltou=true;break;}}
      delete box.dataset.pular;
    }
    try{await mostrar(i,hora,!trechos.length||saltou);}catch{}
    if(eu!==vez)return;
    vez++;foco=alvo;ajustar();
    box.classList.remove('voando','carregando');
    setTimeout(()=>{if(!box.classList.contains('voando')){video.classList.remove('on');video.pause();}},300);
    adiantar();
  }
  function adiantar(){                          // deixa pronto o que a pessoa provavelmente vai pedir em seguida
    if(navigator.connection?.saveData)return;
    const prox=atual%(PARADAS.length-1)+1;
    carregada(url(prox)).catch(()=>{});
    if(hora==='dia'&&!calmo){const n=rota(atual,prox)[0];if(n)fetch(`passeio/${n}${menor?'-m':''}.mp4`).catch(()=>{});}
  }
  async function trocarHora(h){
    if(h===hora||box.classList.contains('voando'))return;
    await giroZero();
    hora=h;textos();const eu=++vez;box.classList.add('carregando');
    try{await mostrar(atual,h,true);}catch{}
    if(eu===vez)box.classList.remove('carregando');
  }
  const pulaVoo=()=>{if(!pular)return;box.dataset.pular='1';pular();};
  async function abrir(){
    if(!box.hidden)return;
    box.hidden=false;document.body.classList.add('passeando');foco=PARADAS[atual].foco??.5;ajustar();textos();
    box.classList.add('carregando');try{await mostrar(atual,hora,false);}catch{}box.classList.remove('carregando');
    $('.ps-fechar').focus({preventScroll:true});adiantar();carregarGiro();
  }
  function fechar(){vez++;if(pular)pular();video.pause();video.classList.remove('on');box.classList.remove('voando','carregando');delete box.dataset.pular;box.hidden=true;document.body.classList.remove('passeando');
    imgs.forEach(e=>e.classList.remove('on'));document.getElementById('open-passeio').focus({preventScroll:true});
    if(location.hash==='#passeio')history.replaceState(null,'',location.pathname);document.dispatchEvent(new Event('passeio-fechou'));}

  PARADAS.forEach((p,i)=>{
    const b=document.createElement('button');b.type='button';b.textContent=p.t;b.addEventListener('click',()=>ir(i));$('.ps-lista').append(b);
    if(p.pin){const q=document.createElement('button');q.type='button';q.className='ps-pino';q.dataset.i=i;q.innerHTML=`<span>${p.t}</span>`;q.addEventListener('click',()=>ir(i));pinos.append(q);}
  });
  for(const [h,t] of Object.entries(HORAS)){const b=document.createElement('button');b.type='button';b.dataset.hora=h;b.textContent=t;b.addEventListener('click',()=>trocarHora(h));$('.ps-horas').append(b);}
  const vizinho=d=>{const n=PARADAS.length-1;return atual?(atual-1+d+n)%n+1:d>0?1:n;};
  $('.ps-ant').addEventListener('click',()=>ir(vizinho(-1)));$('.ps-prox').addEventListener('click',()=>ir(vizinho(1)));
  $('.ps-pular').addEventListener('click',pulaVoo);$('.ps-fechar').addEventListener('click',fechar);
  document.getElementById('open-passeio').addEventListener('click',abrir);
  document.addEventListener('abrir-passeio',e=>{const i=PARADAS.findIndex(p=>p.id===e.detail);if(i>=0)atual=i;abrir();});
  document.addEventListener('keydown',e=>{if(box.hidden)return;
    if(e.key==='Escape')fechar();else if(e.key==='ArrowRight')ir(vizinho(1));else if(e.key==='ArrowLeft')ir(vizinho(-1));else return;e.preventDefault();e.stopPropagation();},true);
  // ---------- girar a vista aérea: volta completa em quadros já renderizados ----------
  const tela=$('canvas'),cx=tela.getContext('2d'),quadros=[];let ang=0,pronto=0,giroOn=false;
  const podeGirar=()=>GIRO&&atual===0&&hora==='dia'&&!box.classList.contains('voando');
  function carregarGiro(){                      // primeiro de 8 em 8, depois preenche: dá para girar cedo mesmo em internet lenta
    if(quadros.length||!GIRO||navigator.connection?.saveData)return;
    const ordem=[];for(const s of [8,4,2,1])for(let k=0;k<GIRO;k+=s)if(!ordem.includes(k))ordem.push(k);
    quadros.length=GIRO;let n=0;
    const prox=()=>{if(n>=ordem.length)return;const k=ordem[n++],im=new Image();im.onload=()=>{quadros[k]=im;pronto++;if(pronto===Math.ceil(GIRO/8))box.classList.add('gira');prox();};im.onerror=prox;im.src=`passeio/giro${menor?'-m':''}/${String(k).padStart(3,'0')}.jpg`;};
    for(let k=0;k<5;k++)prox();
  }
  function desenharGiro(){
    const alvo=((Math.round(ang)%GIRO)+GIRO)%GIRO;let im=null;
    for(let d=0;d<GIRO/2&&!im;d++)im=quadros[(alvo+d)%GIRO]||quadros[(alvo-d+GIRO)%GIRO];
    if(!im)return;if(tela.width!==im.naturalWidth){tela.width=im.naturalWidth;tela.height=im.naturalHeight;}
    cx.drawImage(im,0,0);giroOn=true;tela.classList.add('on');box.classList.toggle('girando',alvo!==0);
  }
  function giroZero(){                          // antes de voar, volta suave ao ponto de partida pelo lado mais curto
    if(!giroOn)return Promise.resolve();
    let de=((ang%GIRO)+GIRO)%GIRO;if(de>GIRO/2)de-=GIRO;const ms=calmo?0:Math.abs(de)*16,t0=performance.now();
    return new Promise(ok=>{const p=t=>{const u=ms?Math.min(1,(t-t0)/ms):1;ang=de*(1-u*u*(3-2*u));desenharGiro();if(u<1)requestAnimationFrame(p);else{ang=0;giroOn=false;tela.classList.remove('on');box.classList.remove('girando');ok();}};requestAnimationFrame(p);});
  }
  let arr=null;const palco=$('.ps-palco');
  palco.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;arr=e.clientX;palco.setPointerCapture(e.pointerId);});
  palco.addEventListener('pointermove',e=>{if(arr===null)return;
    if(podeGirar()&&pronto>=GIRO/8){ang-=(e.clientX-arr)/Math.max(320,box.clientWidth)*GIRO*.55;arr=e.clientX;desenharGiro();return;}
    const sobra=Math.max(box.clientWidth,box.clientHeight*16/9)-box.clientWidth;if(sobra>1){if(box.classList.contains('voando'))return;foco=Math.min(1,Math.max(0,foco-(e.clientX-arr)/sobra));ajustar();}arr=e.clientX;});
  for(const n of ['pointerup','pointercancel'])palco.addEventListener(n,()=>{arr=null;});
  new ResizeObserver(ajustar).observe(box);
  addEventListener('hashchange',()=>{if(location.hash==='#passeio')abrir();});
  if(location.hash==='#passeio')abrir();
}
