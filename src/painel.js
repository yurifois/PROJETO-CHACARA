// ---------- apresentação: abertura, lugares em cartões, ficha de cada lugar e marcas sobre a maquete ----------
// p = onde a marca toca o chão; h = altura da marca; perto = partes que aparecem quando a pessoa está nesse lugar
const LUGARES=[
  {id:'overview',n:'Visão geral',t:'A chácara inteira',txt:'Do portão de entrada, a estrada passa pela casa principal, cruza o gramado e chega à mata dos fundos.',
   fatos:[['Terreno','248 × 204 m'],['Área','5 hectares'],['Casas','4 e a do caseiro'],['Desnível','5,1 m']],acoes:[['vista','desnivel','lado','Ver o desnível']]},
  {id:'casa1',n:'Casa 1',t:'Casa 1',txt:'A casa principal, de madeira com barrado de tijolo. Fica no ponto mais alto, sobre um platô com mureta de pedra e canteiro de flores.',
   fatos:[['Telhado','cerca de 240 m²'],['Tem','varanda envidraçada, garagem e lavanderia']],p:[-53,-57],h:6.5,passeio:'casa1_oeste',
   perto:[['Lavanderia',-39,-58,4.4],['Pergolado',-64.5,-69.2,3.2],['Garagem',-48.6,-65,3.6],['Caixa-d’água',-44,-82.5,9.8]]},
  {id:'piscina',n:'Piscina',t:'Piscina',txt:'Piscina de fibra com deck de pedra, chuveirão e espreguiçadeiras, entre os coqueiros e a casa 1.',
   fatos:[['Água','7,5 × 3,6 m'],['Deck','pedra, em volta toda']],p:[-55,-40.6],h:1.4,passeio:'foto604',menor:1},
  {id:'horta',n:'Horta',t:'Horta hidropônica',txt:'Estufa em arco, com lona em cima, tela de sombra nas laterais e canteiros suspensos de madeira por dentro.',
   fatos:[['Estufa','26 × 9 m'],['Altura','3,5 m']],p:[-10.7,-70.7],h:4.2,passeio:'horta'},
  {id:'casas34',n:'Casas 3 e 4',t:'Casas 3 e 4',txt:'Duas casas vizinhas. A casa 3 tem garagem embutida; a casa 4, verde-clara, tem lavanderia coberta. A churrasqueira fica ao lado.',
   fatos:[['Telhado da 3','cerca de 250 m²'],['Telhado da 4','cerca de 115 m²']],p:[9,-19.5],h:5.6,passeio:'casas34',acoes:[['vista','garagem','dir','Ver a garagem']],
   perto:[['Casa 3',1,-19.5,5.2],['Casa 4',22,-18.7,4.8],['Churrasqueira',-11.8,-33.4,3.6],['Lavanderia',13.7,-26.3,5]]},
  {id:'casa2',n:'Casa 2',t:'Casa 2',txt:'Casa comprida de madeira, com varanda voltada para o gramado, garagem na ala leste e quintal murado.',
   fatos:[['Tem','suíte, quartos, sala, cozinha e escritório'],['Telhado','cerca de 220 m²']],p:[-25,14],h:5.6,passeio:'casa2',acoes:[['planta','','planta','Ver a planta']]},
  {id:'catavento',n:'Cata-vento',t:'Cata-vento',txt:'Torre de ferro com roda de 14 pás, entre as árvores abaixo da casa 2.',fatos:[['Altura','11 m']],p:[-11.6,38.6],h:12.6,menor:1},
  {id:'setores',n:'Caseiro',t:'Casa do caseiro',txt:'Casa comprida, verde-oliva, com os depósitos ao lado e o terreiro de chão batido no fundo.',
   fatos:[['Telhado','27 × 12 m']],p:[59.5,46],h:5.6,passeio:'caseiro',perto:[['Depósitos',50.5,65.5,3.4],['Bananeiras',61.5,35.4,4]]},
  {id:'canil',n:'Canil',t:'Canil e ferramentas',txt:'Canil de alvenaria, coberto e cercado por tela, junto ao quarto de ferramentas.',fatos:[['Baias','3 de cada lado']],p:[66.6,25.5],h:3.6,menor:1},
  {id:'galinheiro',n:'Galinheiro',t:'Galinheiro',txt:'Cercado amplo no canto direito do terreno, com abrigo de madeira.',fatos:[['Cercado','27 × 27 m']],p:[92,30],h:3,menor:1},
  {id:'portao1',n:'Portão 1',t:'Portão de entrada',txt:'Portão de ferro com telhadinho de barro, calçamento de pedra e cerca de tábuas, na estrada de terra.',
   fatos:[['Vão','6,5 m'],['Cerca viva','3 m de altura']],p:[-109.6,-6],h:4.6,passeio:'portao',acoes:[['vista','cerca','dir','Ver a cerca viva']]},
  {id:'portao2',n:'Portão 2',t:'Portão dos fundos',txt:'Acesso de serviço, no fim do caminho que passa pela mata.',fatos:[['Medida','6 × 4 m, estimada']],p:[-80,100.4],h:4.8},
];
const icone=n=>`<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`;

function montarPainel({camera,canvas,stage,groundY,irPara,setCutaway,abrirTour}){
  const corpo=document.body,$=id=>document.getElementById(id),reduz=matchMedia('(prefers-reduced-motion: reduce)');
  const camada=$('marcas'),trilho=$('lugares'),ficha=$('ficha');
  let atual=LUGARES[0],planta=false,nomes=true,vista='overview';

  // cartões com foto
  const cartoes=LUGARES.map(l=>{const b=document.createElement('button');b.type='button';b.className='cartao';
    b.innerHTML=`<img src="capas/${l.id}.webp" alt="" width="240" height="144" decoding="async"><span>${l.n}</span>`;
    b.addEventListener('click',()=>abrir(l));trilho.append(b);return b;});
  trilho.addEventListener('wheel',e=>{if(!e.deltaY||trilho.scrollWidth<=trilho.clientWidth)return;e.preventDefault();trilho.scrollLeft+=e.deltaY;},{passive:false});
  const borda=()=>{const m=trilho.scrollWidth-trilho.clientWidth;trilho.classList.toggle('tem-esq',trilho.scrollLeft>4);trilho.classList.toggle('tem-dir',trilho.scrollLeft<m-4);};
  trilho.addEventListener('scroll',borda,{passive:true});new ResizeObserver(borda).observe(trilho);

  // marcas sobre a maquete
  const chao=(x,z,h)=>new T.Vector3(x,groundY(x,z)+h,z),marcas=[];
  const marca=(txt,x,z,h,op)=>{const e=document.createElement(op.clique?'button':'div');if(op.clique){e.type='button';e.addEventListener('click',op.clique);}
    e.className='marca '+(op.classe||'');e.innerHTML=`<span>${txt}</span>`;camada.append(e);marcas.push({e,pos:chao(x,z,h),larg:0,vis:null,...op});};
  for(const l of LUGARES)if(l.p)marca(l.n,...l.p,l.h,{clique:()=>abrir(l),lugar:l,peso:l.menor?1:2});
  for(const l of LUGARES)for(const [t,x,z,h] of l.perto||[])marca(t,x,z,h,{classe:'parte',de:l,peso:1});
  for(const [x,z] of [[-75,-98],[-53,-48],[-104,-6],[-24,32],[-80,95]])marca('+'+Math.max(0,groundY(x,z)-SLOPE.bottom).toFixed(1).replace('.',',')+' m',x,z,1,{classe:'cota',cota:1,peso:3});
  const casa=HOUSES.find(h=>h.plan);
  {const r=casa.rot*DEG,c=Math.cos(r),s=Math.sin(r);
   for(const q of casa.plan.rooms){const x=casa.c[0]+q.p[0]*c+q.p[1]*s,z=casa.c[1]-q.p[0]*s+q.p[1]*c;marca(q.n,x,z,.5,{classe:'comodo',comodo:1,peso:3});}}
  // botão "Ver planta", preso na própria casa 2
  const bp=document.createElement('button');bp.type='button';bp.className='ver-planta';bp.innerHTML=icone('planta')+'<span>Ver planta</span>';camada.append(bp);
  bp.addEventListener('click',()=>verPlanta(true));const posBp=chao(casa.c[0]+3,casa.c[1],5.2);

  function verPlanta(on){
    if(on===planta)return;planta=on;setCutaway(on);corpo.classList.toggle('na-planta',on);
    if(on){atual=LUGARES.find(l=>l.id==='casa2');vista='casa2planta';irPara('casa2planta');}else{vista='casa2';irPara('casa2');}
    escrever();(on?$('ficha-acoes').firstChild:canvas).focus({preventScroll:true});
  }
  function escrever(){
    const D=vista==='desnivel';
    $('ficha-t').textContent=planta?'Planta da casa 2':D?'Desnível do terreno':atual.t;
    $('ficha-txt').textContent=planta?'A casa sem o telhado, com os cômodos no lugar. Gire e aproxime à vontade.':D?'O terreno desce 5,1 m do canto da caixa-d’água até a mata do portão 2. Os números mostram a altura de cada ponto acima do lugar mais baixo.':atual.txt;
    $('ficha-fatos').innerHTML=(planta||D?[]:atual.fatos||[]).map(([a,b])=>`<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
    const A=$('ficha-acoes');A.replaceChildren();
    const bot=(ic,t,f,forte)=>{const b=document.createElement('button');b.type='button';b.className=forte?'principal':'secundario';b.innerHTML=icone(ic)+`<span>${t}</span>`;b.addEventListener('click',f);A.append(b);};
    if(planta)bot('x','Fechar planta',()=>verPlanta(false),true);
    else if(D)bot('esq','Voltar para a visão geral',()=>abrir(LUGARES[0]));
    else{
      for(const [k,v,ic,t] of atual.acoes||[])bot(ic,t,()=>k==='planta'?verPlanta(true):ver(v));
      if(atual.passeio)bot('foto','Ver imagem realista',()=>document.dispatchEvent(new CustomEvent('abrir-passeio',{detail:atual.passeio})));
    }
    cartoes.forEach((b,i)=>{const s=LUGARES[i]===atual;b.setAttribute('aria-current',String(s));
      if(s){const x=b.offsetLeft-(trilho.clientWidth-b.offsetWidth)/2;trilho.scrollTo({left:x,behavior:reduz.matches?'auto':'smooth'});}});
    document.querySelectorAll('[data-vista]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.vista===vista)));
  }
  function soltarPlanta(){if(planta){planta=false;setCutaway(false);corpo.classList.remove('na-planta');}}
  function ver(v){soltarPlanta();sairCapa();vista=vista===v&&v==='top'?'overview':v;if(vista==='top'||vista==='desnivel'||vista==='overview')atual=LUGARES[0];irPara(vista);escrever();}
  function abrir(l,seco){soltarPlanta();sairCapa();atual=l;vista=l.id;irPara(l.id,seco);escrever();}
  function sairCapa(){if(!corpo.classList.contains('abertura'))return;corpo.classList.remove('abertura');corpo.classList.add('explorando');}
  function capa(){soltarPlanta();corpo.classList.add('abertura');corpo.classList.remove('explorando');atual=LUGARES[0];vista='overview';irPara('capa');escrever();}
  const passo=d=>abrir(LUGARES[(LUGARES.indexOf(atual)+d+LUGARES.length)%LUGARES.length]);
  $('ant').addEventListener('click',()=>passo(-1));$('prox').addEventListener('click',()=>passo(1));
  $('explorar').addEventListener('click',()=>abrir(LUGARES[0]));$('capa-tour').addEventListener('click',()=>{sairCapa();escrever();abrirTour();});
  $('open-maquete').addEventListener('click',()=>abrir(atual));
  document.querySelector('.marca-nome').addEventListener('click',e=>{e.preventDefault();capa();});
  document.querySelectorAll('[data-vista]').forEach(b=>b.addEventListener('click',()=>{ver(b.dataset.vista);menu(false);}));
  // menu
  const mb=$('abre-menu'),mn=$('menu');function menu(on){mn.hidden=!on;mb.setAttribute('aria-expanded',String(on));}
  mb.addEventListener('click',()=>menu(mn.hidden));
  document.addEventListener('pointerdown',e=>{if(!mn.hidden&&!e.target.closest('#menu,#abre-menu'))menu(false);});
  document.addEventListener('keydown',e=>{if(e.key!=='Escape')return;if(!mn.hidden){menu(false);mb.focus();}else if(planta)verPlanta(false);});
  $('abre-sobre').addEventListener('click',()=>{menu(false);$('sobre').showModal();});
  $('toggle-labels').addEventListener('click',e=>{nomes=!nomes;e.currentTarget.setAttribute('aria-checked',String(nomes));});
  const dica=$('dica');canvas.addEventListener('pointerdown',()=>dica.classList.add('sumiu'),{once:true});

  let paineis=[];const medir=()=>{paineis=['.topo','.ficha','.base','.controles'].map(q=>{const r=document.querySelector(q).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];});};
  const solta=()=>{paineis=[];};addEventListener('resize',solta);new ResizeObserver(solta).observe(ficha);document.querySelector('.viewer').addEventListener('transitionend',e=>{if(e.target===ficha||e.target.className==='base')solta();});
  const t=new T.Vector3(),mostra=(m,on)=>{if(m.vis===on)return;m.vis=on;m.e.classList.toggle('on',on);};
  function atualizar(){ // chamada a cada quadro: posição das marcas, sem deixar uma cobrir a outra
    const w=stage.clientWidth,h=stage.clientHeight,capaOn=corpo.classList.contains('abertura'),fixas=[];
    if(!paineis.length)medir();fixas.push(...paineis); // nada de marca por baixo dos painéis
    const px=p=>{t.copy(p).project(camera);return t.z<1&&Math.abs(t.x)<1&&Math.abs(t.y)<1?[(t.x*.5+.5)*w,(-t.y*.5+.5)*h]:null;};
    // o botão da planta aparece quando a câmera chega perto da casa 2
    const dc=camera.position.distanceTo(posBp),qb=!capaOn&&!planta&&dc<78?px(posBp):null;bp.classList.toggle('on',!!qb);
    if(qb){bp.style.transform=`translate(${qb[0]}px,${qb[1]}px) translate(-50%,-100%)`;fixas.push([qb[0]-75,qb[1]-62,qb[0]+75,qb[1]]);}
    const L=[];
    for(const m of marcas){
      const d=camera.position.distanceTo(m.pos);let on=!capaOn;
      if(planta)on=!!m.comodo;else if(m.comodo)on=false;
      else if(m.cota)on=on&&vista==='desnivel';
      else if(m.de)on=on&&nomes&&(m.de===atual||d<45)&&d<130;
      else on=on&&nomes&&vista!=='desnivel'&&(m.lugar!==atual||vista==='overview'||vista==='top')&&!(m.lugar.id==='casa2'&&qb)&&!(m.lugar===atual||m.lugar.perto&&d<70&&atual.id===m.lugar.id)&&(d>16);
      const q=on?px(m.pos):null;if(!q){mostra(m,false);continue;}L.push([m,q,d]);
    }
    L.sort((a,b)=>b[0].peso-a[0].peso||(b[0].vis?1:0)-(a[0].vis?1:0)||a[2]-b[2]);
    for(const [m,q] of L){
      if(!m.larg){m.larg=m.e.offsetWidth;m.alt=m.e.offsetHeight;}
      const f=m.vis?0:8,r=[q[0]-m.larg/2-f,q[1]-m.alt-f,q[0]+m.larg/2+f,q[1]+f];
      const bate=fixas.some(o=>r[0]<o[2]&&r[2]>o[0]&&r[1]<o[3]&&r[3]>o[1]);mostra(m,!bate);
      m.e.style.transform=`translate(${q[0]}px,${q[1]}px) translate(-50%,-100%)`;if(!bate)fixas.push(r);
    }
  }
  escrever();borda();
  return {atualizar,abrir,ver,verPlanta,capa,fecharPlanta:soltarPlanta,naCapa:()=>corpo.classList.contains('abertura'),sairCapa};
}
