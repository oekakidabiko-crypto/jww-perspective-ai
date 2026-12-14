"""Local PDF evidence extraction. Does not interpret drawing roles or reconstruct walls."""
import argparse,json,re,unicodedata
from pathlib import Path
import fitz

def scan(path):
    if Path(path).stat().st_size>50*1024*1024:raise ValueError('PDF上限50MB')
    with fitz.open(path) as d:
        if d.needs_pass or len(d)>100:raise ValueError('暗号化PDFまたはページ上限100')
        result=[]
        for i,p in enumerate(d):
            text=p.get_text(); normalized=unicodedata.normalize('NFKC',text); short=re.sub(r'\s+','',normalized)
            # Labels are only hints; title block or visual inspection must confirm.
            role=[]
            for k,pat in [('plan','[123]階平面図'),('elevation','立面図'),('section','断面図'),('finish','仕上表'),('site','配置図'),('detail','詳細図')]:
                if re.search(pat,short):role.append(k)
            result.append({'page':i+1,'roles_hint':role,'version_hint':'実設計' if '実設計' in short else None,'text_chars':len(text),'vector_paths':len(p.get_drawings()),'images':len(p.get_images()),'width_pt':p.rect.width,'height_pt':p.rect.height})
        return {'pages':result,'note':'図面種別・版は文字の候補。表紙等にも同じ文字があるため、画像で確認する。座標抽出は意味認識ではない。'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pdf');p.add_argument('output');a=p.parse_args();o=Path(a.output)
    # Validate/extract and serialize before creating an output file.
    payload=json.dumps(scan(a.pdf),ensure_ascii=False,indent=2,allow_nan=False)
    with o.open('x',encoding='utf-8') as f:f.write(payload)
