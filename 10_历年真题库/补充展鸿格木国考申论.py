from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter
from datetime import date
from pathlib import Path

import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / '10_历年真题库'
AGENCY = LIB / '03_答案与解析_按机构'
SRC = LIB / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
BUCKET = 'https://zhanhong-32-read-able.oss-cn-hangzhou.aliyuncs.com'

INDIVIDUALS = [
    ('展鸿教育', '2022', '副省级', '2022国考申论副省级_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/19142840rztn.pdf'),
    ('展鸿教育', '2022', '地市级', '2022国考申论地市级_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/19142840gamf.pdf'),
    ('展鸿教育', '2022', '行政执法类', '2022国考申论行政执法类_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/191428405ynt.pdf'),
    ('展鸿教育', '2023', '副省级', '2023国考申论副省级_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/30172524c9hw.pdf'),
    ('展鸿教育', '2023', '地市级', '2023国考申论地市级_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/161443064sli.pdf'),
    ('展鸿教育', '2023', '行政执法类', '2023国考申论行政执法类_展鸿题面与参考答案解析.pdf', 'https://static.32xueyuan.com/zq//u/cms/www/202310/16144306tyrs.pdf'),
    ('展鸿教育', '2024', '副省级', '2024国考申论副省级_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/06/10/2024%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%89%AF%E7%9C%81%E7%BA%A7%EF%BC%89151401376.pdf'),
    ('展鸿教育', '2024', '地市级', '2024国考申论地市级_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/06/10/2024%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%9C%B0%E5%B8%82%E7%BA%A7%EF%BC%89142400309.pdf'),
    ('展鸿教育', '2024', '行政执法类', '2024国考申论行政执法类_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/09/23/2024%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E8%A1%8C%E6%94%BF%E6%89%A7%E6%B3%95%E7%B1%BB%EF%BC%89194601369.pdf'),
    ('展鸿教育', '2025', '副省级', '2025国考申论副省级_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/06/17/2025%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%89%AF%E7%9C%81%E7%BA%A7%EF%BC%89135523280.pdf'),
    ('展鸿教育', '2025', '地市级', '2025国考申论地市级_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/06/17/2025%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E5%9C%B0%E5%B8%82%E7%BA%A7%EF%BC%89135505861.pdf'),
    ('展鸿教育', '2025', '行政执法类', '2025国考申论行政执法类_展鸿题面与参考答案解析.pdf', BUCKET + '/upload/videos/2025/06/17/2025%E5%B9%B4%E5%9B%BD%E5%AE%B6%E5%85%AC%E5%8A%A1%E5%91%98%E5%BD%95%E7%94%A8%E8%80%83%E8%AF%95%E7%AC%94%E8%AF%95%E8%AF%95%E5%8D%B7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%EF%BC%88%E8%A1%8C%E6%94%BF%E6%89%A7%E6%B3%95%E7%B1%BB%EF%BC%89135451187.pdf'),
    ('格木教育', '2021', '地市级', '2021国考申论地市级_格木真题与参考解析.pdf', 'https://files.gemu.cn/w_uploads/2023/11/14/2021%E5%B9%B4%E5%9B%BD%E8%80%83%E5%9C%B0%E5%B8%82%E7%BA%A7%E3%80%8A%E7%94%B3%E8%AE%BA%E3%80%8B%E7%9C%9F%E9%A2%98-%E8%A7%A3%E6%9E%90.pdf'),
]
COMPILATION = (
    '展鸿教育', '2022-2024', '副省级|地市级|行政执法类',
    '2022-2024国考行测申论真题汇编_展鸿含答案解析.pdf',
    'https://static.32xueyuan.com/zq//u/cms/www/202410/23103951dzu6.pdf',
)


def download(url: str) -> bytes:
    response = requests.get(url, headers=UA, timeout=120)
    response.raise_for_status()
    data = response.content
    if not data.startswith(b'%PDF'):
        raise RuntimeError(f'not PDF: {url}')
    return data


def save_pdf(agency: str, year: str, form: str, filename: str, url: str, is_compilation: bool = False) -> dict:
    folder = AGENCY / agency.replace('教育','') / '国家公务员考试' / year / ('申论' if not is_compilation else '汇总')
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    data = download(url)
    path.write_bytes(data)
    reader = PdfReader(str(path))
    texts = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or '')
        except Exception:
            texts.append('')
    text = '\n'.join(texts)
    hits = {word: text.count(word) for word in ('参考答案', '答案解析', '评分标准', '格木解析')}
    text_path = path.with_name(path.stem + '_文字提取.md')
    text_path.write_text('\n'.join([
        f'# {year} 国考{"行测、申论真题汇编" if is_compilation else "申论" + form} {agency}', '',
        '- 资料类型：公开 PDF，题面与参考答案/解析',
        f'- 适用卷别：{form}',
        f'- 来源：{url}',
        f'- 采集日期：{date.today().isoformat()}',
        f'- 页数：{len(reader.pages)}',
        '- 文本命中：' + ', '.join(f'{k}={v}' for k, v in hits.items()), '',
        text, ''
    ]), encoding='utf-8')
    return {
        'agency': agency,
        'download_access': '公开直接PDF附件',
        'exam': '02_国家公务员考试',
        'form_label': form,
        'status': '公开PDF已保存，含题面与参考答案/解析' if sum(hits.values()) else '公开PDF已保存，题面待核答案',
        'subject': '行测/申论' if is_compilation else '申论',
        'title': path.stem,
        'url': url,
        'year': year,
        'local_path': path.relative_to(ROOT).as_posix(),
        'pages': str(len(reader.pages)),
        'sha256': hashlib.sha256(data).hexdigest(),
        'answer_hits': ', '.join(f'{k}:{v}' for k, v in hits.items() if v),
        'text_path': text_path.relative_to(ROOT).as_posix(),
    }


def update_sources(rows: list[dict]) -> int:
    old = []
    if SRC.exists():
        with SRC.open(encoding='utf-8-sig', newline='') as stream:
            old = list(csv.DictReader(stream))
    by_key = {(r.get('agency',''), r.get('url',''), r.get('local_path','')): r for r in old}
    for row in rows:
        by_key[(row['agency'], row['url'], row['local_path'])] = row
    merged = list(by_key.values())
    fields = sorted({key for row in merged for key in row})
    with SRC.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(merged)
    return len(merged)


def main():
    saved=[]
    for item in INDIVIDUALS:
        row=save_pdf(*item)
        saved.append(row)
        print('SAVED', row['year'], row['form_label'], row['pages'], row['answer_hits'], flush=True)
    row=save_pdf(*COMPILATION, is_compilation=True)
    saved.append(row)
    print('SAVED compilation', row['pages'], row['answer_hits'], flush=True)
    total=update_sources(saved)
    print(f'saved={len(saved)} source_rows={total}')


if __name__ == '__main__':
    main()
