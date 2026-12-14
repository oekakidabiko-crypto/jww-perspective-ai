"""Single offline entry point for the integrated drawing kit. Python 3, optional Node/PyMuPDF."""
import argparse,copy,json,subprocess,sys,tempfile
from pathlib import Path
from build import build,read,validate
from assisted_shell import generate as assisted_generate
from stack import stack,render
from multi import assemble
from winder import model as winder_model
from recolor import recolor,geo
ROOT=Path(__file__).resolve().parent

def save(p,obj):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,allow_nan=False)
def model_of(raw):return raw.get('model',raw)
def check_dest(*paths):
    resolved=[Path(p).resolve() for p in paths]
    if len(set(resolved))!=len(resolved) or any(p.exists() for p in resolved):raise ValueError('出力名重複または既存出力。新しい名前を指定')
def html_for(raw,source,out):
    if 'walk_plan' in raw:
        render(raw['walk_plan'],out,prepared=raw)
    else:build(source,out)
def publish(raw,jsonout,htmlout):
    validate(model_of(raw));check_dest(jsonout,htmlout)
    # Render in a temporary directory first; only then create deliverables.
    with tempfile.TemporaryDirectory() as d:
        m=Path(d)/'model.json';h=Path(d)/'viewer.html';save(m,raw);html_for(raw,m,h)
        save(jsonout,raw)
        with Path(htmlout).open('xb') as f:f.write(h.read_bytes())
    print(json.dumps({'faces':len(model_of(raw)['faces']),'html':str(htmlout)},ensure_ascii=False))
def cmd(args):
    if args.mode=='cad':
        check_dest(args.model,args.html)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cad.json';subprocess.run(['node',str(ROOT/'cad.mjs'),str(p),*args.drawings],check=True);publish(read(p),args.model,args.html)
    elif args.mode=='inspect':
        check_dest(args.output);subprocess.run(['node',str(ROOT/'cad.mjs'),'--inspect',args.output,*args.drawings],check=True)
    elif args.mode=='review':
        check_dest(args.output);subprocess.run(['node',str(ROOT/'review.mjs'),args.output,*args.drawings],check=True)
    elif args.mode=='pdf':
        check_dest(args.output);subprocess.run([sys.executable,str(ROOT/'pdf_scan.py'),args.pdf,args.output],check=True)
    elif args.mode=='assisted':
        publish(assisted_generate(read(args.source)),args.model,args.html)
    elif args.mode=='build':
        check_dest(args.html);raw=read(args.source);validate(model_of(raw));html_for(raw,args.source,args.html)
    elif args.mode=='interior':
        plan=read(args.plan)
        if 'floors' in plan:raw,_=stack(plan);raw['walk_plan']=plan
        else:raw,_=assemble(plan)
        publish(raw,args.model,args.html)
    elif args.mode=='winder':
        raw=winder_model(**(read(args.params) if args.params else {}));publish(raw,args.model,args.html)
    elif args.mode=='recolor':
        raw=read(args.source);old=validate(model_of(raw));new,n=recolor(old,read(args.rules));assert geo(new)==geo(old)
        if 'model' in raw:raw={**raw,'model':new}
        else:raw=new
        raw.setdefault('project',{}).setdefault('warnings',[]).append('色変更：写真/指定色の概略反映。正式建材色・柄の保証なし。')
        publish(raw,args.model,args.html)
    elif args.mode=='finish':
        check_dest(args.model,args.html)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'finish.json';subprocess.run(['node',str(ROOT/'finish_cli.mjs'),args.source,args.rows,str(p)],check=True);publish(read(p),args.model,args.html)

def main():
    p=argparse.ArgumentParser(description=__doc__);q=p.add_subparsers(dest='mode',required=True)
    for name,fields in [('cad',['model','html','drawings']),('pdf',['pdf','output']),('inspect',['output','drawings']),('review',['output','drawings']),('build',['source','html']),('assisted',['source','model','html']),('interior',['plan','model','html']),('winder',['model','html']),('recolor',['source','rules','model','html']),('finish',['source','rows','model','html'])]:
        s=q.add_parser(name)
        for f in fields:s.add_argument(f,nargs='+' if f=='drawings' else None)
        if name=='winder':s.add_argument('--params')
    try:cmd(p.parse_args())
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e:print(f'停止: {e}',file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
