from __future__ import annotations

import csv
import hashlib
import json
import re
import urllib.parse
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / '10_历年真题库'
COV = LIB / '90_来源与覆盖清单' / '真题覆盖总表.csv'
LEDGER = LIB / '90_来源与覆盖清单' / '答案完整性台账.csv'
SRC = LIB / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
RAW = LIB / '90_来源与覆盖清单' / '已获取原卷来源.csv'
STATUS = LIB / '90_来源与覆盖清单' / '当前收集状态.json'
REPORT = LIB / '90_来源与覆盖清单' / '最终校验报告.md'


def split_files(value: str) -> list[str]:
    return [item for item in value.split(' | ') if item]


def resolve_declared(relpath: str) -> Path | None:
    for base in (ROOT, LIB):
        candidate = base / relpath
        if candidate.exists():
            return candidate
    return None


def main() -> None:
    with COV.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    with LEDGER.open(encoding='utf-8-sig', newline='') as f:
        ledger = list(csv.DictReader(f))
    with SRC.open(encoding='utf-8-sig', newline='') as f:
        sources = list(csv.DictReader(f))
    with RAW.open(encoding='utf-8-sig', newline='') as f:
        raw_rows = list(csv.DictReader(f))

    paper_ids = [row['paper_id'] for row in rows]
    duplicate_ids = sorted(k for k, v in Counter(paper_ids).items() if v > 1)
    groups = Counter((row['exam'], row['subject']) for row in rows)
    missing_files = []
    all_files = []
    for row in rows:
        for relpath in split_files(row.get('local_files', '')):
            all_files.append(relpath)
            if not (ROOT / relpath).exists():
                missing_files.append(relpath)
    all_files = sorted(set(all_files))

    missing_source_paths=[]
    raw_pdf_errors=[]
    for row in sources:
        relpath=row.get('local_path','').strip()
        if relpath and resolve_declared(relpath) is None:
            missing_source_paths.append(relpath)
    for row in raw_rows:
        relpath=row.get('local_path','').strip()
        if not relpath:
            continue
        path=resolve_declared(relpath)
        if path is None:
            missing_source_paths.append(relpath)
        elif path.suffix.lower()=='.pdf' and not path.read_bytes().startswith(b'%PDF'):
            raw_pdf_errors.append(relpath)

    pdf_errors = []
    pdf_hashes: dict[str, list[str]] = {}
    for relpath in all_files:
        if not relpath.lower().endswith('.pdf'):
            continue
        data = (ROOT / relpath).read_bytes()
        if not data.startswith(b'%PDF'):
            pdf_errors.append(relpath)
            continue
        pdf_hashes.setdefault(hashlib.sha256(data).hexdigest(), []).append(relpath)
    duplicate_pdfs = [paths for paths in pdf_hashes.values() if len(paths) > 1]

    answer_placeholder_errors = []
    answer_files = []
    for row in ledger:
        for relpath in split_files(row.get('answer_files', '')):
            if not relpath.lower().endswith('.md'):
                continue
            answer_files.append(relpath)
            text = (ROOT / relpath).read_text(encoding='utf-8', errors='ignore')
            if re.search(r'参考答案\s*[：:]\s*(?:null|none|\[object object\])', text, re.I):
                answer_placeholder_errors.append(relpath)
    answer_files = sorted(set(answer_files))

    broken_links = []
    link_count = 0
    for path in ROOT.rglob('*.md'):
        text = path.read_text(encoding='utf-8', errors='ignore')
        for match in re.finditer(r'(?<!!)\[[^\]]*\]\(([^)]+)\)', text):
            raw = match.group(1).strip()
            if raw.startswith('<') and raw.endswith('>'):
                raw = raw[1:-1]
            if not raw or raw.startswith('#') or re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', raw):
                continue
            relpath = urllib.parse.unquote(raw.split('#', 1)[0])
            if not relpath:
                continue
            link_count += 1
            target = (path.parent / relpath).resolve()
            try:
                target.relative_to(ROOT.resolve())
            except ValueError:
                broken_links.append((path.relative_to(ROOT).as_posix(), raw, '越出工作区'))
                continue
            if not target.exists():
                broken_links.append((path.relative_to(ROOT).as_posix(), raw, '目标不存在'))

    status_data = json.loads(STATUS.read_text(encoding='utf-8'))
    status_consistent = (
        status_data.get('target_papers') == len(rows)
        and status_data.get('missing_local_file_count') == len(missing_files)
        and status_data.get('answers_with_local_material')
        == sum(row.get('answer_level') != '未保存答案' for row in rows)
    )
    passed = all(
        [
            len(rows) == 87,
            groups.get(('安徽省考', '行测')) == 10,
            groups.get(('安徽省考', '申论')) == 27,
            groups.get(('国家公务员考试', '行测')) == 25,
            groups.get(('国家公务员考试', '申论')) == 25,
            not duplicate_ids,
            not missing_files,
            not missing_source_paths,
            not raw_pdf_errors,
            not pdf_errors,
            not duplicate_pdfs,
            not answer_placeholder_errors,
            not broken_links,
            len(ledger) == len(rows),
            status_consistent,
        ]
    )

    lines = [
        '# 真题库最终校验报告',
        '',
        f'- 校验日期：{date.today().isoformat()}',
        f'- 总体结果：{"通过" if passed else "未通过"}',
        f'- 覆盖表卷数：{len(rows)}',
        f'- 答案台账卷数：{len(ledger)}',
        f'- 唯一 paper_id 数：{len(set(paper_ids))}',
        f'- 重复 paper_id：{len(duplicate_ids)}',
        f'- 覆盖表引用本地文件：{len(all_files)}',
        f'- 缺失本地文件：{len(missing_files)}',
        f'- 来源表声明路径缺失：{len(missing_source_paths)}',
        f'- 原卷来源表 PDF 头异常：{len(raw_pdf_errors)}',
        f'- PDF 文件头异常：{len(pdf_errors)}',
        f'- PDF 字节重复组：{len(duplicate_pdfs)}',
        f'- 答案文件疑似 null 占位：{len(answer_placeholder_errors)}',
        f'- Markdown 相对链接检查：{link_count} 个',
        f'- Markdown 断链：{len(broken_links)}',
        f'- 当前收集状态 JSON 与覆盖表一致：{"是" if status_consistent else "否"}',
        '',
        '## 分组覆盖',
        '',
        '| 考试 | 科目 | 卷数 |',
        '| --- | --- | ---: |',
    ]
    for (exam, subject), count in sorted(groups.items()):
        lines.append(f'| {exam} | {subject} | {count} |')

    lines += ['', '## 答案等级', '', '| 等级 | 卷数 |', '| --- | ---: |']
    for level, count in Counter(row['answer_level'] for row in rows).most_common():
        lines.append(f'| {level} | {count} |')

    def append_problems(title: str, problems: list) -> None:
        lines.extend(['', f'## {title}', ''])
        if not problems:
            lines.append('无。')
        else:
            for problem in problems:
                lines.append(f'- `{problem}`')

    append_problems('重复 paper_id', duplicate_ids)
    append_problems('缺失本地文件', missing_files)
    append_problems('来源表路径缺失', sorted(set(missing_source_paths)))
    append_problems('原卷来源表 PDF 文件头异常', raw_pdf_errors)
    append_problems('PDF 文件头异常', pdf_errors)
    append_problems('PDF 字节重复', duplicate_pdfs)
    append_problems('答案 null 占位', answer_placeholder_errors)
    append_problems(
        'Markdown 断链',
        [f'{source} -> {target}（{reason}）' for source, target, reason in broken_links],
    )
    REPORT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({
        'passed': passed,
        'papers': len(rows),
        'missing_files': len(missing_files),
        'missing_source_paths': len(set(missing_source_paths)),
        'raw_pdf_errors': len(raw_pdf_errors),
        'pdf_errors': len(pdf_errors),
        'duplicate_pdf_groups': len(duplicate_pdfs),
        'placeholders': len(answer_placeholder_errors),
        'broken_links': len(broken_links),
        'report': str(REPORT),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
