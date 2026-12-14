"""U-shaped winder stair visualization, explicit dimensions in metres. Not structural design or walkable navmesh."""
import math,json,sys
from pathlib import Path
from build import build

def geometry(width=1.82,depth=2.07,rise=3.,going=.2275,flights=2):
    vals=(width,depth,rise,going)
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals) or not 1.5<=width<=3 or not 2<=depth<=4 or not 2.5<=rise<=4 or not .20<=going<=.35 or depth-4*going<.55 or type(flights)!=int or not 1<=flights<=4:raise ValueError('階段寸法範囲外')
    w=width/2; j=4*going; h=rise/14; d=depth-j
    if not .13<=h<=.24:raise ValueError('蹴上範囲外')
    # 4 lower straight treads, 5 fan sectors, 4 upper straight treads, 14th rise to upper floor.
    polys=[]
    for k in range(4):polys.append([(w,k*going),(width,k*going),(width,(k+1)*going),(w,(k+1)*going)])
    def ray(a):
        c,s=math.cos(a),math.sin(a); t=min(w/abs(c) if abs(c)>1e-9 else math.inf,d/s if s>1e-9 else math.inf)
        return (w+t*c,j+t*s)
    corners=[(math.atan2(d,w),(width,depth)),(math.pi-math.atan2(d,w),(0,depth))]
    for k in range(5):
        a,b=k*math.pi/5,(k+1)*math.pi/5
        polys.append([(w,j),ray(a),*[p for t,p in corners if a+1e-9<t<b-1e-9],ray(b)])
    for k in range(4):
        z=j-k*going;polys.append([(0,z),(w,z),(w,z-going),(0,z-going)])
    return polys,h

def area(p):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2

def model(**s):
    w,d,r,g,f=(s.get(k,v) for k,v in [('width',1.82),('depth',2.07),('rise',3.),('going',.2275),('flights',2)])
    pp,h=geometry(w,d,r,g,f); faces=[]
    def face(name,p,col,fin,layer='interior'):
        faces.append(dict(id=len(faces)+1,name=name,pts=p,color=col,kind='wood' if fin=='stair' else 'solid',repeat=180,rotation=0,layer=layer,finish=fin,part_id='stair',status='概略・形状推定'))
    def slab(name,p,y,t,col,fin):
        top=[[x,y,z] for x,z in p]; bot=[[x,y-t,z] for x,z in p]
        for k in range(1,len(p)-1):
            face(name,[top[0],top[k],top[k+1]],col,fin);face(name,[bot[0],bot[k+1],bot[k]],col,fin)
        for k in range(len(p)):
            l=(k+1)%len(p);face(name,[top[k],top[l],bot[l],bot[k]],col,fin)
    for i in range(f):
        for k,p in enumerate(pp):
            # alternating flights vertically, each identical U footprint, upper landing at left.
            # At intermediate floor switch lanes through the shared landing, not a stair walk implementation.
            slab(f'{i+1}F→{i+2}F 踏板{k+1}',p,i*r+(k+1)*h,.065,'#b4a38a','stair')
    for i in range(f+1):slab(f'{i+1}F 踊り場（位置仮）',[(0,-1.1),(w,-1.1),(w,0),(0,0)] if i==f else ([(w,-1.1),(2*w,-1.1),(2*w,0),(w,0)] if i==0 else [(0,-1.1),(2*w,-1.1),(2*w,0),(0,0)]),i*r,.16,'#d5d6d2','floor')
    # simple shaft envelope guides only: leave open for inspection; not actual walls or rails.
    return {'model':{'faces':faces,'center':[w,f*r/2,(d-1.1)/2],'camera':{'r':10,'az':1.0,'el':.32},'custom':{}},'project':{'warnings':[f'回り階段の概略試験モデル。14蹴上/階・踏面{g*1000:g}mm・階高{r*1000:g}mm。','平面外形/回り部分の割付・踊り場は近似、実際の有効幅・手摺・頭上・支持構造は未照合。歩行衝突は未実装。','実物件全体の内観ではない。ドローン探索/回転のみ。']}}
if __name__=='__main__':
    out=Path(sys.argv[1]);raw=Path(sys.argv[2]);params=json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv)>3 else {}; data=model(**params)
    if out.exists() or raw.exists():raise ValueError('既存成果上書き禁止')
    with raw.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False)
    print(build(raw,out))
