"""Optional rectangular LDK geometry helper; dimensions in metres. No network."""
import json, math, argparse, re
from pathlib import Path

def make(s):
    def n(v,a,b):
        if type(v) not in (int,float) or not math.isfinite(v) or not a<=v<=b: raise ValueError('寸法範囲外')
        return v
    W=n(s['width'],2,20); D=n(s['depth'],2,20); H=n(s['ceiling'],2,5)
    c=s['finish']; required=('floor','wall','ceiling','frame','cabinet')
    if any(not re.fullmatch('#[0-9a-fA-F]{6}',c[k]) for k in required):raise ValueError('色形式')
    faces=[]
    def face(name,pts,col,kind='solid',fin='wall',layer='interior'):
        faces.append(dict(id=len(faces)+1,name=name,pts=pts,color=col,kind=kind,repeat=180 if kind=='wood' else 1000,rotation=0,layer=layer,finish=fin,status='架空試験・推定仕様'))
    def box(name,x,y,z,w,h,d,col,kind='solid',fin='furniture',layer='interior'):
        a=[x,y,z]; b=[x+w,y,z]; cc=[x+w,y,z+d]; dd=[x,y,z+d]; e=[x,y+h,z]; f=[x+w,y+h,z]; g=[x+w,y+h,z+d]; hh=[x,y+h,z+d]
        for p in ([a,b,cc,dd],[e,hh,g,f],[a,e,f,b],[b,f,g,cc],[cc,g,hh,dd],[dd,hh,e,a]):face(name,p,col,kind,fin,layer)
    box('床',0,-.09,0,W,.09,D,c['floor'],'wood','floor')
    face('天井',[[0,H,0],[W,H,0],[W,H,D],[0,H,D]],c['ceiling'],fin='ceiling')
    walls={'north':(W,lambda u,y:[u,y,0]),'south':(W,lambda u,y:[u,y,D]),'west':(D,lambda u,y:[0,y,u]),'east':(D,lambda u,y:[W,y,u])}
    if any(o['wall'] not in walls for o in s['openings']):raise ValueError('不明な壁')
    for wall,(L,pt) in walls.items():
        ops=[]
        for o in s['openings']:
            if o['wall']!=wall:continue
            x=n(o['start'],0,L); w=n(o['width'],.2,L); y=n(o['sill'],0,H); h=n(o['height'],.2,H)
            if x+w>L+1e-8 or y+h>H+1e-8:raise ValueError('開口が壁外')
            if any(x<b and x+w>a and y<d and y+h>c0 for a,b,c0,d in ops):raise ValueError('開口重複')
            ops.append((x,x+w,y,y+h))
        xs=sorted({0,L,*[v for a,b,_,_ in ops for v in (a,b)]}); ys=sorted({0,H,*[v for _,_,a,b in ops for v in (a,b)]})
        def rect(name,a,b,y,t,col,fin,layer='interior'):
            if b-a>1e-8 and t-y>1e-8:face(name,[pt(a,y),pt(b,y),pt(b,t),pt(a,t)],col,fin=fin,layer=layer)
        for a,b in zip(xs,xs[1:]):
            for y,t in zip(ys,ys[1:]):
                if not any(i<=(a+b)/2<=j and k<=(y+t)/2<=l for i,j,k,l in ops):rect(wall+' 壁',a,b,y,t,c['wall'],'wall')
        for a,b,y,t in ops:
            if y==0:continue # door opening, no fictitious leaf
            k=.045
            for l,r,lo,hi in [(a,a+k,y,t),(b-k,b,y,t),(a+k,b-k,y,y+k),(a+k,b-k,t-k,t),((a+b)/2-k/2,(a+b)/2+k/2,y+k,t-k)]:rect(wall+' サッシ',l,r,lo,hi,c['frame'],'frame')
            # open aperture for the lightweight opaque-material viewer; no fake opaque glass.
    # furnishings only for the stated sample-sized room, optional and non-overlapping
    if W>=6.5 and D>=4.2:
        box('キッチン',W-2.55,.0,.15,2.4,.85,.65,c['cabinet'],'wood')
        box('カウンター天板',W-2.58,.85,.12,2.46,.05,.71,'#eee9df')
        box('冷蔵庫',W-.75,0,.95,.65,1.78,.63,'#b8bdbe')
        box('ダイニング天板',W-3.1,.72,2.0,1.55,.045,.8,'#b89370','wood')
        for x in [W-3.05,W-1.65]:
            for z in [2.05,2.7]:box('テーブル脚',x,0,z,.065,.72,.065,'#414342')
        for x in [W-3,W-2.15]:
            for z in [1.48,2.94]:
                box('椅子座',x,.43,z,.44,.08,.43,'#c5bcb0');box('椅子背',x,.51,z+(.36 if z>2 else 0),.44,.38,.07,'#c5bcb0')
                for a in (x,x+.38):
                    for b in (z,z+.37):box('椅子脚',a,0,b,.045,.43,.045,'#584b3d')
        box('ソファ座',.32,.18,1.5,1.0,.28,2.15,'#c7c5bc');box('ソファ背',.32,.46,1.5,.19,.48,2.15,'#a6aca4')
        for z in (1.5,3.47):box('ソファ肘',.51,.46,z,.81,.24,.18,'#a6aca4')
        box('ローテーブル',1.65,.36,2.08,1.1,.05,.65,'#bb9676','wood')
        for x in (1.68,2.63):
            for z in (2.12,2.65):box('ローテーブル脚',x,0,z,.06,.36,.06,'#464b46')
        box('ラグ',1.4,.003,1.65,1.85,.008,1.8,'#c9c1ae')
        box('TV台',3.05,0,.18,1.2,.42,.42,c['cabinet'],'wood');box('TV',3.10,.45,.28,1.1,.62,.06,'#343b40')
        box('梁・意匠例',0,H-.16,2.15,W,.16,.16,'#b18d65','wood','beam')
    return {'model':{'faces':faces,'center':[W/2,H/2,D/2],'camera':{'r':12,'az':.8,'el':.45},'custom':{}},'project':{'warnings':['架空の木造住宅LDK・寸法と材質は仮定','構造部材は意匠表現のみ。窓ガラス・他室・外皮は省略','実図面対応・構造安全性は未検証']}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('output');a=p.parse_args();out=Path(a.output);m=make(json.loads(Path(a.spec).read_text()));
 with out.open('x',encoding='utf8') as f:json.dump(m,f,ensure_ascii=False)
