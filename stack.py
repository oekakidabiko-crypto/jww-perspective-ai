"""Explicit multi-floor room and straight staircase model; metres; no CAD inference."""
import json, math, sys, tempfile
from pathlib import Path
from multi import assemble
from build import build

def stack(s):
    floors=s['floors']; st=s['stair']; faces=[]; nav=[]
    if len(floors)!=2: raise ValueError('試験版は2階のみ')
    def n(v):
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>50:raise ValueError('数値不正')
        return round(v,6)
    x0,z0,x1,z1=map(n,st['rect']); rise=n(floors[1]['level']); steps=st['steps']; run=x1-x0
    if floors[0]['level']!=0 or not 2.5<=rise<=4 or not 1.0<=z1-z0<=2.0 or not 3<=run<=8 or type(steps)!=int or not 12<=steps<=24 or not .13<=rise/steps<=.22 or not .20<=run/steps<=.35:raise ValueError('階段寸法範囲外')
    # Direction is +X. Each endpoint must be a single full-width floor-level doorway at the stair boundary.
    for i,f in enumerate(floors):
        m,a=assemble(f['plan']); level=n(f['level']); h=a['ceiling']; at=(x0,x1)[i]
        if i==0 and h+.08>rise:raise ValueError('階間高さ不足')
        rooms=a['rooms']; tol=1e-6
        if any(max(x0,r[1])<min(x1,r[3])-tol and max(z0,r[2])<min(z1,r[4])-tol for r in rooms):raise ValueError('階段領域に床が重複')
        matching=[r for r in rooms if abs(r[3 if i==0 else 1]-at)<tol and r[2]<=z0 and r[4]>=z1]
        ops=[o for o in f['plan']['openings'] if o['axis']=='x' and abs(o['at']-at)<tol and abs(o['start']-z0)<tol and abs(o['width']-(z1-z0))<tol and o['sill']==0 and o['height']>=1.9]
        if len(matching)!=1 or len(ops)!=1:raise ValueError('階段端部と床開口が不一致')
        blocks=[]
        for axis,b,p,q in a['blocks']:
            if axis=='x' and abs(b-at)<tol and p<z1-.04 and q>z0+.04:
                if p<z0+.04:blocks.append([axis,b,p,z0+.04])
                if q>z1-.04:blocks.append([axis,b,z1-.04,q])
            else:blocks.append([axis,b,p,q])
        # Existing furniture boxes: individual consecutive six faces, conservative bounding boxes.
        ff=m['model']['faces']; obs=[]; k=0
        while k<len(ff):
            group=ff[k:k+6]
            if len(group)==6 and all(v['name']==group[0]['name'] and v['finish']=='furniture' for v in group):
                pts=[p for v in group for p in v['pts']]; lo=[min(p[j] for p in pts) for j in range(3)];hi=[max(p[j] for p in pts) for j in range(3)]
                if hi[1]>.05 and lo[1]<1.8 and hi[0]-lo[0]>1e-6 and hi[2]-lo[2]>1e-6:obs.append([lo[0],lo[2],hi[0],hi[2]])
                k+=6
            else:k+=1
        for v in ff:
            v['id']=len(faces)+1;v['pts']=[[x,y+level,z] for x,y,z in v['pts']];v['name']=f'{i+1}F '+v['name'];v['part_id']=f'floor:{i}';faces.append(v)
        nav.append(dict(rooms=rooms,blocks=blocks,obstacles=obs,level=level,ceiling=h))
    def face(name,p,color,fin):faces.append(dict(id=len(faces)+1,name=name,pts=p,color=color,kind='wood' if fin=='stair' else 'solid',repeat=180,rotation=0,layer='interior',finish=fin,part_id='stair',status='架空試験・推定仕様'))
    def box(name,a,b,c,w,h,d,color,fin):
        p=[[a,b,c],[a+w,b,c],[a+w,b,c+d],[a,b,c+d],[a,b+h,c],[a+w,b+h,c],[a+w,b+h,c+d],[a,b+h,c+d]]
        for ii in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:face(name,[p[j] for j in ii],color,fin)
    for k in range(steps):
        a=x0+run*k/steps;b=x0+run*(k+1)/steps;y=rise*(k+1)/steps
        box(f'階段 {k+1}',a,y-.11,z0,b-a,.11,z1-z0,'#b99571','stair')
        if k%3==0 or k==steps-1:
            for z in (z0,z1-.045):box('手摺支柱',a,y,z,.045,.95,.045,'#3c4444','rail')
    for z in (z0+.0225,z1-.0225):
        face('傾斜手摺',[[x0,.95,z],[x1,rise+.95,z],[x1,rise+1.02,z],[x0,1.02,z]],'#3c4444','rail')
    pts=[p for f in faces for p in f['pts']]; center=[(min(p[j] for p in pts)+max(p[j] for p in pts))/2 for j in range(3)]
    model={'model':{'faces':faces,'center':center,'camera':{'r':22,'az':.8,'el':.5},'custom':{}},'project':{'warnings':['架空2階建て・直階段の試験。図面自動解釈ではない。','室内歩行は壁と家具の簡易矩形・階段通路判定。階段の目線高は連続補間、段差/頭上/構造安全/壁厚/扉は未検証。','色・材質・家具は仮仕様。']}}
    return model,dict(floors=nav,stair=dict(rect=[x0,z0,x1,z1],rise=rise,steps=steps))

def render(s,out,prepared=None):
    m,nav=stack(s)
    if prepared is not None:
        if [(f["id"],f["pts"],f.get("part_id")) for f in prepared["model"]["faces"]]!=[(f["id"],f["pts"],f.get("part_id")) for f in m["model"]["faces"]]:raise ValueError("歩行モデルの形状不一致")
        m=prepared
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'m.json'; b=Path(t)/'v.html';p.write_text(json.dumps(m,ensure_ascii=False));build(p,b);h=b.read_text()
    def sub(a,b):
        nonlocal h
        if a not in h:raise ValueError('テンプレート不一致 '+a[:60])
        h=h.replace(a,b,1)
    sub('<button id="viewToggle"','<select id="rooms" aria-label="部屋"></select><button id="roomSelect">室内歩行</button><button id="roomTop">階別俯瞰</button><button id="viewToggle"')
    sub('<button id="refresh">更新（JSON読込）</button>','<button id="refresh" hidden>更新（JSON読込）</button>')
    sub('let interiorCut=false','let walking=false,levelFilter=null;let interiorCut=false')
    sub('const visibleFace=f=>','const visibleFace=f=>(levelFilter===null||f.part_id===`floor:${levelFilter}`||f.part_id===\'stair\')&&')
    sub('function setExplore(on){','function setExplore(on){if(!on){walking=false;levelFilter=null;}')
    sub('center=add(center,mul([-Math.sin(camera.az),0,-Math.cos(camera.az)],-e.deltaY*.012))','travel(mul([-Math.sin(camera.az),0,-Math.cos(camera.az)],-e.deltaY*.012))')
    sub('center=add(center,mul(d,e.shiftKey?3:0.8))','travel(mul(d,e.shiftKey?3:0.4))')
    js=Path(__file__).with_name('walk.js').read_text().replace('__NAV__',json.dumps(nav,ensure_ascii=False).replace('<','\\u003c'))
    sub('bindRefresh(refresh);new ResizeObserver(()=>draw()).observe(canvas);refresh();',js)
    with Path(out).open('x',encoding='utf8') as f:f.write(h)
    return len(m['model']['faces'])
if __name__=='__main__':print(render(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2]))
