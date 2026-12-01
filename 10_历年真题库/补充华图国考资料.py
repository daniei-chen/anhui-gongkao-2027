from __future__ import annotations

import csv
import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

import requests
from lxml import html

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / '10_历年真题库'
OUT = LIB / '03_答案与解析_按机构' / '华图' / '国家公务员考试'
SRC = LIB / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}

PDFS = [
    ('2017', '副省级与地市级', '申论', '2017国考申论_华图公开题面与参考答案（省级以上及市地以下合卷）.pdf', 'https://u3.huatu.com/anhui/fj/gkzt/2017gkslzt.pdf'),
    ('2018', '副省级', '申论', '2018国考申论副省级_华图公开题面与参考答案.pdf', 'https://u3.huatu.com/anhui/fj/gkzt/2018gksbslzt.pdf'),
    ('2018', '地市级', '申论', '2018国考申论地市级_华图公开题面与参考答案.pdf', 'https://u3.huatu.com/anhui/fj/gkzt/2018gkdsslzt.pdf'),
    ('2019', '副省级', '申论', '2019国考申论副省级_华图标准化解析与参考答案.pdf', 'https://u3.huatu.com/anhui/fj/gkzt/2019gksbslzt.pdf'),
    ('2019', '地市级', '申论', '2019国考申论地市级_华图标准化解析与参考答案.pdf', 'https://u3.huatu.com/anhui/fj/gkzt/2019gkdsslzt.pdf'),
]
HTMLS = [
    ('2020', '副省级', '2020国考申论副省级_华图题面与参考答案.md', 'https://ah.huatu.com/2020/0414/1705208.html', True),
    ('2020', '地市级', '2020国考申论地市级_华图题面与参考答案.md', 'https://ah.huatu.com/2020/0414/1705210.html', True),
    ('2021', '副省级', '2021国考申论副省级_华图公开题面.md', 'https://ah.huatu.com/2020/1021/1880771.html', False),
    ('2021', '地市级', '2021国考申论地市级_华图公开题面.md', 'https://ah.huatu.com/2020/1021/1880775.html', False),
    ('2023', '副省级', '2023国考申论副省级_华图公开题面.md', 'https://ah.huatu.com/2023/0704/2647155.html', False),
    ('2023', '地市级', '2023国考申论地市级_华图公开题面.md', 'https://ah.huatu.com/2023/0704/2647166.html', False),
    ('2023', '行政执法类', '2023国考申论行政执法类_华图公开题面.md', 'https://ah.huatu.com/2023/0704/2647122.html', False),
]


def clean(s: str) -> str:
    s = re.sub(r'\{\{[^}]+\}\}', '', s)
    return ' '.join(s.replace('\xa0', ' ').split())


def save_pdf(year: str, label: str, subject: str, filename: str, url: str) -> dict:
    folder = OUT / year / subject
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    response = requests.get(url, headers={**UA, 'Referer': 'https://ah.huatu.com/zt/gkzt/'}, timeout=90)
    response.raise_for_status()
    data = response.content
    if not data.startswith(b'%PDF'):
        raise RuntimeError(f'not PDF: {url}')
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)
    pages = ''
    answer_hits = ''
    if PdfReader:
        reader = PdfReader(str(path))
        pages = str(len(reader.pages))
        text = '\n'.join(page.extract_text() or '' for page in reader.pages)
        answer_hits = ','.join(f'{word}:{text.count(word)}' for word in ('参考答案', '答案解析', '评分标准'))
        text_path = path.with_name(path.stem + '_文字提取.md')
        text_path.write_text(
            '\n'.join([
                f'# {year}国考申论{label} 华图公开 PDF 文字提取', '',
                '- 机构：华图教育',
                '- 资料类型：公开 PDF，含题面和答案/解析内容',
                f'- 来源：{url}',
                f'- 采集日期：{date.today().isoformat()}',
                f'- 页数：{pages}',
                f'- 文本命中：{answer_hits}', '', text, ''
            ]), encoding='utf-8'
        )
    return {
        'agency': '华图教育', 'download_access': '公开直接PDF附件',
        'exam': '02_国家公务员考试', 'form_label': label,
        'status': '公开 PDF 已保存，含题面与参考答案/解析',
        'subject': subject, 'title': path.stem, 'url': url, 'year': year,
        'local_path': path.relative_to(ROOT).as_posix(), 'pages': pages,
        'sha256': hashlib.sha256(data).hexdigest(), 'answer_hits': answer_hits,
    }


def save_html(year: str, label: str, filename: str, url: str, has_answer: bool) -> dict:
    folder = OUT / year / '申论'
    folder.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, headers=UA, timeout=60)
    response.raise_for_status()
    doc = html.fromstring(response.content)
    nodes = doc.xpath('//div[contains(concat(" ", normalize-space(@class), " "), " mainWords ")]')
    if not nodes:
        raise RuntimeError(f'正文区不存在: {url}')
    lines = []
    for node in nodes[0].xpath('.//text()'):
        text = clean(node)
        if text and text not in lines:
            lines.append(text)
    path = folder / filename
    path.write_text('\n\n'.join([
        f'# {year}国考申论{label} 华图公开题面' if not has_answer else f'# {year}国考申论{label} 华图题面与参考答案', '',
        '- 机构：华图教育',
        f'- 资料类型：公开网页文字版，{"含题面与参考答案" if has_answer else "正文仅保存题面，未发现完整参考答案"}',
        f'- 来源页面：{url}',
        f'- 采集日期：{date.today().isoformat()}', '',
        '\n\n'.join(lines), ''
    ]), encoding='utf-8')
    return {
        'agency': '华图教育', 'download_access': '页面公开可读',
        'exam': '02_国家公务员考试', 'form_label': label,
        'status': '公开网页题面与参考答案已保存' if has_answer else '公开网页题面已保存；未发现完整参考答案',
        'subject': '申论', 'title': path.stem, 'url': url, 'year': year,
        'local_path': path.relative_to(ROOT).as_posix(),
    }


def append_sources(new_rows: list[dict]) -> None:
    old = []
    if SRC.exists():
        with SRC.open(encoding='utf-8-sig', newline='') as stream:
            old = list(csv.DictReader(stream))
    by_key = {(r.get('agency',''), r.get('url',''), r.get('local_path','')): r for r in old}
    for row in new_rows:
        by_key[(row['agency'], row['url'], row['local_path'])] = row
    rows = list(by_key.values())
    fields = sorted({key for row in rows for key in row})
    with SRC.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)


def main():
    rows = []
    for item in PDFS:
        row = save_pdf(*item); rows.append(row); print('PDF', row['local_path'], row.get('pages'), flush=True)
    for item in HTMLS:
        row = save_html(*item); rows.append(row); print('HTML', row['local_path'], flush=True)
    append_sources(rows)
    print(f'saved={len(rows)}')


if __name__ == '__main__':
    main()
