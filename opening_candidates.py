"""Conservative elevation evidence: exact four-side loops, nested frames, stepped frame body.
Never labels candidates as confirmed windows or edits a model. Paper units mm.
"""
from collections import defaultdict
from itertools import combinations
from math import isfinite
from projection_evidence import rectangle

def extract(rows, ids, gl, scale, top):
    if not all(isfinite(v) for v in (gl,scale,top)) or scale<=0 or top<=0: raise ValueError('invalid datum')
    if len(ids)!=len(set(ids)) or len(ids)>60000: raise ValueError('invalid IDs or limit')
    byid={e['id']:e for e in rows}
    if len(byid)!=len(rows): raise ValueError('duplicate source ID')
    H=defaultdict(lambda:defaultdict(list)); V=defaultdict(lambda:defaultdict(list)); allH=defaultdict(list); allV=defaultdict(list)
    q=lambda x:round(x,5)
    for i in ids:
        e=byid[i]; p=e.get('p',[])
        if e['type']!='CDataSen' or len(p)!=4 or not all(isfinite(x) for x in p): raise ValueError('invalid line')
        a,b,c,d=p;k=(e['group'],e['layer'],e['scale'],e['style'],e['color'])
        if e['scale']!=scale or e['style']!=1:continue
        if abs(b-d)<1e-6:
            x0,x1=sorted([q(a),q(c)]);y=q((b+d)/2);allH[k].append((x0,x1,y,i))
            if 200<=abs(a-c)*scale<=6000:H[k][(x0,x1)].append((y,i))
        if abs(a-c)<1e-6:
            y0,y1=sorted([q(b),q(d)]);x=q((a+c)/2);allV[k].append((x,y0,y1,i))
            if 200<=abs(b-d)*scale<=3500:V[k][(y0,y1)].append((x,i))
    out=[]; checks=0
    for k,h in H.items():
        for (x0,x1),lines in h.items():
            counts=defaultdict(int)
            for y,_ in lines:counts[y]+=1
            for (y0,i),(y1,j) in combinations(sorted(lines),2):
                checks+=1
                if checks>2000000:raise ValueError('candidate search limit')
                if not 200<=(y1-y0)*scale<=3500 or (y0-gl)*scale< -1500 or (y1-gl)*scale>top:continue
                vs=V[k].get((y0,y1),[]);l=[a for x,a in vs if x==x0];r=[a for x,a in vs if x==x1]
                if len(l)!=1 or len(r)!=1 or counts[y0]!=1 or counts[y1]!=1:continue
                a=rectangle(rows,[i,j,l[0],r[0]],tol=.0001);a['key']=k;a['z_mm']=[(y-gl)*scale for y in a['bounds'][1::2]];out.append(a)
                if len(out)>2000:raise ValueError('candidate count limit')
    nested=[]; stepped=[]; used=set()
    for a in out:
        x0,y0,x1,y1=a['bounds']; k=a['key']; matches=[]
        for b in out:
            if a is b or b['key']!=k:continue
            u,v,U,W=b['bounds'];m=[(u-x0)*scale,(v-y0)*scale,(x1-U)*scale,(y1-W)*scale]
            if min(m)>=20-.001 and max(m)<=80+.001 and max(m)-min(m)<=1:matches.append((b,m))
        matches.sort(key=lambda t:sum(t[1]))
        if matches and (len(matches)==1 or sum(matches[1][1])-sum(matches[0][1])>4):
            b,m=matches[0];nested.append({'outer':a,'inner':b,'inset_mm':sum(m)/4,'status':'nested_frame_candidate'});used.update(tuple(c['ids']) for c in (a,b))
    # Keep only the outermost chain; retain nested members as evidence.
    inner_ids={tuple(n['inner']['ids']) for n in nested}
    nested=[n for n in nested if tuple(n['outer']['ids']) not in inner_ids]
    # Top hood and narrower body: exact top contact, matching vertical lower ends,
    # independent bottom edge. An occluded/missing bottom stays unresolved.
    for a in out:
        w,h=a['size_mm'];x0,y0,x1,y1=map(q,a['bounds']);k=a['key']
        if not (600<=w<=4000 and 100<=h<=350):continue
        left=[(x,b,i) for x,b,t,i in allV[k] if t==y0 and 0<=(x-x0)*scale<=10 and 300<=(t-b)*scale<=3000]
        right=[(x,b,i) for x,b,t,i in allV[k] if t==y0 and 0<=(x1-x)*scale<=10 and 300<=(t-b)*scale<=3000]
        hits=[]
        for l,b,i in left:
            for r,c,j in right:
                if b!=c or abs((l-x0)-(x1-r))*scale>1:continue
                bottoms=[n for u,v,y,n in allH[k] if (u,v,y)==(l,r,b)]
                if len(bottoms)==1 and len({i,j,bottoms[0],*a['ids']})==7:hits.append((l,r,b,i,j,bottoms[0]))
        if len(hits)==1:
            l,r,b,i,j,n=hits[0];stepped.append({'hood':a,'body_ids':[i,j,n],'body_bounds':[l,b,r,y0],'envelope_bounds':[x0,b,x1,y1],'body_size_mm':[(r-l)*scale,(y0-b)*scale],'envelope_z_mm':[(b-gl)*scale,(y1-gl)*scale],'status':'stepped_frame_candidate'});used.add(tuple(a['ids']))
    return {'rectangles':out,'nested':nested,'stepped':stepped,'unclassified':[a for a in out if tuple(a['ids']) not in used], 'warning':'Shape evidence only; no semantic classification, wall cutting or model update.'}
