function signedDistance(polygon,x,z){
  let inside=false,min=Infinity;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
    const [a,b]=polygon[j],[c,d]=polygon[i];
    if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)inside=!inside;
    const vx=c-a,vz=d-b,t=clamp(((x-a)*vx+(z-b)*vz)/(vx*vx+vz*vz),0,1);
    min=Math.min(min,(x-a-vx*t)**2+(z-b-vz*t)**2);
  }
  return Math.sqrt(min)*(inside?1:-1);
}

const ease=(min,max,value)=>{const t=clamp((value-min)/(max-min),0,1);return t*t*(3-2*t);};
const grade=(x,z)=>{
  const [tankX,tankZ]=site.WATER_TANK;
  const base=1+.014*(z-tankZ)+.002*(tankX-x)+.055*Math.sin((x-tankX)*.034)*Math.sin((z-tankZ)*.021);
  const low=.88*ease(-4,8,signedDistance(site.LOW_FIELD,x,z));
  const upper=Math.max(signedDistance(site.HIGH_FIELD,x,z),signedDistance(site.HIGH_HOUSE,x,z));
  const blend=ease(-9,-.35,upper);
  const poolPad=Math.max(Math.abs(x-168)/8.1,Math.abs(z-132)/4.65);
  const poolTransition=ease(1.02,1.64,poolPad);
  return .028*(1-poolTransition)+((base-low)*(1-blend)+1.0*blend)*poolTransition;
};

function buildPoolConnection({slab,stone,pale}){
  const stairsWidth=2.7, tread=.38, start=137.15;
  for(let i=0;i<5;i++){
    const z=start+(i+.5)*tread,top=.49+i*.215;
    slab(167.8,(top+.03)*.5,z,stairsWidth,top+.16,tread+.032,stone);
    slab(167.8,top+.085,z,stairsWidth+.09,.060,tread+.061,pale);
  }
}

function buildFenixWaterTank({mesh,slab,stone,standard}){
  const [x,z]=site.WATER_TANK, ground=grade(x,z);
  const height=10, capHeight=.12;
  const fadedRed=standard(0xffffff,{roughness:.82,vertexColors:true});
  const darkRed=standard(0x70443e,{roughness:.76});
  slab(x,ground+.06,z,3.30,.42,3.18,stone);
  const shoulder=height-capHeight;
  const profile=[[0,.26],[1.15,.26],[1.27,.38],[1.27,.51],[1.22,.54],
    [1.22,3.42],[1.27,3.45],[1.27,3.58],[1.22,3.61],
    [1.22,6.51],[1.27,6.54],[1.27,6.67],[1.22,6.70],
    [1.22,9.45],[1.26,9.48],[1.26,9.59],[1.14,9.68],[.8,9.80],[.50,shoulder],[0,shoulder]];
  const shell=new T.LatheGeometry(profile.map(([r,y])=>new T.Vector2(r,y)),32);
  const vertices=shell.getAttribute('position');
  const colors=new T.Float32BufferAttribute(new Float32Array(vertices.count*3),3);
  const lowerRed=new T.Color(0x944a47), sunFadedRed=new T.Color(0xbd746a), shade=new T.Color();
  for(let i=0;i<vertices.count;i++){
    shade.copy(lowerRed).lerp(sunFadedRed,vertices.getY(i)/shoulder);
    colors.setXYZ(i,shade.r,shade.g,shade.b);
  }
  shell.setAttribute('color',colors);
  const body=mesh(shell,fadedRed);
  body.position.set(x,ground,z);
  const cap=mesh(new T.CylinderGeometry(.38,.43,capHeight,24),darkRed);
  cap.position.set(x,ground+height-capHeight/2,z);
  slab(x-1.38,ground+4.47,z,.14,8.41,.14,darkRed);
  slab(x-1.26,ground+8.64,z,.38,.14,.14,darkRed);
}

function buildFenixBamboo({bar,push,tubeG,leafG,standard,foliage,onRoad}){
  const green=standard(0x759550),young=standard(0x9fa566);
  const leaves=[0x5f813d,0x496e35,0x729342,0x83a351].map(c=>new T.Color(c));
  for(const [cx,cz] of site.BAMBOO){
    for(let i=0;i<12;i++){
      const a=rnd(0,2*Math.PI),r=rnd(.15,3.0),x=cx+Math.cos(a)*r,z=cz+Math.sin(a)*r;
      if(x<1||z<1||onRoad(x,z,1.1))continue;
      const h=rnd(5.8,10.8),y=grade(x,z),radius=rnd(.042,.066);
      const tilt=rnd(.5,2);
      function at(t){return V(x+Math.cos(a)*tilt*t*t,y+h*t,z+Math.sin(a)*tilt*t*t);}
      for(let j=0;j<8;j++){
        const start=at(j/8),end=at((j+1)/8);
        bar(start,end,radius*(1-j*.063),i%3===0?young:green,tubeG);
        const node=end.clone().add(V(0,.035,0));
        bar(end,node,radius*(1.18-j*.066),young,tubeG);
      }
      for(let j=0;j<7;j++){
        const aa=a+j*2.40,f=.56+j*.055,base=at(f);
        const spread=rnd(.5,1.4)*(1.27-f*.48);
        const tip=base.clone().add(V(Math.cos(aa)*spread,rnd(.10,.63),Math.sin(aa)*spread));
        bar(base,tip,.012,green,tubeG);
        for(let k=0;k<11;k++){
          const leaf=base.clone().lerp(tip,.3+.72*k/11);
          leaf.x+=rnd(-.13,.13);leaf.y+=rnd(-.06,.25);leaf.z+=rnd(-.13,.13);
          push(leafG,foliage,leaf,V(.13,.21,rnd(.35,.61)),aa+(k%2?.53:-.53),leaves[(i+j+k)%4],true);
        }
      }
    }
  }
}
