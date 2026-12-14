"""Rectilinear room assembly; only explicit room rectangles and openings, no CAD inference."""
import json,math,re,sys,tempfile
from pathlib import Path
from build import build
from ldk_base import make as ldk

def assemble(s):
 def num(v,a,b):
  if type(v) not in (int,float) or not math.isfinite(v) or not a<=v<=b:raise ValueError('寸法範囲外')
  return round(v,6)
 H=num(s['ceiling'],2,5); c=s['finish']; rooms=[]; names=set(); faces=[]; walls=[]; blocks=[]
 for k in ('floor','wall','ceiling','frame','cabinet'):
  if not re.fullmatch(r'#[0-9a-fA-F]{6}',c[k]):raise ValueError('色形式')
 if not 1<=len(s['rooms'])<=30:raise ValueError('室数')
 for r in s['rooms']:
  n=r['name']; a,b,d,e=[num(v,-50,50) for v in r['rect']]
  if not isinstance(n,str) or not n or len(n)>60 or n in names or d-a<1 or e-b<1:raise ValueError('室名・室寸法')
  if any(max(a,x)<min(d,u) and max(b,z)<min(e,v) for _,x,z,u,v in rooms):raise ValueError('部屋重複')
  names.add(n);rooms.append((n,a,b,d,e))
 def face(n,pts,col,fin,kind='solid'):
  faces.append(dict(id=len(faces)+1,name=n,pts=pts,color=col,kind=kind,repeat=180 if kind=='wood' else 1000,rotation=0,layer='interior',finish=fin,status='架空試験・推定仕様'))
 def box(n,x,y,z,w,h,d,col,fin='furniture',kind='solid'):
  a=[x,y,z];b=[x+w,y,z];c0=[x+w,y,z+d];dd=[x,y,z+d];e=[x,y+h,z];f=[x+w,y+h,z];g=[x+w,y+h,z+d];hh=[x,y+h,z+d]
  for p in ([a,b,c0,dd],[e,hh,g,f],[a,e,f,b],[b,f,g,c0],[c0,g,hh,dd],[dd,hh,e,a]):face(n,p,col,fin,kind)
 sides={}
 for n,a,b,d,e in rooms:
  box(n+' 床',a,-.08,b,d-a,.08,e-b,c['floor'],'floor','wood');face(n+' 天井',[[a,H,b],[d,H,b],[d,H,e],[a,H,e]],c['ceiling'],'ceiling')
  for axis,at,lo,hi in [('x',a,b,e),('x',d,b,e),('z',b,a,d),('z',e,a,d)]:sides.setdefault((axis,at),[]).append((lo,hi,n))
  if n=='LDK':
   old=ldk(dict(width=d-a,depth=e-b,ceiling=H,finish=c,openings=[]))
   for f in old['model']['faces']:
    if f['finish'] in ('furniture','beam'):
     face(n+' '+f['name'],[[x+a,y,z+b] for x,y,z in f['pts']],f['color'],f['finish'],f['kind'])
  elif n=='洋室' and d-a>=3 and e-b>=3:
   box('ベッド台',a+.35,0,b+.35,1.5,.3,2.0,c['cabinet'],'furniture','wood');box('マットレス',a+.35,.3,b+.35,1.5,.19,2,'#e5e2d8');box('掛布団',a+.35,.49,b+.85,1.5,.07,1.5,'#b3babb');box('枕',a+.5,.49,b+.45,1.15,.12,.35,'#f6f3ea');box('収納',d-.65,0,b+.25,.6,2,1.8,c['cabinet'],'furniture','wood')
 # split collinear room boundaries; each shared segment rendered once.
 for (axis,at),intervals in sides.items():
  pts=sorted({v for a,b,_ in intervals for v in (a,b)})
  for a,b in zip(pts,pts[1:]):
   owners=[n for lo,hi,n in intervals if lo<=(a+b)/2<=hi]
   if owners:walls.append(dict(axis=axis,at=at,lo=a,hi=b,owners=owners,ops=[]))
 for o in s['openings']:
  axis=o['axis'];at=num(o['at'],-50,50);a=num(o['start'],-50,50);w=num(o['width'],.2,30);y=num(o['sill'],0,H);h=num(o['height'],.2,H)
  b=round(a+w,6);t=round(y+h,6)
  matches=[v for v in walls if v['axis']==axis and v['at']==at and v['lo']<=a and b<=v['hi']]
  if len(matches)!=1 or t>H:raise ValueError('開口が壁外または壁境界を横断')
  wall=matches[0]
  if any(a<q[1] and b>q[0] and y<q[3] and t>q[2] for q in wall['ops']):raise ValueError('開口重複')
  wall['ops'].append((a,b,y,t))
 for v in walls:
  axis,at,lo,hi=v['axis'],v['at'],v['lo'],v['hi']; ops=v['ops']; label='・'.join(v['owners'])
  def pt(u,y):return [at,y,u] if axis=='x' else [u,y,at]
  def rect(n,a,b,y,t,col,fin):
   if b-a>1e-7 and t-y>1e-7:face(n,[pt(a,y),pt(b,y),pt(b,t),pt(a,t)],col,fin)
  us=sorted({lo,hi,*[x for a,b,_,_ in ops for x in (a,b)]});ys=sorted({0,H,*[x for _,_,a,b in ops for x in (a,b)]})
  for a,b in zip(us,us[1:]):
   for y,t in zip(ys,ys[1:]):
    if not any(i<(a+b)/2<j and k<(y+t)/2<l for i,j,k,l in ops):rect(label+' 壁',a,b,y,t,c['wall'],'wall')
  for a,b,y,t in ops:
   k=.04
   for l,r,p,q in [(a,a+k,y,t),(b-k,b,y,t),(a+k,b-k,t-k,t)]:rect(label+' 枠',l,r,p,q,c['frame'],'frame')
   if y>0:
    rect(label+' 窓下枠',a+k,b-k,y,y+k,c['frame'],'frame');rect(label+' 窓中桟',(a+b)/2-k/2,(a+b)/2+k/2,y+k,t-k,c['frame'],'frame')
  # only floor-level sufficiently tall interior doorways are walkable; outside exits stop at shell.
  passes=sorted((a+.04,b-.04) for a,b,y,t in ops if len(v['owners'])==2 and y==0 and t>=1.85 and b-a>.44)
  cursor=lo
  for a,b in passes:
   if a>cursor:blocks.append([axis,at,cursor,a])
   cursor=max(cursor,b)
  if cursor<hi:blocks.append([axis,at,cursor,hi])
 xmin=min(r[1] for r in rooms);zmin=min(r[2] for r in rooms);xmax=max(r[3] for r in rooms);zmax=max(r[4] for r in rooms)
 return {'model':{'faces':faces,'center':[(xmin+xmax)/2,H/2,(zmin+zmax)/2],'camera':{'r':20,'az':.8,'el':.45},'custom':{}},'project':{'warnings':['架空の矩形複数室・壁厚/ガラス/建具扉/構造/家具衝突は未実装','室内歩行は壁・開口のみ衝突判定。外部へ出る扉は通行不可','図面自動解釈・実木造検証未実施']}}, {'rooms':rooms,'blocks':blocks,'ceiling':H,'shared':sum(len(v['owners'])==2 for v in walls)}

def render(s,out):
 m,nav=assemble(s)
 with tempfile.TemporaryDirectory() as tmp:
  src=Path(tmp)/'model.json';base=Path(tmp)/'base.html';src.write_text(json.dumps(m,ensure_ascii=False));build(src,base)
  h=base.read_text().replace('図面3Dビューア｜ローカル','架空木造住宅｜複数室試験')
  h=h.replace('<button id="viewToggle"','<button id="roomSelect">室内歩行</button><button id="roomTop">間取り俯瞰</button><button id="viewToggle"')
  # Geometry-dependent collision map is fixed to this delivery; arbitrary model refresh disabled.
  h=h.replace('<button id="refresh">更新（JSON読込）</button>','<button id="refresh" hidden>更新（JSON読込）</button>')
  h=h.replace('let interiorCut=false','let walking=false;let interiorCut=false')
  h=h.replace("$('explore').onclick=()=>", "$('explore').onclick=()=>")
  h=h.replace('function setExplore(on){','function setExplore(on){if(!on)walking=false;')
  h=h.replace('center=add(center,mul([-Math.sin(camera.az),0,-Math.cos(camera.az)],-e.deltaY*.012))','travel(mul([-Math.sin(camera.az),0,-Math.cos(camera.az)],-e.deltaY*.012))')
  h=h.replace('center=add(center,mul(d,e.shiftKey?3:0.8))','travel(mul(d,e.shiftKey?3:0.4))')
  navdata=json.dumps(nav,ensure_ascii=False).replace('<','\\u003c')
  js=r'''const nav=__NAV__;const R=.18;
function safePoint(x,z){if(!nav.rooms.some(([,a,b,c,d])=>x>=a&&x<=c&&z>=b&&z<=d))return false;
return !nav.blocks.some(([axis,at,a,b])=>{let p=axis==='x'?x:z,q=axis==='x'?z:x;return Math.hypot(p-at,Math.max(a-q,0,q-b))<R-1e-8})}
function travel(delta){if(!walking){center=add(center,delta);return}const eye=cameraEye();let x=eye[0],z=eye[2];const steps=Math.max(1,Math.ceil(Math.hypot(delta[0],delta[2])/.04));for(let i=0;i<steps;i++){const nx=x+delta[0]/steps,nz=z+delta[2]/steps;if(safePoint(nx,nz)){x=nx;z=nz}else break}center=add(center,[x-eye[0],0,z-eye[2]])}
function roomWalk(index=0){setExplore(false);setCut(false);setExteriorOnly(false);siteVisible=false;const [,a,b,c,d]=nav.rooms[index];const x=a+(c-a)*.79,z=b+(d-b)*.85;camera={r:1,az:1.12,el:0,ortho:false};center=[x-Math.sin(1.12),1.52,z-Math.cos(1.12)];setExplore(true);walking=true;$('hint').textContent='室内歩行：WASD・矢印・ホイール ／ 壁判定あり（家具は未判定）';draw()}
const select=document.createElement('select');select.id='rooms';select.setAttribute('aria-label','移動先の部屋');nav.rooms.forEach((r,i)=>{const o=document.createElement('option');o.value=i;o.textContent=r[0];select.append(o)});$('roomSelect').before(select);select.onchange=()=>roomWalk(Number(select.value));$('roomSelect').onclick=()=>roomWalk(Number(select.value));$('roomTop').onclick=()=>{setExplore(false);setCut(true);setExteriorOnly(false);siteVisible=false;camera={r:20,az:.22,el:1.12,ortho:true};fitView(false);camera.r*=.77;draw()};new ResizeObserver(()=>draw()).observe(canvas);refresh().then(()=>{if(faces.length)roomWalk()});'''.replace('__NAV__',navdata)
  target='bindRefresh(refresh);new ResizeObserver(()=>draw()).observe(canvas);refresh();'
  if target not in h:raise ValueError('ビューア版不一致')
  h=h.replace(target,js)
  with Path(out).open('x',encoding='utf8') as f:f.write(h)
 return len(m['model']['faces']),nav
if __name__=='__main__':print(render(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2]))
