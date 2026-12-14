const nav=__NAV__, R=.18,EYE=1.52;let walkZone=0;
const [sx,sz,ex,ez]=nav.stair.rect;
function safeFloor(i,x,z){const f=nav.floors[i];if(!f.rooms.some(([,a,b,c,d])=>x>=a-1e-8&&x<=c+1e-8&&z>=b-1e-8&&z<=d+1e-8))return false;
if(f.blocks.some(([axis,at,a,b])=>{const p=axis==='x'?x:z,q=axis==='x'?z:x;return Math.hypot(p-at,Math.max(a-q,0,q-b))<R-1e-8}))return false;
return !f.obstacles.some(([a,b,c,d])=>Math.hypot(Math.max(a-x,0,x-c),Math.max(b-z,0,z-d))<R-1e-8)}
const stairZ=z=>z>=sz+.04+R&&z<=ez-.04-R;
function nextZone(zone,x,z,nx,nz){
 if(zone===-1){if(!stairZ(nz))return null;if(nx>=sx&&nx<=ex)return -1;if(nx<sx&&safeFloor(0,nx,nz))return 0;if(nx>ex&&safeFloor(1,nx,nz))return 1;return null}
 if(safeFloor(zone,nx,nz))return zone;
 if(stairZ(nz)&&nx>=sx&&nx<=ex&&((zone===0&&x<=sx)||(zone===1&&x>=ex)))return -1;
 return null;
}
function heightAt(zone,x){return EYE+(zone===-1?nav.stair.rise*Math.max(0,Math.min(1,(x-sx)/(ex-sx))):nav.floors[zone].level)}
function travel(delta){if(!walking){center=add(center,delta);return}const eye=cameraEye();let x=eye[0],z=eye[2];const steps=Math.max(1,Math.ceil(Math.hypot(delta[0],delta[2])/.04));for(let i=0;i<steps;i++){const nx=x+delta[0]/steps,nz=z+delta[2]/steps;const next=nextZone(walkZone,x,z,nx,nz);if(next===null)break;x=nx;z=nz;walkZone=next}center=add(center,[x-eye[0],heightAt(walkZone,x)-eye[1],z-eye[2]]);$('hint').textContent=walkZone===-1?'階段移動中':'室内歩行 '+(walkZone+1)+'F：WASD・矢印 ／ 壁・家具簡易判定';}
function roomWalk(i,j){setExplore(false);setCut(false);setExteriorOnly(false);siteVisible=false;levelFilter=null;const [,a,b,c,d]=nav.floors[i].rooms[j];let pt=null;for(const u of [.5,.75,.25,.85,.15])for(const v of [.5,.75,.25,.85,.15]){const x=a+(c-a)*u,z=b+(d-b)*v;if(!pt&&safeFloor(i,x,z))pt=[x,z]}if(!pt){$('hint').textContent='安全な初期位置なし';return}const [x,z]=pt;camera={r:1,az:1.12,el:0,ortho:false};center=[x-Math.sin(1.12),heightAt(i,x),z-Math.cos(1.12)];setExplore(true);walking=true;walkZone=i;$('hint').textContent='室内歩行 '+(i+1)+'F：WASD・矢印 ／ 壁・家具簡易判定';draw()}
const select=$('rooms');nav.floors.forEach((f,i)=>f.rooms.forEach((r,j)=>{const o=document.createElement('option');o.value=`${i},${j}`;o.textContent=`${i+1}F ${r[0]}`;select.append(o)}));function chosen(){return select.value.split(',').map(Number)}select.onchange=()=>roomWalk(...chosen());$('roomSelect').onclick=()=>roomWalk(...chosen());$('roomTop').onclick=()=>{setExplore(false);setCut(true);setExteriorOnly(false);siteVisible=false;levelFilter=chosen()[0];camera={r:20,az:.22,el:1.12,ortho:true};fitView(false);camera.r*=.82;draw()};new ResizeObserver(()=>draw()).observe(canvas);refresh().then(()=>{if(faces.length)roomWalk(0,0)});
