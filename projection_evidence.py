"""Validate manually selected CAD line rectangles and roof profiles. No semantic auto-detection."""
import math

def lines(rows,ids):
    if len(ids)!=len(set(ids)):raise ValueError('duplicate ID')
    m={e['id']:e for e in rows};out=[m[i] for i in ids]
    if any(e['type']!='CDataSen' or len(e['p'])!=4 or not all(math.isfinite(x) for x in e['p']) for e in out):raise ValueError('not finite line')
    if len({(e['group'],e['layer'],e['scale']) for e in out})!=1 or out[0]['scale']<=0:raise ValueError('mixed scale/layer')
    return out

def rectangle(rows,ids,tol=.05):
    es=lines(rows,ids)
    if len(es)!=4:raise ValueError('four sides required')
    p=[e['p'] for e in es];x0=min(min(a[0],a[2]) for a in p);x1=max(max(a[0],a[2]) for a in p);y0=min(min(a[1],a[3]) for a in p);y1=max(max(a[1],a[3]) for a in p)
    if min(x1-x0,y1-y0)<=tol:raise ValueError('degenerate rectangle')
    expected=[(x0,y0,x1,y0),(x0,y1,x1,y1),(x0,y0,x0,y1),(x1,y0,x1,y1)]
    near=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<=tol
    for q in expected:
        if sum(near(a,q) or near(a,q[2:]+q[:2]) for a in p)!=1:raise ValueError('unclosed/ambiguous rectangle')
    return dict(ids=ids,bounds=[x0,y0,x1,y1],size_mm=[(x1-x0)*es[0]['scale'],(y1-y0)*es[0]['scale']],scale=es[0]['scale'])

def roof(rows,ids,tol=.01):
    es=lines(rows,ids)
    if len(es)!=2:raise ValueError('two roof lines required')
    p=[e['p'] for e in es];a,b=[sorted([q[:2],q[2:]],key=lambda v:v[0]) for q in p];a,b=sorted([a,b],key=lambda q:q[0][0]);left,ridge=a;ridge2,right=b
    if math.dist(ridge,ridge2)>tol or not left[0]<ridge[0]<right[0] or not ridge[1]>max(left[1],right[1]):raise ValueError('not connected gable')
    s=es[0]['scale'];return dict(ids=ids,span_mm=(right[0]-left[0])*s,rises_mm=[(ridge[1]-left[1])*s,(ridge[1]-right[1])*s],slopes=[(ridge[1]-left[1])/(ridge[0]-left[0]),(ridge[1]-right[1])/(right[0]-ridge[0])],points=[left,ridge,right],scale=s)
