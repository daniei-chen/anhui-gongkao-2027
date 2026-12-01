from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests
from lxml import html

ROOT = Path(__file__).resolve().parent
BASE_OUT = ROOT / '03_答案与解析_按机构' / '华图' / '安徽省考'
INDEX = ROOT / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
PAGES = [
    ('2024', '申论', 'A卷', 'https://ah.huatu.com/2024/0318/2843367.html'),
    ('2024', '申论', 'B卷', 'https://ah.huatu.com/2024/0318/2843423.html'),
    ('2024', '申论', 'C卷', 'https://ah.huatu.com/2024/0318/2843444.html'),
]


def clean_piece(s: str) -> str:
    s = re.sub(r'\{\{[^}]+\}\}', '', s)
    s = s.replace('\xa0', ' ')
    return ' '.join(s.split())


def fetch_page(year: str, subject: str, form: str, url: str):
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    doc = html.fromstring(r.content)
    title = clean_piece(doc.xpath('string(//title)'))
    nodes = doc.xpath('//div[contains(concat(" ", normalize-space(@class), " "), " mainWords ")]')
    if not nodes:
        raise RuntimeError('未找到文章正文')
    raw_lines = []
    for text in nodes[0].xpath('.//text()'):
        text = clean_piece(text)
        if text:
            raw_lines.append(text)
    # 连续短文本由网页标签拆开时合并；段落标题、题号和答案保留独立行。
    lines = []
    buffer = ''
    for line in raw_lines:
        if line.startswith(('【给定资料', '【参考答案', '【作答要求', '第一题', '第二题', '第三题', '第四题', '第五题', '一、', '二、', '三、', '四、', '五、')):
            if buffer:
                lines.append(buffer); buffer = ''
            lines.append(line)
        elif line in ('试题估分>>>', '本文链接：' + url) or line.startswith('本文链接：'):
            if buffer:
                lines.append(buffer); buffer = ''
            lines.append(line)
        elif len(line) <= 12 and (line.endswith('：') or line.startswith('标题：') or line.startswith('题型：') or line.startswith('属性：')):
            if buffer:
                lines.append(buffer); buffer = ''
            lines.append(line)
        else:
            if buffer and len(buffer) < 180:
                buffer += line
            else:
                if buffer: lines.append(buffer)
                buffer = line
    if buffer: lines.append(buffer)
    text = '\n\n'.join(lines)
    if '参考答案' not in text:
        raise RuntimeError('正文未包含参考答案，未将其标为机构答案')
    out = BASE_OUT / year / subject
    out.mkdir(parents=True, exist_ok=True)
    path = out / f'{year}安徽省考申论{form[0]}卷_华图公开题面与参考答案.md'
    body = '\n'.join([
        f'# {year}安徽省考申论{form[0]}卷 华图公开题面与参考答案', '',
        '- 机构：华图教育',
        '- 资料类型：公开文字版，含题面与参考答案',
        '- 题面口径：页面根据网友回忆整理；参考答案为页面公开版本',
        f'- 来源页面：{url}',
        f'- 采集日期：{date.today().isoformat()}', '', text, ''
    ])
    path.write_text(body, encoding='utf-8')
    return {'agency':'华图教育','download_access':'页面公开可读','exam':'01_安徽省考','form_label':form,
            'status':'公开文字版已保存，含参考答案','subject':subject,
            'title':f'{year}安徽省考申论{form}华图公开题面与参考答案','url':url,'year':year,
            'local_path':path.relative_to(ROOT).as_posix()}


def main():
    new = [fetch_page(*item) for item in PAGES]
    existing = []
    if INDEX.exists():
        with INDEX.open(encoding='utf-8-sig', newline='') as f: existing = list(csv.DictReader(f))
    # 扩展字段但不删除历史字段；同一来源页只保留一条最新的华图记录。
    key = lambda r: (r.get('agency',''), r.get('url',''))
    keep = {(r.get('agency',''),r.get('url','')):r for r in existing}
    for r in new: keep[key(r)] = r
    rows = list(keep.values())
    fields = sorted({k for r in rows for k in r})
    with INDEX.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f'new_or_updated={len(new)} index_rows={len(rows)}')
    for r in new: print(r['local_path'])

if __name__ == '__main__': main()
