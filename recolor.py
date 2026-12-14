"""Color-only addon: modify explicit face IDs, never geometry or source model."""
import argparse,copy,json,re,hashlib
from pathlib import Path

def geo(m):return hashlib.sha256(json.dumps([[f['id'],f['pts']] for f in m['faces']],separators=(',',':')).encode()).hexdigest()
def recolor(m, rules):
    out=copy.deepcopy(m); index={f['id']:f for f in out['faces']}; seen=set()
    if len(index)!=len(out['faces']) or not rules:raise ValueError('面ID重複・空指定')
    for r in rules:
        ids=r['ids']; color=r['color']; kind=r.get('kind')
        if not ids or not re.fullmatch('#[0-9a-fA-F]{6}',color) or kind not in (None,'solid','wood','siding','tile'):raise ValueError('色/材質/対象不正')
        for i in ids:
            if type(i) is not int or i not in index or i in seen:raise ValueError('未知または重複対象ID')
            f=index[i];seen.add(i);f['color']=color
            if kind:f['kind']=kind
    if geo(m)!=geo(out):raise ValueError('形状変更を検出')
    return out,len(seen)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model');p.add_argument('rules');p.add_argument('output');a=p.parse_args()
    raw=json.loads(Path(a.model).read_text());out,n=recolor(raw.get('model',raw),json.loads(Path(a.rules).read_text()))
    with Path(a.output).open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False)
    print(json.dumps({'changed_faces':n,'geometry_hash':geo(out)},ensure_ascii=False))
