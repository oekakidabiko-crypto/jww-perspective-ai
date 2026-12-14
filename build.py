"""Render a verified, AI-prepared face model to a standalone viewer. No network."""
import argparse, hashlib, html, json, math, re
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def read(p):
    if Path(p).stat().st_size>16*1024*1024: raise ValueError('JSON容量上限16MB')
    return json.loads(Path(p).read_text(encoding='utf-8'))
def num(v):return type(v) in (float,int) and math.isfinite(v) and abs(v)<=1000
def vec(v):return isinstance(v,list) and len(v)==3 and all(num(x) for x in v)
def repeat_uv(value,kind,repeat):
    # The vertical siding generator used True as a legacy world-UV flag.
    if value is True and kind=='siding':return [repeat,repeat]
    if not isinstance(value,list) or len(value)!=2 or not all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in value):
        raise ValueError('素材寸法：repeatUV は正の数値2個が必要です')
    return value
def validate(m):
    fs=m.get('faces'); ids=set()
    if not isinstance(fs,list) or not 0<len(fs)<=10000:raise ValueError('面数上限または空モデル')
    for f in fs:
        if type(f.get('id')) is not int or f['id'] in ids:raise ValueError('面ID重複/不正')
        ids.add(f['id']); pts=f.get('pts')
        if not isinstance(pts,list) or len(pts) not in (3,4) or not all(vec(x) for x in pts):raise ValueError('座標不正')
        a,b,c=pts[:3]; u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]; cross=[u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3] for i in range(3)]
        if sum(x*x for x in cross)<1e-16:raise ValueError('面積ゼロ')
        if len(pts)==4 and abs(sum(cross[i]*(pts[3][i]-a[i]) for i in range(3)))>1e-6*math.sqrt(sum(x*x for x in cross)):raise ValueError('非平面四角形')
        if not isinstance(f.get('name'),str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',f.get('color','')) or f.get('kind') not in ('solid','wood','siding','tile'):raise ValueError('材質不正（カスタム画像未対応）')
        if not num(f.get('rotation')) or type(f.get('repeat')) not in (int,float) or not 0<f['repeat']<=100000:raise ValueError('材質パラメータ不正')
        if 'repeatUV' in f:repeat_uv(f['repeatUV'],f['kind'],f['repeat'])
    if not vec(m.get('center')) or not isinstance(m.get('camera'),dict) or not all(num(m['camera'].get(k)) for k in ('r','az','el')) or m['camera']['r']<=0:raise ValueError('カメラ不正')
    if m.get('custom'):raise ValueError('外部/カスタム素材未対応')
    return m

def build(source,output,notice=None):
    raw=read(source); m=validate(raw.get('model',raw)); clean={k:m[k] for k in ('faces','center','camera')};clean['custom']={}
    # Allow only fields used by the viewer. Do not carry source drawings or arbitrary metadata into delivery.
    keys=('id','name','pts','color','kind','repeat','rotation','layer','finish','status','part_id','repeatUV')
    clean['faces']=[{k:f[k] for k in keys if k in f} for f in m['faces']]
    for f in clean['faces']:
        if 'repeatUV' in f:f['repeatUV']=repeat_uv(f['repeatUV'],f['kind'],f['repeat'])
    payload=json.dumps(clean,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    revision=hashlib.sha256(payload.encode()).hexdigest(); data=json.dumps({'revision':revision,'model':clean},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    warnings=raw.get('project',{}).get('warnings',[])
    if not isinstance(warnings,list) or not all(isinstance(x,str) for x in warnings):raise ValueError('警告形式不正')
    message='図面からの概略モデル。設計・施工・構造・法規検証には使用不可。 '+(notice or '図面との寸法・位置照合は別途必要。未確定の仕上げ・形状を含みます。')+' ／ '+' ／ '.join(warnings)
    text=(ROOT/'viewer-template.html').read_text().replace('__MODEL_PLACEHOLDER__',data).replace('__NOTICE_PLACEHOLDER__',html.escape(message))
    out=Path(output)
    if out.exists():raise ValueError('既存ファイルを上書きしません。新しい出力名を指定')
    out.write_text(text,encoding='utf-8');return {'faces':len(clean['faces']),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model');p.add_argument('output');p.add_argument('--notice');a=p.parse_args();print(json.dumps(build(a.model,a.output,a.notice),ensure_ascii=False))
