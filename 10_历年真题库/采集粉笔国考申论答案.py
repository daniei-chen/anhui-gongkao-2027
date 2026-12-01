from __future__ import annotations
import csv,re,sys
from datetime import date
from pathlib import Path
import requests
from lxml import html

ROOT=Path(__file__).resolve().parent.parent
LIB=ROOT/'10_历年真题库'
OUT=LIB/'03_答案与解析_按机构'/'粉笔'/'国家公务员考试'/'2021'/'申论'
SRC=LIB/'90_来源与覆盖清单'/'机构答案与题库来源.csv'
URL='https://www.fenbi.com/page/exam-preparation-material-detail/75/421171266606080'

def clean_text(node):
    lines=[]
    for text in node.xpath('.//text()'):
        text=' '.join(text.replace('\xa0',' ').split())
        if not text: continue
        text=re.sub(r'\{\{PERSON_[^}]+\}\}','相关人员',text)
        if not lines or lines[-1]!=text: lines.append(text)
    return '\n\n'.join(lines)

def main():
    r=requests.get(URL,headers={'User-Agent':'Mozilla/5.0'},timeout=45);r.raise_for_status()
    doc=html.fromstring(r.content)
    nodes=doc.xpath('//main')
    if not nodes: raise RuntimeError('未找到 main 正文')
    text=clean_text(nodes[0])
    if text.count('参考答案')<4: raise RuntimeError(f'参考答案数量异常: {text.count("参考答案")}')
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'2021国考申论副省级_粉笔参考答案.md'
    title='小粉笔喊你对答案：2021国考申论（副省级）'
    path.write_text('\n'.join([
        '# 2021 国考申论副省级：粉笔参考答案','',
        '- 机构：粉笔',
        '- 资料类型：公开网页参考答案',
        '- 题面口径：页面注明题目来自考生回忆',
        f'- 来源页面：{URL}',
        f'- 采集日期：{date.today().isoformat()}',
        f'- 校验：参考答案标签 {text.count("参考答案")} 处','',text,'']),encoding='utf-8')
    row={'agency':'粉笔','download_access':'页面公开可读','exam':'02_国家公务员考试','form_label':'副省级',
         'status':'公开网页参考答案已保存','subject':'申论','title':title,'url':URL,'year':'2021',
         'local_path':path.relative_to(ROOT).as_posix(),'answer_hits':f'参考答案:{text.count("参考答案")}',
         'text_path':path.relative_to(ROOT).as_posix()}
    existing=[]
    if SRC.exists():
        with SRC.open(encoding='utf-8-sig',newline='') as f:existing=list(csv.DictReader(f))
    by={(x.get('agency',''),x.get('url',''),x.get('local_path','')):x for x in existing}
    by[(row['agency'],row['url'],row['local_path'])]=row
    merged=list(by.values());fields=sorted({k for x in merged for k in x})
    with SRC.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(merged)
    print(path)
    print('source_rows',len(merged),'chars',len(text),'answer_tags',text.count('参考答案'))

if __name__=='__main__':main()
