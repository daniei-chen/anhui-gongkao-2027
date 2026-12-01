from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / '10_历年真题库'
COV = LIB / '90_来源与覆盖清单' / '真题覆盖总表.csv'
SRC = LIB / '90_来源与覆盖清单' / '机构答案与题库来源.csv'
RAW = LIB / '90_来源与覆盖清单' / '已获取原卷来源.csv'
PUBLIC = LIB / '90_来源与覆盖清单' / '公开真题库采集记录.csv'


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def form_match(path: Path, year: str, subject: str, form: str, exam: str) -> bool:
    s = path.as_posix()
    if year not in s or subject not in s:
        return False
    name = path.name
    if exam == '国家公务员考试' and year == '2017' and subject == '申论':
        # 华图 2017 年公开 PDF 将省级以上与市地以下两卷合并在同一文件中。
        return '2017国考申论_华图' in name
    if subject == '行测':
        if exam == '安徽省考':
            return '安徽' in name or '安徽' in s
        return form in s or form.replace('级','') in name
    letter = form[0]
    if f'{letter}卷' in name or f'（{letter}）' in name or f'({letter})' in name:
        return True
    if form in s:
        return True
    # 2025/2026 A卷题库页面使用“安徽A、普通选调卷”，目录被标为待核。
    return letter == 'A' and ('安徽卷别待核' in s or '安徽A' in name or '安徽A、' in name)


def target_local_files(row):
    exam_root = LIB / ('01_安徽省考' if row['exam'] == '安徽省考' else '02_国家公务员考试')
    year_root = exam_root / row['year'] / row['subject']
    result = []
    if year_root.exists():
        for p in year_root.rglob('*'):
            if not p.is_file() or p.suffix.lower() not in {'.md','.pdf'}:
                continue
            if p.name.startswith('._'):
                continue
            if form_match(p, row['year'], row['subject'], row['form'], row['exam']):
                result.append(rel(p))
    # 机构答案集中存放在独立目录，也纳入逐卷入口，避免答案文件只在来源表中可见。
    agency_root = LIB / '03_答案与解析_按机构'
    if agency_root.exists():
        for p in agency_root.rglob('*'):
            if p.is_file() and p.suffix.lower() in {'.md','.pdf'} and form_match(p, row['year'], row['subject'], row['form'], row['exam']):
                result.append(rel(p))
    # 用户已在项目中保留的 2025、2026 安徽行测 PDF 不在真题库子目录。
    old = row.get('local_files','')
    for item in old.split(' | '):
        if item and item not in result and (ROOT / item).exists(): result.append(item)
    return sorted(set(result))


def is_question(path: str) -> bool:
    return path.endswith('_题面.md')


def is_answer_key(path: str) -> bool:
    name = Path(path).name
    return path.endswith('_答案键.md') or (
        path.endswith('.md')
        and any(term in name for term in ('参考答案','答案解析','答案与解析','答案要点','参考要点'))
    )


def classify_status(files, row, raw_rows):
    qs = [f for f in files if is_question(f)]
    ans = [f for f in files if is_answer_key(f)]
    answer_key_files = [f for f in files if f.endswith('_答案键.md')]
    pdfs = [f for f in files if f.lower().endswith('.pdf')]
    raw_answers=[]
    for r in raw_rows:
        if r.get('year')==row['year'] and r.get('subject')==row['subject'] and r.get('form')==row['form'] and r.get('answer_tail_detected')=='True':
            raw_answers.append(r)
    has_answer_pdf = bool(raw_answers) or any(re.search(r'(含参考答案|参考答案|答案解析|参考解析)', Path(f).name) for f in pdfs)
    providers=[]
    if answer_key_files: providers.append('公开真题库答案键')
    if has_answer_pdf and any('/原卷_机构公开版/' in f for f in pdfs):
        providers.append('展鸿教育')
    if any('/展鸿/' in f and f.lower().endswith('.pdf') for f in pdfs):
        providers.append('展鸿教育')
    if any('/格木/' in f and f.lower().endswith('.pdf') for f in pdfs):
        providers.append('格木教育')
    if any('/环球网校/' in f and f.lower().endswith('.pdf') for f in pdfs):
        providers.append('环球网校')
    if any('/粉笔/' in f and f.endswith('.md') for f in files):
        providers.append('粉笔')
    if any('/安徽公考网/' in f and f.endswith('.md') for f in files):
        providers.append('安徽公考网')
    if any('/132公考/' in f for f in files):
        providers.append('132公考')
    if any('/永岸公考/' in f for f in files):
        providers.append('永岸公考')
    if any('/上岸村忠政/' in f for f in files):
        providers.append('上岸村/忠政')
    if any('/华图与本地教研/' in f for f in files):
        providers.append('华图教育；本地教研补全')
    if any('/夜雨聆风收录青蜂教研/' in f for f in files):
        providers.append('青蜂教研（夜雨聆风收录）')
    if any('/华图/' in f and (f.lower().endswith('.pdf') or '答案' in Path(f).name) for f in files):
        providers.append('华图教育')
    providers=sorted(set(providers))
    huatu_files = [f for f in files if '/华图/' in f]
    partial_huatu = any(
        '/华图/安徽省考/2024/申论/' in f and ('部分' in Path(f).name or '答案' in Path(f).name)
        for f in huatu_files
    )
    has_local_answer_key = bool(answer_key_files)
    full_huatu_pdf = any('/华图/国家公务员考试/' in f and f.lower().endswith('.pdf') for f in huatu_files)
    full_huatu_md = any('/华图/国家公务员考试/' in f and ('答案' in Path(f).name or '解析' in Path(f).name) for f in huatu_files)
    full_agency_md = any(
        '/03_答案与解析_按机构/' in f
        and f.endswith('.md')
        and '部分' not in Path(f).name
        and any(tag in Path(f).name for tag in ('参考答案','答案解析','答案与解析','答案要点'))
        for f in files
    )
    if qs and (has_local_answer_key or has_answer_pdf or full_huatu_pdf or full_huatu_md or full_agency_md):
        status='题面文字版 + 本地答案资料（需交叉核验）'
    elif qs and partial_huatu: status='已有题面与部分机构答案；其余答案待补'
    elif qs and pdfs: status='题面文字版 + 原卷PDF'
    elif qs: status='已有题面文字版；答案待核'
    elif pdfs and has_answer_pdf: status='原卷PDF（含参考答案线索）'
    elif pdfs: status='已有原卷PDF；题面文字版待补'
    else: status='已登记来源；未下载本地文件'
    notes=[]
    if qs: notes.append('题面多为网友回忆版')
    if has_local_answer_key: notes.append('答案键来自公开题库页面，建议与另一机构答案交叉核对')
    if has_answer_pdf: notes.append('本地PDF末尾检测到答案/解析字样，未等同于官方标准答案')
    if partial_huatu and not (has_local_answer_key or has_answer_pdf or full_agency_md): notes.append('华图网页仅保存了部分题目的参考答案，完整卷答案仍待补')
    if not (answer_key_files or has_answer_pdf or full_huatu_pdf or full_huatu_md or full_agency_md): notes.append('当前未保存可本地核验的机构答案')
    if row.get('answer_providers')=='爱真题': notes.append('爱真题仅登记了来源页面，附件下载权限待核')
    return status, ' | '.join(providers) if providers else '待查', '；'.join(notes)


def answer_level(files):
    names=' | '.join(Path(f).name for f in files)
    if any('/安徽公考网/' in f for f in files):
        return 'A：机构公开参考答案（含要点与作文/文种）'
    if '本地教研' in names and any(term in names for term in ('答案要点','同题','公开')):
        return '混合：同题公开答案与本地教研补全'
    if '同题异省' in names:
        return 'B：同题异省/同题多省'
    if '本地教研' in names:
        return 'D：本地教研补全'
    if '公开预览' in names:
        return 'A/B：公开教研预览'
    if any(name.endswith('_答案键.md') for name in names.split(' | ')):
        return 'A：公开题库答案键（非官方）'
    if any(term in names for term in ('完整参考答案','参考答案','答案解析','答案与解析')):
        return 'A：机构完整参考答案（非官方）'
    if any(term in names for term in ('_全文答案检测.md','参考解析','含答案解析')):
        return 'A：PDF全文检测答案标记'
    if any(term in names for term in ('答案要点','部分')):
        return 'C：答案要点或部分答案'
    return '未保存答案'


def source_urls_for(row, sources):
    exam_code = '01_安徽省考' if row['exam'] == '安徽省考' else '02_国家公务员考试'
    urls=[]
    for src in sources:
        if (
            src.get('exam') == exam_code
            and src.get('year') == row['year']
            and src.get('subject') == row['subject']
            and src.get('form_label') in ('', row['form'])
            and src.get('url','').startswith(('http://','https://'))
        ):
            urls.append(src['url'])
    return ' | '.join(sorted(set(urls)))


def rebuild(sources):
    with COV.open(encoding='utf-8-sig', newline='') as f: targets=list(csv.DictReader(f))
    with RAW.open(encoding='utf-8-sig', newline='') as f: raw_rows=list(csv.DictReader(f))
    out=[]
    for row in targets:
        files=target_local_files(row)
        status, providers, notes=classify_status(files,row,raw_rows)
        row['paper_status']=status
        row['answer_level']=answer_level(files)
        row['local_files']=' | '.join(files)
        row['source_pages']=source_urls_for(row,sources)
        row['answer_providers']=providers
        row['notes']=notes
        out.append(row)
    fields=['exam','year','subject','form','paper_id','paper_status','answer_level','local_files','source_pages','answer_providers','notes']
    with COV.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(out)
    return out


def rebuild_sources():
    with SRC.open(encoding='utf-8-sig',newline='') as f: old=list(csv.DictReader(f))
    with RAW.open(encoding='utf-8-sig',newline='') as f: raw=list(csv.DictReader(f))
    rows={(r.get('agency',''),r.get('url',''),r.get('local_path','')):r for r in old}
    for r in raw:
        if r.get('source','').startswith('展鸿') and r.get('local_path'):
            rows[('展鸿教育',r.get('url',''),r.get('local_path',''))]={
                'agency':'展鸿教育','download_access':'公开直接PDF附件','exam':'01_安徽省考','form_label':r.get('form',''),
                'status':r.get('status',''),'subject':r.get('subject',''),'title':r.get('title',''),
                'url':r.get('url',''),'year':r.get('year',''),'local_path':r.get('local_path',''),
                'answer_level':'A' if r.get('answer_tail_detected')=='True' else '',
                'integrity_note':'PDF 全文检测到答案/解析标记' if r.get('answer_tail_detected')=='True' else 'PDF题面或未检测到答案标记',
                'answer_hits':r.get('answer_text_hits',''),
                'pages':r.get('pages',''),
                'sha256':r.get('sha256',''),
                'retrieved_at':date.today().isoformat()}
    # 把本地公开答案键登记为独立来源，便于在目录中按来源检索。
    for p in LIB.rglob('*_答案键.md'):
        text=p.read_text(encoding='utf-8',errors='ignore')
        m=re.search(r'https?://[^\s)]+',text)
        exam='01_安徽省考' if '01_安徽省考' in p.as_posix() else ('02_国家公务员考试' if '02_国家公务员考试' in p.as_posix() else '')
        year=next((y for y in re.findall(r'20\d{2}',p.as_posix()) if 2017<=int(y)<=2026),'')
        subject='行测' if '/行测/' in p.as_posix() else ('申论' if '/申论/' in p.as_posix() else '')
        form=next((x for x in ['副省级','地市级','行政执法类','A卷','B卷','C卷','安徽卷'] if x in p.as_posix()),'')
        rows[('公开真题库',m.group(0) if m else '',rel(p))]={
            'agency':'公开真题库','download_access':'答案页面公开可读','exam':exam,'form_label':form,
            'status':'本地答案键已保存；非官方公告答案','subject':subject,'title':p.stem,
            'url':m.group(0) if m else '','year':year,'local_path':rel(p)}
    fields=sorted({k for r in rows.values() for k in r})
    with SRC.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows.values())
    return list(rows.values())


def report(targets, sources):
    counts=Counter((r['exam'],r['subject'],r['paper_status']) for r in targets)
    lines=[
        '# 近十年真题库整理状态', '',
        f'- 更新日期：{date.today().isoformat()}',
        '- 当前范围：2017—2026 年安徽省考与国家公务员考试，行测、申论；安徽省考按行测一套及申论 A/B/C（早期按实际卷别），国考按副省级、地市级及 2023 年起行政执法类。',
        '- 文件口径：题面文字版、公开原卷 PDF、机构公开答案分别记录；“目录可查”不计入已下载。', '',
        '## 总览', '',
        '|范围|目标卷数|已有题面/原卷|本地答案材料线索|仍需补齐或交叉核验|',
        '|---|---:|---:|---:|---:|'
    ]
    groups=defaultdict(list)
    for r in targets: groups[(r['exam'],r['subject'])].append(r)
    for key, rows in groups.items():
        ready=sum(r['paper_status']!='已登记来源；未下载本地文件' for r in rows)
        ans=sum('本地答案资料' in r['paper_status'] for r in rows)
        partial=sum('部分机构答案' in r['paper_status'] for r in rows)
        lines.append(f'|{key[0]} / {key[1]}|{len(rows)}|{ready}|{ans}（另有部分答案 {partial}）|{len(rows)-ans}|')
    lines += ['', '## 口径与下一步', '',
              '- 87 卷均已有题面或原卷，并均有至少一份本地答案、答案键或答案要点；这不等于 87 卷都有考试院官方标准答案。',
              '- 公开真题库的行测答案键已单独登记，适合先做答案核对；答案来源不是官方公布标准答案，遇到争议题应与华图、粉笔或中公的公开版本交叉核对。',
              '- 展鸿公开 PDF 已下载的卷保存在各年份科目下的“原卷_机构公开版”；部分 PDF 含参考答案或解析，已在来源表中单列。',
              '- 安徽省考申论已补入 2022 C、2023 A/B/C、2024 C、2025 A/B、2026 A/B/C 的本地答案或答案要点；其中同题异省、同材料变式和本地教研补全已在文件头单独标级。',
              '- 国考行测使用公开题库答案键，国考申论使用华图、展鸿、粉笔、格木和环球网校等公开材料；正式刷题时仍应对争议题做第二来源核对。',
              '- 可公开访问但需要登录、验证码、积分或付费的内容只保留来源链接，不计入已下载完整答案。', '',
              '## 文件入口', '',
              '- `00_真题库使用说明.md`：使用方法与范围。',
              '- `90_来源与覆盖清单/真题覆盖总表.csv`：逐卷状态。',
              '- `90_来源与覆盖清单/机构答案与题库来源.csv`：来源、下载权限、本地文件。',
              '- `01_安徽省考/`、`02_国家公务员考试/`：按年份、科目、卷别存放题面与原卷。',
              '- `03_答案与解析_按机构/`：按机构存放已保存的答案与解析。', '',
              '## 状态计数', '',
              '|状态|卷数|', '|---|---:|'
             ]
    for status,n in Counter(r['paper_status'] for r in targets).most_common(): lines.append(f'|{status}|{n}|')
    lines += ['', '## 答案等级计数', '', '|答案等级|卷数|', '|---|---:|']
    for level,n in Counter(r['answer_level'] for r in targets).most_common():
        lines.append(f'|{level}|{n}|')
    lines += [
        '',
        '同题异省、同题多省、本地教研和公开预览都已在对应答案文件头标级。逐卷明细见 `答案完整性台账.csv`。',
    ]
    (LIB/'90_来源与覆盖清单'/'近十年真题库整理状态.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return '\n'.join(lines)


def write_status_json(targets, sources):
    status_counts=Counter(r['paper_status'] for r in targets)
    levels=Counter(r['answer_level'] for r in targets)
    local_files=[]
    for row in targets:
        local_files.extend(x for x in row.get('local_files','').split(' | ') if x)
    missing=sorted({p for p in local_files if not (ROOT/p).exists()})
    pdfs=[]
    for row in targets:
        pdfs.extend(p for p in row.get('local_files','').split(' | ') if p.lower().endswith('.pdf') and (ROOT/p).exists())
    hashes={}
    for relpath in sorted(set(pdfs)):
        data=(ROOT/relpath).read_bytes()
        if not data.startswith(b'%PDF'):
            continue
        import hashlib
        digest=hashlib.sha256(data).hexdigest()
        hashes.setdefault(digest,[]).append(relpath)
    duplicate_groups=[paths for paths in hashes.values() if len(paths)>1]
    payload={
        'scope':{
            'years':'2017-2026',
            'jurisdictions':['安徽省考','国家公务员考试'],
            'subjects':['行测','申论'],
        },
        'target_papers':len(targets),
        'target_paper_status':dict(status_counts),
        'answer_level_counts':dict(levels),
        'source_rows':len(sources),
        'local_file_entries':len(set(local_files)),
        'missing_local_file_count':len(missing),
        'missing_local_files':missing,
        'pdf_file_entries':len(set(pdfs)),
        'pdf_byte_duplicate_groups':duplicate_groups,
        'last_updated':date.today().isoformat(),
        'answers_with_local_material':sum(r['answer_level']!='未保存答案' for r in targets),
        'answers_still_missing':sum(r['answer_level']=='未保存答案' for r in targets),
    }
    (LIB/'90_来源与覆盖清单'/'当前收集状态.json').write_text(
        json.dumps(payload,ensure_ascii=False,indent=2)+'\n',
        encoding='utf-8',
    )
    ledger_path=LIB/'90_来源与覆盖清单'/'答案完整性台账.csv'
    with ledger_path.open('w',encoding='utf-8-sig',newline='') as f:
        fields=['exam','year','subject','form','paper_id','answer_level','answer_providers','answer_files','notes']
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for row in targets:
            files=[
                p for p in row.get('local_files','').split(' | ')
                if p and (
                    any(tag in Path(p).name for tag in ('答案','解析','参考'))
                    or p.lower().endswith('.pdf')
                )
            ]
            writer.writerow({
                'exam':row['exam'],
                'year':row['year'],
                'subject':row['subject'],
                'form':row['form'],
                'paper_id':row['paper_id'],
                'answer_level':row['answer_level'],
                'answer_providers':row['answer_providers'],
                'answer_files':' | '.join(files),
                'notes':row['notes'],
            })
    return payload

if __name__=='__main__':
    sources=rebuild_sources(); targets=rebuild(sources); report(targets,sources)
    payload=write_status_json(targets,sources)
    print(json.dumps(payload,ensure_ascii=False,indent=2))
