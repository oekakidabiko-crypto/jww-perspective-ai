import json,sys
from opening_candidates import extract
if len(sys.argv)!=3:raise SystemExit('usage: python run_openings.py input.json output.json')
with open(sys.argv[1],encoding='utf-8') as f:d=json.load(f)
if d['regions']['status']!='horizontal_candidate' or d['vertical']['status']!='corroborated_candidate':raise ValueError('unverified datum or regions')
levels={a['label']:a for a in d['vertical']['levels']};gl=levels['設計GL'];top=levels['最高高さ']['relative_mm']
r={'schema':'opening-evidence/1','sha256':d['sha256'],'regions':[{ 'side':a['side'],**extract(d['rows'],a['line_ids'],gl['y_paper'],gl['scale'],top)} for a in d['regions']['regions']]}
with open(sys.argv[2],'x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
