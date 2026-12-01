from __future__ import annotations

import csv
import hashlib
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

import requests
from lxml import html

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

ROOT = Path(__file__).resolve().parent
BASE = 'https://www.gwyks.cn/zjsk/320590.jhtml'
OUT = ROOT / '90_来源与覆盖清单' / '已获取原卷来源.csv'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}


def safe(v: str) -> str:
    v = re.sub(r'[<>:"/\\|?*]+', '_', v).strip(' ._')
    return v or '未命名'


def classify(label: str):
    year_m = re.search(r'(20(?:1[7-9]|2[0-6]))', label)
    if not year_m:
        m = re.search(r'([12]\d)年', label)
        year = 2000 + int(m.group(1)) if m else None
    else:
        year = int(year_m.group(1))
    if not year or year < 2017 or year > 2026:
        return None
    subject = '行测' if ('行测' in label or '行政职业能力' in label) else ('申论' if '申论' in label else None)
    if not subject:
        return None
    letter = None
    m = re.search(r'[（(]([ABC])[）)]|([ABC])卷', label)
    if m:
        letter = next((g for g in m.groups() if g), None)
    form = f'{letter}卷' if letter else '安徽卷'
    return str(year), subject, form


def read_pdf_info(data: bytes):
    pages = ''
    answer_tail = ''
    verification = '仅检查文件头与可打开性'
    if PdfReader:
        tmp = ROOT / 'tmp_pdf_verify.pdf'
        try:
            tmp.write_bytes(data)
            reader = PdfReader(str(tmp))
            pages = str(len(reader.pages))
            chunks = []
            for page in reader.pages:
                try:
                    chunks.append(page.extract_text() or '')
                except Exception:
                    pass
            text = '\n'.join(chunks)
            answer_tail = str(bool(re.search(r'(参考答案|答案解析|答案)', text[-5000:])))
            verification = 'PDF文件头、页数与文本抽样通过'
        except Exception as exc:
            verification = f'文件头通过；PDF打开/文本抽样失败：{type(exc).__name__}'
        finally:
            try: tmp.unlink()
            except FileNotFoundError: pass
    else:
        verification = '文件头通过；未安装 pypdf，未核页数'
    return pages, answer_tail, verification


def main():
    session = requests.Session(); session.headers.update(UA)
    page = session.get(BASE, timeout=40)
    page.raise_for_status()
    doc = html.fromstring(page.content)
    candidates = []
    seen = set()
    for a in doc.xpath('//a[@href]'):
        href = urljoin(BASE, a.get('href'))
        label = ' '.join(''.join(a.itertext()).split())
        if 'static.32xueyuan.com' not in href or not href.lower().endswith('.pdf'):
            continue
        c = classify(label)
        if not c or href in seen:
            continue
        seen.add(href)
        candidates.append((label, href, *c))

    existing = []
    if OUT.exists():
        with OUT.open(encoding='utf-8-sig', newline='') as f:
            existing = list(csv.DictReader(f))
    by_url = {r.get('url') for r in existing}
    by_sha = {r.get('sha256') for r in existing if r.get('sha256')}
    new = []
    for label, url, year, subject, form in candidates:
        if url in by_url:
            continue
        response = session.get(url, timeout=60)
        response.raise_for_status()
        data = response.content
        if not data.startswith(b'%PDF'):
            raise RuntimeError(f'not a PDF: {url}')
        digest = hashlib.sha256(data).hexdigest()
        if digest in by_sha:
            new.append({'year': year, 'exam': '安徽省考', 'subject': subject, 'form': form,
                        'title': label, 'url': url, 'source': '展鸿教育公开附件页（gwyks.cn）',
                        'local_path': '', 'status': '与已有文件SHA-256一致，未重复保存',
                        'pages': '', 'answer_tail_detected': '', 'sha256': digest,
                        'verification': 'SHA-256去重通过'})
            continue
        folder = ROOT / '01_安徽省考' / year / subject / '原卷_机构公开版'
        folder.mkdir(parents=True, exist_ok=True)
        filename = safe(label)
        if not filename.lower().endswith('.pdf'):
            filename += '.pdf'
        path = folder / filename
        path.write_bytes(data)
        pages, answer_tail, verification = read_pdf_info(data)
        new.append({'year': year, 'exam': '安徽省考', 'subject': subject, 'form': form,
                    'title': label, 'url': url, 'source': '展鸿教育公开附件页（gwyks.cn）',
                    'local_path': path.relative_to(ROOT).as_posix(), 'status': '已下载，公开原卷附件',
                    'pages': pages, 'answer_tail_detected': answer_tail, 'sha256': digest,
                    'verification': verification})
        by_sha.add(digest)
        print(f'DOWNLOADED {year} {subject} {form} {path.name}', flush=True)
    rows = existing + new
    fields = ['year','exam','subject','form','title','url','source','local_path','status','pages','answer_tail_detected','sha256','verification']
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f'candidates={len(candidates)} existing={len(existing)} new={len(new)} total={len(rows)}')

if __name__ == '__main__': main()
