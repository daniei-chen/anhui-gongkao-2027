from __future__ import annotations
import csv,json,re
from pathlib import Path
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent.parent
LIB=ROOT/'10_历年真题库'
RAW=LIB/'90_来源与覆盖清单'/'已获取原卷来源.csv'
ANSWER_TERMS=(
    '参考答案',
    '答案解析',
    '答案与解析',
    '答案要点',
    '参考要点',
    '评分标准',
    '【答案】',
    '【解析】',
    '格木解析',
)

def main():
    with RAW.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    changed=[]
    for row in rows:
        local=row.get('local_path','')
        if not local: continue
        p=(LIB/local)
        if not p.exists() or p.suffix.lower()!='.pdf': continue
        try:
            reader=PdfReader(str(p)); texts=[]
            for page in reader.pages:
                try:texts.append(page.extract_text() or '')
                except Exception:pass
            text='\n'.join(texts)
            hits={term:text.count(term) for term in ANSWER_TERMS}
            detected=sum(hits.values())>0
            row['answer_tail_detected']=str(detected)
            row['verification']=row.get('verification','') or ''
            row['verification']=row['verification'].replace('全脸文本答案标记','全文答案标记')
            marker='全文答案标记：'+', '.join(f'{k}={v}' for k,v in hits.items() if v)
            verification=re.sub(r'全文答案标记：[^；]*', '', row['verification'])
            verification=verification.strip('； ')
            row['verification']=(verification+'；' if verification else '')+marker
            row['answer_text_hits']=json.dumps(
                {k:v for k,v in hits.items() if v},
                ensure_ascii=False,
                separators=(',',':'),
            )
            if text:
                text_path=p.with_name(p.stem+'_全文答案检测.md')
                if detected:
                    text_path.write_text('\n'.join([
                        f'# {p.stem} 全文答案检测','',
                        f'- 页数：{len(reader.pages)}',
                        '- 检测标记：'+', '.join(f'{k}={v}' for k,v in hits.items() if v),
                        '- 说明：仅证明文中出现答案/解析标记；引用前仍需核对卷别和答案完整度。','',text,'']),encoding='utf-8')
            changed.append((row['year'],row['exam'],row['subject'],row['form'],detected,hits))
        except Exception as exc:
            row['verification']=(row.get('verification','')+'；' if row.get('verification') else '')+f'全文答案检测失败：{type(exc).__name__}'
    fields=list(rows[0]) if rows else []
    extra=['answer_text_hits']
    for k in extra:
        if k not in fields:fields.append(k)
    with RAW.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    for item in changed:print(item)

if __name__=='__main__':main()
