"""購入者の現在の実行環境を非破壊・オフラインで確認する。"""
import json, subprocess, sys
from pathlib import Path

def probe(args):
    try:
        p=subprocess.run(args, capture_output=True, text=True, timeout=5)
        return p.returncode==0
    except (OSError,subprocess.TimeoutExpired):return False

node=probe(['node','--version'])
# Preserve -S in a deliberately minimal Python environment.
pdf=probe([sys.executable,*(['-S'] if sys.flags.no_site else []),'-c','import fitz; assert hasattr(fitz,"open")'])
print(json.dumps({'python':True,'cad_and_finish':node,'pdf_extraction':pdf,'model_html_and_interior':True,'note':'実行環境の確認のみ。一般実図面からの生成成功・画像生成・添付・HTMLの端末上での直接起動は別確認。','next':{'cad':'図面を読み取ります。' if node else 'この環境ではCAD自動解析を利用できません。図面をPDFまたは画像で添付できれば、読み取れる範囲を確認します。','pdf':'PDFの情報抽出を利用できます。' if pdf else 'PDFの専用抽出機能は利用できません。ページを直接確認できる場合は、その範囲で解析します。','html':'形状が確認できれば、Pythonの標準機能でHTMLビューアを作成する経路を利用できます。'}},ensure_ascii=False))
