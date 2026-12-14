// Chácara Fênix — dados medidos na ortofoto do drone (DJI_0565, 272 m, 0,167 m/px).
// Sistema da cena: x = direita da foto superior, z = para baixo na foto superior, metros.
// "Acima/abaixo/esquerda/direita" seguem a foto superior, como no registro do projeto.
const LOT={x0:-121,x1:127,z0:-103,z1:101};
const SLOPE={top:5.1,bottom:0}; // desnível informado: 5,1 m da parte superior até a inferior

// Retângulos: [x0,z0,x1,z1]. Telhados: hip (quatro águas), gable (duas águas), shed (uma água).
const HOUSES=[
  // Casa 1 — casa principal de madeira com barrado de tijolo (fotos 0581, 0603), varanda envidraçada a oeste,
  // lavanderia de tijolo aparente, pergolado e piscina. Detalhes das fotos em docs/fidelidade-casas.md
  {id:'c1-main',r:[-60,-61.6,-47.2,-50.3],h:3.1,wall:'woodwall',base:{mat:'brickface',h:.9},roof:'hip',roofMat:'fadedtile',pitch:.42},
  {id:'c1-north',r:[-59.8,-67.2,-52.6,-61.4],h:3.0,wall:'woodwall',base:{mat:'brickface',h:.9},roof:'hip',roofMat:'fadedtile',pitch:.42},
  {id:'c1-west',r:[-65.6,-62.8,-60,-53.4],h:2.9,wall:'glass',roof:'hip',roofMat:'tile',pitch:.45},
  {id:'c1-laundry',r:[-42.3,-60.3,-35.8,-55.8],h:2.6,wall:'brickface',roof:'hip',roofMat:'tile',pitch:.5},
  // Casas 3 e 4, lavanderia entre elas, churrasqueira à esquerda da casa 3
  {id:'c3',r:[-7.25,-27.2,9.25,-11.8],h:3.0,wall:'beige',roof:'gable',axis:'z',roofMat:'rust',pitch:.3,
    // garagem dentro da casa, na fachada oeste junto à empena sul (fotos DJI_0591 e DJI_0602);
    // paredes em coordenadas locais (x de -8,25 a 8,25; z de -7,7 a 7,7)
    walls:[[-6.5,-7.25,7.8,.7],[-1.2,.7,7.8,5.4],[-7.8,5.4,7.8,7.25]],
    garage:[-7.8,.7,-1.2,5.4],
    ops:[{side:'+x',off:7.8,at:4.9,w:1.8,h:1.1},{side:'+x',off:7.8,at:.7,k:'d',awning:1.6,aw:4.8},{side:'+x',off:7.8,at:-1.0,w:1.6,h:1.0},
         {side:'+x',off:7.8,at:-3.7,w:.8,h:.35,y:2.2},{side:'+x',off:7.8,at:-6.0,w:1.75,h:1.1},
         {side:'-x',off:6.5,at:-6.2,w:1.2,h:.5,y:2.15},{side:'-x',off:6.5,at:-2.7,w:1.4,h:1.1,rail:[-5.7,-.8,1.3]},
         {side:'-x',off:1.2,at:3.0,k:'d'},{side:'-x',off:6.5,at:.2,w:1.0,h:.7,y:2.0},
         {side:'-z',at:-2,w:1.4},{side:'-z',at:3,w:1.4}]},
  {id:'c34-laundry',r:[10,-29.6,17.5,-23.1],h:2.7,wall:'white',roof:'gable',axis:'z',roofMat:'tile',pitch:.45},
  {id:'c4',r:[15.05,-22.9,28.9,-14.6],h:2.9,wall:'mint',winStyle:'wood',roof:'gable',axis:'x',roofMat:'fibro',pitch:.3,
    porches:[{side:'+x',depth:3.4,floor:'concrete',post:'iron',roof:'fibro'}]}, // lavanderia aberta em pilares de ferro (foto 0596)
  // Casa 2 (girada na foto): casa comprida de madeira; a parte lateral, dentro do muro, é garagem aberta
  {id:'c2-a',c:[-28.2,14.05],w:7.1,d:15.6,rot:-19.3,h:2.9,wall:'woodwall',sideMats:{'+x':'white','-z':'white'},roof:'gable',axis:'z',roofMat:'tile',pitch:.48, // madeira a oeste e na ponta sul; reboco branco no lado leste e na ponta norte (fotos 0587, 0589, 0601)
    porches:[{side:'-x',a0:1.3,a1:7.8,depth:2.4}, // varanda das cadeiras, voltada para o oeste (fotos 0587/0588)
             {side:'+z',depth:3.6,floor:'concrete',roof:'tarp'}], // alpendre baixo da ponta sul coberto com a lona azul (foto 0589)
    patches:[{from:-7.8,to:-3.0,mat:'tarp'}], // lona azul na ponta norte (ortofoto; foto 0601)
    // aberturas medidas nas fotos: varanda oeste com porta e janelas (0587/0588); lado leste branco com janela
    // redonda, basculante e ar-condicionado (0601); ponta sul de madeira com janela e toldo sob o alpendre (0589)
    ops:[{side:'-x',at:4.6,k:'d'},{side:'-x',at:2.4},{side:'-x',at:6.9},{side:'-x',at:-2.6},{side:'-x',at:-5.8},
         {side:'+x',at:-4.2,w:.55,h:.55,y:1.6},{side:'+x',at:-5.6,w:.6,h:.45,y:2.05},{side:'+x',at:-6.9,k:'ac',y:2.0},
         {side:'-z',at:.9,w:1.0,h:.9},{side:'-z',at:-1.6,k:'ac',y:1.9},
         {side:'+z',at:-1.0,w:1.4,h:1.0,awning:.7,awMat:'concrete'},{side:'+z',at:1.9,k:'d'}]},
  {id:'c2-c',c:[-25.83,22.09],w:2.8,d:5.4,rot:-19.3,h:2.3,wall:'woodwall',roof:'shed',roofMat:'tile',pitch:.48,
    ops:[{side:'+z',at:0,w:1.3,h:.9,awning:.7,awMat:'concrete'}]}, // janela com toldo (foto 0589)
  {id:'c2-b',c:[-21.2,16.6],w:8.4,d:8.0,rot:-19.3,h:2.9,wall:'none',roof:'gable',axis:'x',roofMat:'tile',pitch:.48,open:true,
    sideMats:{'+x':'plastic','+z':'shade'}}, // telheiro aberto: lona branca até o chão no lado leste (foto 0601) e cortina escura no lado sul (foto 0589) // garagem aberta: só telhado e esteios
  // Setor 5 — casa do caseiro e três depósitos
  {id:'s5-long',r:[46.6,39.9,73.6,51.9],h:3.0,wall:'olive',base:{mat:'plinth',h:1.0},winStyle:'wood',roof:'gable',axis:'x',roofMat:'tile',pitch:.45,
    patches:[{from:-5.5,to:3.5,mat:'tarp',side:1,c0:.6,c1:2.2}],doors:4},
  {id:'s5-gray',r:[67,30.7,74.9,38.6],h:2.7,wall:'white',roof:'gable',axis:'z',roofMat:'fibro',pitch:.3},
  {id:'s5-white',r:[48.3,19.4,51,22.7],h:2.5,wall:'white',roof:'shed',roofMat:'fibro',pitch:.12},
  {id:'s6-annex',r:[70.6,25.8,74.2,30.3],h:2.4,wall:'white',roof:'shed',roofMat:'fibro',pitch:.12}, // anexo branco ao lado do canil (ortofoto)
  // Setor 6 — quarto de ferramentas
  {id:'s6-tools',r:[57.8,21.2,61,24.5],h:2.4,wall:'white',roof:'shed',roofMat:'fibro',pitch:.15},
  // Casinholas (uma é o microdepósito de recicláveis)
  {id:'casinhola-1',r:[47.4,60.8,52,64.8],h:2.3,wall:'none',roof:'shed',roofMat:'wood',pitch:.12,open:true},
  {id:'casinhola-2',r:[47.8,66,54.4,70],h:2.3,wall:'plank',roof:'gable',axis:'x',roofMat:'bluemetal',pitch:.35},
  // Galinheiro — abrigo
  {id:'s7-coop',r:[99.6,21.2,103,24.6],h:2.2,wall:'plank',roof:'shed',roofMat:'fibro',pitch:.15},
];

// Levantamento 14/12/2026: o que existia na ortofoto e nas fotos e faltava na maquete
const EXTRAS={
  // armação de madeira no gramado a nordeste (postes em grade, como uma latada): parte larga e a perna que desce
  frames:[{c:[29.3,-46.3],w:12.4,d:5,rot:6.9,h:1.8},{c:[28.2,-40.2],w:3.8,d:6.2,rot:6.9,h:1.8}],
  // a oeste da churrasqueira: caixa de concreto (cisterna) e casinha de telha (foto 0594); pilha com lona azul no terreiro do caseiro (foto 0597)
  boxes:[{id:'cisterna',r:[-27.6,-33,-24.4,-30.6],h:.55,mat:'concrete'},
         {id:'casinha_poco',r:[-25.9,-33.3,-24.6,-31.4],h:1.25,mat:'brickface',roof:'tile'},
         {id:'pilha_lona',r:[52.4,24.6,56.2,26.6],h:1.0,mat:'tarp'}],
  logs:[[[-24,-34.6],[-18,-37.5],.22],[[-18.6,-29.6],[-18.3,-33.6],.2],[[-31.5,-30],[-28.6,-28.4],.18]],
  antennas:[[-28.6,13.2,7.2]], // antena alta no meio do telhado da casa 2 (foto 0601)
  dishes:[[-35.1,23.5,2.4]],   // parabólica na quina sudoeste do alpendre sul da casa 2 (foto 0589)
};

const CARPORTS=[
  {r:[-52.6,-68.3,-44.7,-61.4],h:2.8,mat:'metallight'}, // garagem coberta da casa 1
  {c:[-16.1,18.4],w:4.0,d:6.8,rot:-19.3,h:2.5,mat:'shade'}, // sombrite ao lado da casa 2
];

const POOL={deck:[[-62,-45.5],[-48.1,-45.5],[-48.1,-45.8],[-44.7,-45.8],[-44.7,-41.25],[-48.1,-41.25],[-48.1,-36.1],[-62,-36.1]],
  water:[-58.9,-42.5,-51.4,-38.9]};

const GREENHOUSE={r:[-24,-75.4,2.5,-66.1],h:3.2};
const PERGOLA={r:[-68.3,-72,-60.8,-66.4],h:2.6};
const WATER_TOWER={c:[-44,-82.5],radius:1.35,h:6.2};
const WINDMILL={c:[-11.6,38.6],h:11}; // abaixo da casa 2, à direita, entre as duas árvores (marca no chão)
const BBQ={r:[-14.75,-36,-8.94,-31.3],shade:[-14.75,-31.3,-8.94,-27.2],chimney:[-9.4,-31.6]};
const GARDEN_WALL=[[-21,11.9],[-8.75,17.1],[-13.75,31.4],[-28.6,26]]; // o muro nasce na quina sudeste do alpendre sul (foto 0589)
const FLOWERBED=[-66.25,-48.75,-47.7,-46.6];
const KENNEL={r:[62.7,20.9,70.6,30.1],cells:3};
const FENCE_S6=[[55.5,15],[77,15],[77,39.4],[55.5,39.4],[55.5,15]];
const FENCE_S7=[[79,16],[106,16],[106,43],[79,43],[79,16]];
const GATE1={c:[-109.6,-6],width:6.5,axis:'z'};
// Cerca viva de 3 m em todo o perímetro, escondendo a cerca de arame farpado; encosta nas laterais dos dois portões.
// Frente: colada na estrada de terra (borda em x≈-121,3 na foto); as árvores da beira ficam do lado de dentro
// (tools/ajustar_frente.py). Perto do portão ela faz uma curva para dentro até os pilares; a árvore grande
// ao lado do portão fica dentro da curva sul.
const HEDGE={h:3,w:1.9,paths:[
  [[-109.6,-2.75],[-113,-2.5],[-116.5,-2.1],[-119.4,-.9],[-121.1,.9],[-121.6,3],[-121.6,99.6],[-83.4,100.4]],
  [[-76.6,100.4],[124,99.6],[124,-97],[-121.6,-97],[-121.6,-16],[-120.6,-14.2],[-118,-12.3],[-114.4,-10.6],[-111.6,-9.6],[-109.6,-9.25]],
]};
const GATE2={c:[-80,100.4],width:6,height:4,axis:'x'};
// Meio-fios brancos tirados da ortofoto (levantamento 14/12/2026): as duas bordas da estrada curva que vai do
// portão 1 à casa 1 e o caminho em curva que sai do pilar sul do portão.
const CURBS=[
  [[-83.9,-70.6],[-89.8,-68.8],[-95.5,-66.1],[-97.7,-64.5],[-101.8,-60.3],[-104.1,-57.1],[-105.5,-53.6],[-106.2,-49.6],[-106.4,-43.6],[-106.3,-38],[-105.6,-31],[-104,-26.5],[-101.5,-23.5]],
  [[-84.2,-64.8],[-91,-61.5],[-95.5,-59.8],[-99.4,-55.3],[-101.1,-52],[-102.1,-48.8],[-102.4,-45.2],[-102.2,-40]],
  [[-110,-9.8],[-112.4,-10.8],[-113.9,-12.3],[-112.8,-13.8],[-111.4,-14.5],[-109.1,-15.5],[-106.8,-17],[-105.2,-18.1]],
  [[-108.2,-9.8],[-106.8,-10.9],[-105,-12.7],[-104.1,-15.2]],
];
const PAVED=[[-11,-19.2,-7.25,-13.6],[-7.25,-18.8,-1.2,-14.2],[-59.7,-70.5,-35,-65],[-44.5,-65,-35,-55.4],[-60.8,-72,-59.7,-66.4],[48.6,17.2,58,20.5],[51,20.5,57.6,24],[44.6,52,74,53.4]];

const PALMS=[[-69.1,-50.9],[-68.9,-45.3],[-69.2,-40.2],[-69.1,-32.8],[-38.75,-52.5],[-39.1,-47.5],
  [-35.9,-89.9],[-33,-90.3],[-29.9,-89.8],[-26.9,-90.1],[-24,-89.6],[-63.6,-24.6],[-58.6,-26.4],[-49.2,-25.5],
  [-46.6,-27.6],[-54.4,-31.8],[-41.6,-50.5],[-40,-44.2],[-67.2,-26.3],[-27.5,-4.1]];

const CARS=[{c:[-14.5,9.6],rot:157,color:0x8f979c}, // carro na frente da casa 2: lado leste, fora do muro do quintal, perto do telheiro (foto 0601)
  {c:[-48.6,-64.8],rot:90,color:0xc9ccd0},{c:[-4.4,-16.5],rot:0,color:0x2b2f36},{c:[-30.8,-1.8],rot:30,color:0xa9b1b6},{c:[62,56.5],rot:0,color:0x7b8590}];
const PEOPLE=[[-17.8,13.6],[-18.8,14.2],[-53.5,-43.8],[-46.5,-38.2],[-38.5,-62.5],[-105.6,-10.2],[1.5,-9.5],[-20.5,8.5],[57,55],[66,27.3],[92,33],[-12,-29.5]];

const LABELS=[
  {n:'1',t:'Casa 1',p:[-53,-57],h:6.5},
  {t:'Piscina',p:[-55,-40.6],h:1.5},
  {t:'Lavanderia',p:[-39,-58],h:4.6},
  {t:'Pergolado',p:[-64.5,-69.2],h:3.4},
  {t:'Horta hidropônica',p:[-10.7,-70.7],h:4.4},
  {t:'Caixa-d’água',p:[-44,-82.5],h:7.6},
  {n:'2',t:'Casa 2',p:[-25,14],h:6},
  {n:'3',t:'Casa 3',p:[1,-19.5],h:5.4},
  {t:'Churrasqueira',p:[-11.8,-31.6],h:4},
  {t:'Lavanderia',p:[13.7,-26.3],h:5.2},
  {n:'4',t:'Casa 4',p:[22,-18.7],h:5},
  {n:'5',t:'Caseiro e depósitos',p:[59.5,46],h:5.6},
  {n:'6',t:'Canil e ferramentas',p:[66.6,25.5],h:3.8},
  {n:'7',t:'Galinheiro',p:[92,30],h:3.2},
  {t:'Casinholas',p:[50.5,65.5],h:3.6},
  {t:'Cata-vento',p:[-11.6,38.6],h:12.4},
  {t:'Garagem',p:[-6,-16.5],h:3.6},
  {n:'P1',t:'Portão 1',p:[-109.6,-6],h:4.6},
  {n:'P2',t:'Portão 2',p:[-80,100.4],h:5.2},
  {cota:1,p:[-75,-98],h:1},{cota:1,p:[-53,-48],h:1},{cota:1,p:[-104,-6],h:1},{cota:1,p:[-24,32],h:1},{cota:1,p:[-80,95],h:1},
];

const VIEWS={
  overview:{target:[3,0,-2],az:0,tilt:.82,dist:300},
  top:{target:[3,0,-1],az:0,tilt:.02,dist:330},
  casa1:{target:[-52,2,-55],az:.55,tilt:1.02,dist:62},
  horta:{target:[-11,2,-70],az:-.35,tilt:1.05,dist:44},
  casas34:{target:[8,1,-22],az:.25,tilt:1.0,dist:58},
  casa2:{target:[-19,1,15],az:2.1,tilt:1.2,dist:34}, // de frente: lado leste branco, telheiro, carro e muro (foto 0601)
  garagem:{target:[-5,1.5,-16.5],az:-1.15,tilt:1.22,dist:26},
  setores:{target:[74,0,36],az:-.3,tilt:.95,dist:76},
  canil:{target:[66.5,0,26],az:2.6,tilt:.55,dist:36},
  galinheiro:{target:[92,0,29],az:-.45,tilt:.98,dist:44},
  portao1:{target:[-106,1.8,-6],az:-1.45,tilt:1.32,dist:24},
  portao2:{target:[-80,1,97],az:.12,tilt:1.28,dist:30},
  cerca:{target:[-104,2,-30],az:-1.2,tilt:1.25,dist:42},
  desnivel:{target:[-60,1,0],az:-1.05,tilt:1.22,dist:240},
};
// Tour virtual: caminhada guiada pelo terreno inteiro, do portão 1 ao portão 2.
// p = onde a pessoa para; look = para onde olha; via = pontos do caminho desde a parada anterior (por estradas e gramado).
const TOUR=[
  {id:'portao',t:'Portão de entrada',p:[-101.5,-5.5],look:[-111,-6],
   txt:'Portão 1, na estrada de terra. A cerca viva de 3 m acompanha todo o perímetro e faz uma curva para dentro até os pilares.'},
  {id:'entrada',t:'Estrada de entrada',p:[-98.5,-13.5],look:[-70,-45],via:[[-101.5,-10.5]],
   txt:'A estrada principal sobe pelo gramado. À esquerda, a trilha em curva leva à casa 1; em frente, o caminho segue para as casas 2, 3 e 4.'},
  {id:'pergolado',t:'Pergolado e caixa-d’água',p:[-75.5,-76.5],look:[-55,-74],via:[[-80.5,-76.5]],
   txt:'O pergolado de madeira fica atrás da casa 1. Mais adiante, a caixa-d’água branca no alto da coluna de 5 m.'},
  {id:'casa1',t:'Casa 1',p:[-75.5,-54.5],look:[-52,-59],
   txt:'Casa principal, com telhado de telha cerâmica e varanda envidraçada. A fileira de coqueiros acompanha a fachada.'},
  {id:'piscina',t:'Piscina',p:[-49.5,-30.5],look:[-53,-41],via:[[-59.5,-29.5]],
   txt:'Piscina de fibra com deck de pedra, escadinha de inox, chuveirinho e espreguiçadeiras. Ao lado, o canteiro de flores.'},
  {id:'horta',t:'Horta hidropônica',p:[-15.5,-57.5],look:[-10,-71],via:[[-30.5,-39.5]],
   txt:'Estufa em túnel com cobertura plástica sobre arcos de ferro, e as bancadas da hidroponia por dentro.'},
  {id:'churrasqueira',t:'Churrasqueira',p:[-21.5,-39.5],look:[-11,-31],
   txt:'Churrasqueira com cobertura de telha e chaminé, entre a horta e as casas 3 e 4.'},
  {id:'casas34',t:'Casas 3 e 4 e garagem',p:[-4.5,9.5],look:[6,-22],
   txt:'A casa 3 com a garagem coberta ao lado, e a casa 4 logo à direita. Atrás delas, a lavanderia.'},
  {id:'casa2',t:'Casa 2',p:[-7.5,5.5],look:[-22,16],
   txt:'Frente da casa 2: o lado leste rebocado de branco, o telheiro escuro junto ao muro do quintal e o carro do lado de fora. A varanda fica do outro lado, voltada para o oeste.'},
  {id:'catavento',t:'Cata-vento',p:[-11.5,54.5],look:[-11.6,38.6],pitch:.32,via:[[-30.5,4.5],[-41.5,20.5]],
   txt:'Cata-vento de 11 m, entre as duas árvores abaixo da casa 2.'},
  {id:'caseiro',t:'Casa do caseiro e depósitos',p:[44.5,60.5],look:[58,46],via:[[23.5,57.5],[30.5,54.5]],
   txt:'Casa do caseiro e os depósitos, no setor dos fundos à direita.'},
  {id:'canil',t:'Canil e ferramentas',p:[45.5,23.5],look:[66,26],via:[[38.5,38.5],[41.5,25.5]],
   txt:'O canil de três baias, cercado por tela, junto ao depósito de ferramentas.'},
  {id:'galinheiro',t:'Galinheiro',p:[91.5,8.5],look:[92,28],via:[[45.5,12.5],[68.5,5.5],[82.5,6.5],[86.5,8.5]],
   txt:'O galinheiro, no cercado do canto direito do terreno.'},
  {id:'fundos',t:'Fundos e portão 2',p:[-77.5,90.5],look:[-80,101],via:[[86.5,8.5],[64.5,2.5],[53.5,3.5],[48.5,6.5],[45.5,7.5],[42.5,20.5],[36.5,64.5],[17.5,73.5],[0.5,72.5],[-13.5,82.5],[-25.5,87.5],[-47.5,88.5],[-65.5,94.5]],
   txt:'O caminho pelos fundos, entre a mata, chega ao portão 2. Fim do tour.'},
];
// pontos das fotos 360° (mesmos de tools/unreal/video.py, modo "pano"): x, z e altura da câmera em metros; look = para onde abre olhando
const PANOS=[
  {id:'portao',t:'Portão de entrada',x:-121,z:-6.2,h:1.7,look:[-100,-6.2]},
  {id:'entrada',t:'Entrada',x:-102,z:-9,h:1.7,look:[-60,-40]},
  {id:'casa1',t:'Casa 1',x:-68,z:-47,h:1.7,look:[-55,-56]},
  {id:'piscina',t:'Piscina',x:-50,z:-31,h:1.7,look:[-53,-41]},
  {id:'casa2',t:'Casa 2',x:-38,z:4,h:1.7,look:[-26,15]},
  {id:'casas3e4',t:'Casas 3 e 4',x:12,z:-36,h:1.7,look:[10,-20]},
  {id:'caseiro',t:'Caseiro e depósitos',x:45,z:34,h:1.7,look:[62,42]},
  {id:'drone_baixo',t:'Drone sobre as casas',x:-30,z:-20,h:30,look:[-40,-40]},
  {id:'drone_alto',t:'Drone no alto',x:-20,z:-5,h:90,look:[-20,-5.1]},
];
