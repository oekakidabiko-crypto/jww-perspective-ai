"""Evidence-transcribed rectangular massing. Does not interpret drawings automatically."""
import math,re
from build import validate

def require(ok,msg):
    if not ok: raise ValueError(msg)
def seq(v,n):
    return isinstance(v,list) and len(v)==n and all(type(x) in (float,int) and math.isfinite(x) and abs(x)<=900 for x in v)
def source(v):
    require(isinstance(v,str) and 0<len(v.strip())<=300,'出典を明記')
def generate(spec):
    require(spec.get('schema')=='jww-assisted-shell/1','概略外形仕様不正')
    require(spec.get('units')=='m','単位はm')
    require(spec.get('orientation') in ('verified','provisional'),'方位根拠が必要')
    source(spec.get('orientation_source'))
    warnings=spec.get('warnings')
    require(isinstance(warnings,list) and 0<len(warnings)<=30 and all(isinstance(w,str) and 0<len(w)<=500 for w in warnings),'未反映・仮定の明記が必要')
    floors=spec.get('floors')
    require(isinstance(floors,list) and 1<=len(floors)<=12,'階数不正')
    faces=[]
    def add(name,pts,color,finish,kind='solid',outward=None):
        if outward is not None:
            a,b,c=pts[:3];u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
            normal=[u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3] for i in range(3)]
            score=sum(x*y for x,y in zip(normal,outward))
            require(abs(score)>1e-12,'外向き法線を設定できない')
            if score<0:pts=list(reversed(pts))
        face=dict(id=len(faces)+1,name=name,pts=pts,color=color,kind=kind,repeat=300,rotation=0,layer='shell',finish=finish,status='AI補助概略・仮色')
        if profile and finish=='wall' and kind=='siding' and profile['pattern']=='vertical':face.update(rotation=90,repeatUV=True)
        faces.append(face)
    def mat(v):
        require(isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',v),'色不正')
        return v
    wall=mat(spec.get('wall_color','#b5babd')); roofcol=mat(spec.get('roof_color','#51575c'))
    profile=spec.get('wall_profile')
    if profile is not None:
        require(isinstance(profile,dict) and profile.get('pattern') in ('vertical','default'),'外壁模様不正')
        source(profile.get('source'))
        require(seq([profile.get('plinth_height')],1) and 0<=profile['plinth_height']<=10,'巾木高さ不正')
        mat(profile.get('plinth_color'))
    def horiz(name,r,y,color,finish,up=False):
        a,b,c,d=r
        add(name,[[a,y,b],[c,y,b],[c,y,d],[a,y,d]],color,finish,outward=[0,1 if up else -1,0])
    def difference(r,s,y,name):
        # Exposed slab / soffit only: partition on intersecting footprint boundaries.
        a,b,c,d=r; A,B,C,D=s
        X=sorted({a,c,*[x for x in (A,C) if a<x<c]}); Z=sorted({b,d,*[z for z in (B,D) if b<z<d]})
        for x,X1 in zip(X,X[1:]):
            for z,Z1 in zip(Z,Z[1:]):
                if not (A<(x+X1)/2<C and B<(z+Z1)/2<D):
                    horiz(name,[x,z,X1,Z1],y,wall,'floor',up=name=='下階露出屋上')
    previous=None
    for i,f in enumerate(floors):
        require(isinstance(f,dict),'階仕様不正')
        source(f.get('source')); r=f.get('rect'); h=f.get('levels')
        require(seq(r,4) and r[0]<r[2] and r[1]<r[3] and min(r[2]-r[0],r[3]-r[1])>=.05,'階外形不正')
        require(seq(h,2) and h[1]-h[0]>=.05,'階高さ不正')
        a,b,c,d=r; bottom,top=h
        plinth=bottom+profile['plinth_height'] if profile else bottom
        require(plinth<top,'巾木が階高以上')
        if previous:
            pr,ph=previous
            require(bottom==ph[1],'階境界の隙間/重複')
            require(min(c,pr[2])>max(a,pr[0]) and min(d,pr[3])>max(b,pr[1]),'上下階が接続しない')
            difference(pr,r,bottom,'下階露出屋上');difference(r,pr,bottom,'張出し下面')
        else:horiz('底面',r,bottom,wall,'floor')
        previous=(r,h)
        openings=f.get('openings',[])
        require(isinstance(openings,list) and len(openings)<=80,'開口数不正')
        for o in openings:
            require(isinstance(o,dict) and o.get('side') in ('N','S','E','W'),'開口方位不正')
            source(o.get('source'))
            require(o.get('type') in ('window','door','shutter','vent'),'開口種別不正')
        for side,L,point in [('N',c-a,lambda u,y:[a+u,y,b]),('S',c-a,lambda u,y:[a+u,y,d]),('W',d-b,lambda u,y:[a,y,b+u]),('E',d-b,lambda u,y:[c,y,b+u])]:
            opens=[o for o in openings if o['side']==side]
            rects=[]
            for o in opens:
                q=o.get('rect')
                require(seq(q,4) and 0<=q[0]<q[2]<=L and bottom<=q[1]<q[3]<=top and min(q[2]-q[0],q[3]-q[1])>=.02,'開口が壁の範囲外')
                require(not any(min(q[2],p[2])>max(q[0],p[0]) and min(q[3],p[3])>max(q[1],p[1]) for p in rects),'開口重複')
                rects.append(q)
            U=sorted({0,L,*[v for p in rects for v in (p[0],p[2])]}); Y=sorted({bottom,top,plinth,*[v for p in rects for v in (p[1],p[3])]})
            def vertical(name,q,color,finish,kind='solid'):
                u,y,v,z=q
                pts=[point(u,y),point(v,y),point(v,z),point(u,z)]
                if side in ('N','E'):pts.reverse()
                add(f'{i+1}階{side} {name}',pts,color,finish,kind)
            # Coalesce consecutive empty cells into wall strips. This preserves the
            # area and avoids hundreds of needless texture/drawing boundaries.
            def wallstrip(key,y0,y1):
                u,v,base=key
                vertical('外壁 巾木' if base else '外壁',[u,y0,v,y1],profile['plinth_color'] if base else wall,'wall','solid' if base else 'siding')
            active={}
            for y,z in zip(Y,Y[1:]):
                runs=[]
                for u,v in zip(U,U[1:]):
                    if not any(p[0]<(u+v)/2<p[2] and p[1]<(y+z)/2<p[3] for p in rects):
                        if runs and runs[-1][1]==u:runs[-1]=(runs[-1][0],v)
                        else:runs.append((u,v))
                runs=[(u,v,z<=plinth) for u,v in runs]
                for key in list(active):
                    if key not in runs:
                        y0,y1=active.pop(key);wallstrip(key,y0,y1)
                for key in runs:
                    active[key]=(active[key][0],z) if key in active else (y,z)
            for key,(y0,y1) in active.items():wallstrip(key,y0,y1)
            for o,p in zip(opens,rects):
                # Opening fill occupies only the omitted rectangle (no overlapping solid wall).
                vertical(o['type'],p,mat(o.get('color',{'window':'#52717d','door':'#8a7664','shutter':'#969da0','vent':'#53595c'}[o['type']])),o['type'])
    roof=spec.get('roof')
    require(isinstance(roof,dict),'屋根情報が必要');source(roof.get('source'))
    typ=roof.get('type')
    require(typ in ('flat','gable'),'屋根形式未対応')
    a,b,c,d=r; y=h[1]
    if typ=='flat':horiz('陸屋根',r,y,roofcol,'roof',up=True)
    else:
        axis=roof.get('ridge_axis');rise=roof.get('rise')
        require(axis in ('X','Z') and seq([rise],1) and .02<=rise<=100 and y+rise<=900,'棟軸/高さ不正')
        # Ridge over rectangle center. No inferred eaves; explicitly modeled only as approximate.
        if axis=='Z':
            m=(a+c)/2
            for z in (b,d):add('妻壁',[[a,y,z],[c,y,z],[m,y+rise,z]],wall,'wall','siding',outward=[0,0,-1 if z==b else 1])
            add('屋根西',[[a,y,b],[a,y,d],[m,y+rise,d],[m,y+rise,b]],roofcol,'roof','siding',outward=[0,1,0])
            add('屋根東',[[m,y+rise,b],[m,y+rise,d],[c,y,d],[c,y,b]],roofcol,'roof','siding',outward=[0,1,0])
        else:
            m=(b+d)/2
            for x in (a,c):add('妻壁',[[x,y,b],[x,y,d],[x,y+rise,m]],wall,'wall','siding',outward=[-1 if x==a else 1,0,0])
            add('屋根北',[[a,y,b],[c,y,b],[c,y+rise,m],[a,y+rise,m]],roofcol,'roof','siding',outward=[0,1,0])
            add('屋根南',[[a,y+rise,m],[c,y+rise,m],[c,y,d],[a,y,d]],roofcol,'roof','siding',outward=[0,1,0])
    # Optional partial-width gable-end canopy: independent roof patch, no fictitious walls.
    canopy=roof.get('canopy')
    if canopy is not None:
        require(isinstance(canopy,dict) and typ=='gable','庇は切妻端のみ対応')
        source(canopy.get('source'))
        side=canopy.get('side');length=canopy.get('length'); span=canopy.get('span')
        require(side in (('E','W') if axis=='X' else ('N','S')),'庇の方位は棟方向の端部')
        crosslo,crosshi=(b,d) if axis=='X' else (a,c)
        edge={'E':c,'W':a,'N':b,'S':d}[side]
        require(seq([length],1) and .05<=length<=100,'庇張出し不正')
        require(seq(span,2) and crosslo<=span[0]<span[1]<=crosshi and span[1]-span[0]>=.05,'庇幅不正')
        end=edge+length*(1 if side in ('E','S') else -1)
        require(abs(end)<=900,'庇座標上限')
        mid=(crosslo+crosshi)/2
        def height(t):return y+rise*(1-abs(t-mid)/((crosshi-crosslo)/2))
        def pt(v,t,z):return [v,z,t] if axis=='X' else [t,z,v]
        breaks=[span[0]]+([mid] if span[0]<mid<span[1] else [])+[span[1]]
        for u,v in zip(breaks,breaks[1:]):
            add('庇屋根', [pt(edge,u,height(u)),pt(end,u,height(u)),pt(end,v,height(v)),pt(edge,v,height(v))],roofcol,'roof','siding',outward=[0,1,0])
        posts=canopy.get('posts',[])
        require(isinstance(posts,list) and len(posts)<=40,'庇柱数不正')
        seen=[]
        for post in posts:
            require(isinstance(post,dict),'庇柱仕様不正');source(post.get('source'))
            q=post.get('rect')
            require(seq(q,4) and q[2]-q[0]>=.02 and q[3]-q[1]>=.02,'庇柱矩形不正')
            aa,bb,cc,dd=q
            v0,v1,t0,t1=(aa,cc,bb,dd) if axis=='X' else (bb,dd,aa,cc)
            require(min(edge,end)<=v0<v1<=max(edge,end) and span[0]<=t0<t1<=span[1] and (v0>edge if side in ('E','S') else v1<edge),'庇柱が庇範囲外/本体に交差')
            require(not any(min(cc,p[2])>max(aa,p[0]) and min(dd,p[3])>max(bb,p[1]) for p in seen),'庇柱重複')
            seen.append(q)
            base=post.get('base')
            cap=min(height(t0),height(t1))
            require(seq([base],1) and base<cap-.05,'庇柱下端不正')
            # Bounding-box visual approximation of the evidenced section, not a structural model.
            corners=[(aa,bb),(cc,bb),(cc,dd),(aa,dd)]
            for (x,z),(X,Z) in zip(corners,corners[1:]+corners[:1]):
                add('庇柱',[[x,base,z],[X,base,Z],[X,cap,Z],[x,cap,z]],'#777f84','column',outward=[Z-z,0,x-X])
            horiz('庇柱底',q,base,'#777f84','column')
            horiz('庇柱頭',q,cap,'#777f84','column',up=True)
    lo=[min(p[k] for f in faces for p in f['pts']) for k in range(3)]
    hi=[max(p[k] for f in faces for p in f['pts']) for k in range(3)]
    center=[(a+b)/2 for a,b in zip(lo,hi)]
    m=dict(faces=faces,center=center,camera=dict(r=min(1000,max(2,math.dist(lo,hi)*1.6)),az=.85,el=.32),custom={})
    validate(m)
    notices=['AIが資料から転記した矩形外形の概略。CAD自動生成ではありません。開口は外観上の仮表現、内観・壁厚・構造詳細は未反映。庇は指定時のみ概略反映。']
    if spec['orientation']=='provisional':notices.append('方位は仮設定。')
    return {'model':m,'project':{'warnings':notices+warnings}}
