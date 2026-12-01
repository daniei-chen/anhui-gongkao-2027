from __future__ import annotations

import csv
import hashlib
from datetime import date
from pathlib import Path

import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / '10_历年真题库'
AGENCY = LIB / '03_答案与解析_按机构' / '环球网校' / '国家公务员考试'
SRC = LIB / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
HEADERS = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
ITEMS = [
    {
        'year':'2021','form':'副省级','filename':'2021国考申论副省级_环球网校公开题面.pdf',
        'url':'https://oss-hqwx-video.hqwx.com/2021%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E8%80%83%E8%AF%95%E5%89%AF%E7%9C%81%E7%BA%A7%E7%94%B3%E8%AE%BA%E7%9C%9F%E9%A2%98%E5%8F%8A%E7%AD%94%E6%A1%88%E8%A7%A3%E6%9E%90(%E7%BD%91%E5%8F%8B%E5%9B%9E%E5%BF%86%E7%89%88)_39e645230b137499e31c2d3b367213dd4fa14a13.pdf',
        'answer_expected':False,
    },
    {
        'year':'2026','form':'副省级','filename':'2026国考申论副省级_环球网校题面与答案解析.pdf',
        'url':'https://oss-hqwx-video.hqwx.com/2026%E5%B9%B4%E5%9B%BD%E8%80%83%E7%9C%9F%E9%A2%98%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%89%AF%E7%9C%81%E7%BA%A7%EF%BC%89%E7%AD%94%E6%A1%88%E5%8F%8A%E8%A7%A3%E6%9E%90%EF%BC%88%E7%BD%91%E5%8F%8B%E5%9B%9E%E5%BF%86%EF%BC%89_9694e23c3826170a28afa2d319c5289eb7ee9fe1.pdf',
        'answer_expected':True,
    },
    {
        'year':'2026','form':'地市级','filename':'2026国考申论地市级_环球网校题面与答案解析.pdf',
        'url':'https://oss-hqwx-video.hqwx.com/2026%E5%B9%B4%E5%9B%BD%E8%80%83%E7%9C%9F%E9%A2%98%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%B8%82%E5%9C%B0%E7%BA%A7%EF%BC%89%E7%AD%94%E6%A1%88%E5%8F%8A%E8%A7%A3%E6%9E%90%EF%BC%88%E7%BD%91%E5%8F%8B%E5%9B%9E%E5%BF%86%EF%BC%89_5d620dedd9e23866c3145a80117c79f9949fc1f1.pdf',
        'answer_expected':True,
    },
    {
        'year':'2026','form':'行政执法类','filename':'2026国考申论行政执法类_环球网校题面与答案解析.pdf',
        'url':'https://oss-hqwx-video.hqwx.com/2026%E5%B9%B4%E5%9B%BD%E8%80%83%E7%9C%9F%E9%A2%98%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E8%A1%8C%E6%94%BF%E6%89%A7%E6%B3%95%EF%BC%89%E7%AD%94%E6%A1%88%E5%8F%8A%E8%A7%A3%E6%9E%90%EF%BC%88%E7%BD%91%E5%8F%8B%E5%9B%9E%E5%BF%86%EF%BC%89_4adda1b6833d73410f3358f6bf361a1762d871a3.pdf',
        'answer_expected':True,
    },
]


def save(item):
    folder=AGENCY/item['year']/'申论';folder.mkdir(parents=True,exist_ok=True)
    path=folder/item['filename']
    r=requests.get(item['url'],headers=HEADERS,timeout=90);r.raise_for_status();data=r.content
    if not data.startswith(b'%PDF'): raise RuntimeError(f'not PDF: {item["url"]}')
    path.write_bytes(data)
    reader=PdfReader(str(path));texts=[]
    for page in reader.pages:
        try:texts.append(page.extract_text() or '')
        except Exception:texts.append('')
    text='\n'.join(texts)
    hits={w:text.count(w) for w in ('参考答案','答案解析','解析')}
    full=hits['参考答案']>=3
    if item['answer_expected'] and not full: raise RuntimeError(f'答案数量异常: {item}')
    if not item['answer_expected'] and full: raise RuntimeError('题面文件意外出现完整参考答案，需改标')
    text_path=path.with_name(path.stem+'_文字提取.md')
    text_path.write_text('\n'.join([
        f'# {item["year"]} 国考申论{item["form"]} 环球网校公开资料','',
        '- 机构：环球网校（环球青藤）',
        '- 资料类型：'+('公开 PDF，题面与答案解析' if full else '公开 PDF，正文仅见题面'),
        f'- 来源：{item["url"]}',
        f'- 采集日期：{date.today().isoformat()}',
        f'- 页数：{len(reader.pages)}',
        '- 文本命中：'+', '.join(f'{k}={v}' for k,v in hits.items()),'',text,'']),encoding='utf-8')
    return {
        'agency':'环球网校','download_access':'公开直接PDF附件','exam':'02_国家公务员考试',
        'form_label':item['form'],'status':'公开PDF已保存，含题面与答案解析' if full else '公开PDF题面已保存；正文未发现完整答案',
        'subject':'申论','title':path.stem,'url':item['url'],'year':item['year'],
        'local_path':path.relative_to(ROOT).as_posix(),'pages':str(len(reader.pages)),
        'sha256':hashlib.sha256(data).hexdigest(),'answer_hits':', '.join(f'{k}:{v}' for k,v in hits.items() if v),
        'text_path':text_path.relative_to(ROOT).as_posix(),
    }


def update(rows):
    existing=[]
    if SRC.exists():
        with SRC.open(encoding='utf-8-sig',newline='') as f:existing=list(csv.DictReader(f))
    by={(r.get('agency',''),r.get('url',''),r.get('local_path','')):r for r in existing}
    for r in rows:by[(r['agency'],r['url'],r['local_path'])]=r
    merged=list(by.values());fields=sorted({k for r in merged for k in r})
    with SRC.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(merged)
    return len(merged)


def main():
    rows=[save(item) for item in ITEMS]
    total=update(rows)
    for r in rows:print(r['year'],r['form_label'],r['pages'],r['answer_hits'],r['status'])
    print('saved',len(rows),'source_rows',total)

if __name__=='__main__':main()
