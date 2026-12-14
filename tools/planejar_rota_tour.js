// Planejador da rota do tour virtual (A* numa grade de 1 m, desviando de árvores, cerca viva e construções do GLB).
// Uso: troque __DATA__ por {TOUR,HEDGE} de data.js e __TREES__ pelas árvores [x,z]; rode no console da maquete (precisa de window.__fenix.solids).
(()=>{
const D=__DATA__,trees=__TREES__,F=window.__fenix,G=F.groundY;
const X0=-124,Z0=-100,NX=252,NZ=204,R=1;
const blk=new Uint8Array(NX*NZ);
const idx=(i,j)=>j*NX+i,cx=i=>X0+i+.5,cz=j=>Z0+j+.5;
function mark(x,z,rad){const i0=Math.floor(x-rad-X0),i1=Math.ceil(x+rad-X0),j0=Math.floor(z-rad-Z0),j1=Math.ceil(z+rad-Z0);
  for(let j=Math.max(0,j0);j<=Math.min(NZ-1,j1);j++)for(let i=Math.max(0,i0);i<=Math.min(NX-1,i1);i++)if(Math.hypot(cx(i)-x,cz(j)-z)<=rad)blk[idx(i,j)]=1;}
function segDist(px,pz,ax,az,bx,bz){const dx=bx-ax,dz=bz-az,L=dx*dx+dz*dz||1e-9;const t=Math.max(0,Math.min(1,((px-ax)*dx+(pz-az)*dz)/L));return Math.hypot(px-ax-t*dx,pz-az-t*dz);}
function markSeg(ax,az,bx,bz,rad){const i0=Math.floor(Math.min(ax,bx)-rad-X0),i1=Math.ceil(Math.max(ax,bx)+rad-X0),j0=Math.floor(Math.min(az,bz)-rad-Z0),j1=Math.ceil(Math.max(az,bz)+rad-Z0);
  for(let j=Math.max(0,j0);j<=Math.min(NZ-1,j1);j++)for(let i=Math.max(0,i0);i<=Math.min(NX-1,i1);i++)if(segDist(cx(i),cz(j),ax,az,bx,bz)<=rad)blk[idx(i,j)]=1;}
for(const [x,z] of trees)mark(x,z,.7);
for(const h of D.HEDGE.paths)for(let k=0;k+1<h.length;k++)markSeg(h[k][0],h[k][1],h[k+1][0],h[k+1][1],1.1);
// construções do GLB: triângulos entre 0,3 m e 2,2 m acima do chão
let tris=0;
for(const root of F.solids)root.traverse(o=>{
  if(!o.isMesh||/agua/.test(o.material.name||''))return;
  const pos=o.geometry.attributes.position,ix=o.geometry.index,e=o.matrixWorld.elements;
  const W=k=>{const x=pos.getX(k),y=pos.getY(k),z=pos.getZ(k);return [e[0]*x+e[4]*y+e[8]*z+e[12],e[1]*x+e[5]*y+e[9]*z+e[13],e[2]*x+e[6]*y+e[10]*z+e[14]];};
  const n=ix?ix.count:pos.count;
  for(let t=0;t<n;t+=3){
    const v=[0,1,2].map(q=>W(ix?ix.getX(t+q):t+q));
    const g=G((v[0][0]+v[1][0]+v[2][0])/3,(v[0][2]+v[1][2]+v[2][2])/3);
    const ys=v.map(p=>p[1]-g);if(Math.max(...ys)<.3||Math.min(...ys)>2.2)continue;
    tris++;
    const [a,b,c]=v;
    const area=Math.abs((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]));
    if(area<.02){markSeg(a[0],a[2],b[0],b[2],.55);markSeg(b[0],b[2],c[0],c[2],.55);markSeg(a[0],a[2],c[0],c[2],.55);continue;}
    const i0=Math.floor(Math.min(a[0],b[0],c[0])-X0-1),i1=Math.ceil(Math.max(a[0],b[0],c[0])-X0+1),j0=Math.floor(Math.min(a[2],b[2],c[2])-Z0-1),j1=Math.ceil(Math.max(a[2],b[2],c[2])-Z0+1);
    for(let j=Math.max(0,j0);j<=Math.min(NZ-1,j1);j++)for(let i=Math.max(0,i0);i<=Math.min(NX-1,i1);i++){
      const px=cx(i),pz=cz(j);
      const s1=(b[0]-a[0])*(pz-a[2])-(b[2]-a[2])*(px-a[0]),s2=(c[0]-b[0])*(pz-b[2])-(c[2]-b[2])*(px-b[0]),s3=(a[0]-c[0])*(pz-c[2])-(a[2]-c[2])*(px-c[0]);
      const inside=(s1>=0&&s2>=0&&s3>=0)||(s1<=0&&s2<=0&&s3<=0);
      if(inside||Math.min(segDist(px,pz,a[0],a[2],b[0],b[2]),segDist(px,pz,b[0],b[2],c[0],c[2]),segDist(px,pz,a[0],a[2],c[0],c[2]))<.55)blk[idx(i,j)]=1;}
  }});
// distância até o obstáculo mais perto (chamfer)
const dist=new Float32Array(NX*NZ).fill(1e9);
for(let k=0;k<blk.length;k++)if(blk[k])dist[k]=0;
for(let pass=0;pass<2;pass++){
  const order=pass?[NZ-1,-1,-1,NX-1,-1,-1]:[0,NZ,1,0,NX,1];
  for(let j=order[0];j!==order[1];j+=order[2])for(let i=order[3];i!==order[4];i+=order[5]){
    let d=dist[idx(i,j)];
    for(const [di,dj,w] of [[-1,0,1],[0,-1,1],[-1,-1,1.414],[1,-1,1.414],[1,0,1],[0,1,1],[1,1,1.414],[-1,1,1.414]]){
      const ii=i+di,jj=j+dj;if(ii<0||jj<0||ii>=NX||jj>=NZ)continue;d=Math.min(d,dist[idx(ii,jj)]+w);}
    dist[idx(i,j)]=d;}
}
const CL=1.4,ok=k=>dist[k]>=CL;
const cell=(x,z)=>[Math.max(0,Math.min(NX-1,Math.floor(x-X0))),Math.max(0,Math.min(NZ-1,Math.floor(z-Z0)))];
function snap([x,z]){let [i,j]=cell(x,z);if(ok(idx(i,j)))return [i,j];
  for(let r=1;r<20;r++)for(let dj=-r;dj<=r;dj++)for(let di=-r;di<=r;di++){if(Math.max(Math.abs(di),Math.abs(dj))!==r)continue;const ii=i+di,jj=j+dj;if(ii>=0&&jj>=0&&ii<NX&&jj<NZ&&ok(idx(ii,jj)))return [ii,jj];}
  return [i,j];}
function astar(a,b){
  const N=NX*NZ,g=new Float32Array(N).fill(1e9),from=new Int32Array(N).fill(-1),closed=new Uint8Array(N);
  const s=idx(...a),t=idx(...b);g[s]=0;const heap=[[0,s]];
  const push=(f,k)=>{heap.push([f,k]);let n=heap.length-1;while(n){const p=(n-1)>>1;if(heap[p][0]<=heap[n][0])break;[heap[p],heap[n]]=[heap[n],heap[p]];n=p;}};
  const pop=()=>{const top=heap[0],last=heap.pop();if(heap.length){heap[0]=last;let n=0;for(;;){const l=2*n+1,r=l+1;let m=n;if(l<heap.length&&heap[l][0]<heap[m][0])m=l;if(r<heap.length&&heap[r][0]<heap[m][0])m=r;if(m===n)break;[heap[m],heap[n]]=[heap[n],heap[m]];n=m;}}return top;};
  const [bi,bj]=b;
  while(heap.length){const [,k]=pop();if(closed[k])continue;closed[k]=1;if(k===t)break;
    const i=k%NX,j=(k/NX)|0;
    for(const [di,dj,w] of [[1,0,1],[-1,0,1],[0,1,1],[0,-1,1],[1,1,1.414],[1,-1,1.414],[-1,1,1.414],[-1,-1,1.414]]){
      const ii=i+di,jj=j+dj;if(ii<0||jj<0||ii>=NX||jj>=NZ)continue;const kk=idx(ii,jj);if(!ok(kk)||closed[kk])continue;
      const c=g[k]+w*(1+3/Math.max(dist[kk],1));
      if(c<g[kk]){g[kk]=c;from[kk]=k;push(c+Math.hypot(ii-bi,jj-bj),kk);}}}
  if(from[t]<0&&s!==t)return null;
  const p=[];for(let k=t;k!==-1;k=from[k])p.push([cx(k%NX),cz((k/NX)|0)]);return p.reverse();}
function los(a,b){const n=Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])*2);for(let q=0;q<=n;q++){const x=a[0]+(b[0]-a[0])*q/n,z=a[1]+(b[1]-a[1])*q/n;const [i,j]=cell(x,z);if(dist[idx(i,j)]<CL)return false;}return true;}
function smooth(p){const out=[p[0]];let i=0;while(i<p.length-1){let j=p.length-1;while(j>i+1&&!los(p[i],p[j]))j--;out.push(p[j]);i=j;}return out;}
const res=[];let prev=null;
for(const st of D.TOUR){
  const sp=snap(st.p),P=[cx(sp[0]),cz(sp[1])];
  if(!prev){res.push({id:st.id,p:P,moved:Math.hypot(P[0]-st.p[0],P[1]-st.p[1]).toFixed(1)});prev=P;continue;}
  let leg=[prev];let fail=null;
  for(const goal of [...(st.via||[]),st.p]){
    const gs=snap(goal),seg=astar(snap(leg[leg.length-1]),gs);
    if(!seg){fail=goal;break;}leg=leg.concat(seg.slice(1));}
  const sm=smooth(leg);
  res.push({id:st.id,p:P,moved:Math.hypot(P[0]-st.p[0],P[1]-st.p[1]).toFixed(1),fail,via:sm.slice(1,-1).map(([x,z])=>[Math.round(x*2)/2,Math.round(z*2)/2])});
  prev=P;
}
window.__plan=res;
return JSON.stringify({tris,res});
})()
