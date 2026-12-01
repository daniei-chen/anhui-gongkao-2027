from __future__ import annotations

import csv
import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from lxml import html


ROOT = Path(__file__).resolve().parent
BASE_URL = "https://gwy.gkzhenti.cn"
YEARS = set(range(2017, 2027))
SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
        )
    }
)


def clean_text(node: html.HtmlElement) -> str:
    lines = [" ".join(line.split()) for line in node.xpath(".//text()")]
    return "\n".join(line for line in lines if line)


def safe_segment(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*]+', "_", value).strip(" ._")
    return value or "未命名"


def classify_paper(title: str, province: str) -> tuple[str, str, str, bool] | None:
    year_match = re.search(r"20(?:1[7-9]|2[0-6])", title)
    if not year_match:
        return None
    year = int(year_match.group())

    if "行测" in title or "行政职业能力" in title:
        subject = "行测"
    elif "申论" in title:
        subject = "申论"
    else:
        return None

    if province == "安徽":
        if "定向选调生" in title or "选调生考试" in title:
            return str(year), subject, "定向选调生专项", False
        if "乡镇机关专项考试" in title:
            return str(year), subject, "乡镇机关专项", False
        if subject == "行测":
            return str(year), subject, "安徽卷", True
        match = re.search(r"安徽\s*([ABC])卷|安徽([ABC])卷|([ABC])卷", title)
        letter = next((part for part in match.groups() if part), None) if match else None
        form = f"{letter}卷" if letter else "安徽卷别待核"
        return str(year), subject, form, bool(letter)

    if "副省" in title or "省部" in title:
        form = "副省级"
    elif "地市" in title:
        form = "地市级"
    elif "行政执法" in title:
        form = "行政执法类"
    else:
        form = "卷别待核"
    if year <= 2022 and form == "行政执法类":
        return str(year), subject, "行政执法类（年份待核）", False
    return str(year), subject, form, form != "卷别待核"


def paper_folder(province: str, year: str, subject: str, form: str) -> Path:
    province_folder = "01_安徽省考" if province == "安徽" else "02_国家公务员考试"
    return ROOT / province_folder / year / subject / safe_segment(form) / "公开真题库文字版"


def save_paper(paper_url: str, title: str, province: str, year: str, subject: str, form: str) -> dict:
    folder = paper_folder(province, year, subject, form)
    folder.mkdir(parents=True, exist_ok=True)
    response = SESSION.get(paper_url, timeout=20)
    response.raise_for_status()
    document = html.fromstring(response.content)
    content = document.xpath('//*[@id="printcontent"]')
    if not content:
        return {
            "status": "题面页缺少可提取内容区",
            "paper_url": paper_url,
            "answer_url": "",
            "answer_status": "未检查",
            "explanation_url": "",
        }

    paper_id = paper_url.rstrip("/").rsplit("/", 1)[-1]
    question_text = clean_text(content[0])
    paper_path = folder / f"{safe_segment(title)}_题面.md"
    paper_path.write_text(
        "\n".join(
            [
                f"# {title}",
                "",
                f"- 题库来源：公开真题库",
                f"- 题面链接：{paper_url}",
                f"- 采集日期：{datetime.now().date().isoformat()}",
                "- 版本说明：按网站题名保留，部分省考卷为考生回忆版。",
                "",
                question_text,
                "",
            ]
        ),
        encoding="utf-8",
    )
    paper_hash = hashlib.sha256(paper_path.read_bytes()).hexdigest()

    answer_url = f"{BASE_URL}/answer/{paper_id}"
    if subject == "申论":
        return {
            "status": "已保存题面文字版",
            "paper_url": paper_url,
            "paper_path": paper_path.relative_to(ROOT).as_posix(),
            "paper_sha256": paper_hash,
            "answer_url": answer_url,
            "answer_path": "",
            "answer_status": "答案页跳转到需验证的解析页，未采集答案",
            "explanation_url": f"{BASE_URL}/explain/{paper_id}",
            "explanation_status": "页面要求算式验证",
        }

    answer_status = "无可提取答案"
    answer_path = ""
    try:
        answer_response = SESSION.get(answer_url, timeout=12, allow_redirects=True)
        answer_response.raise_for_status()
        answer_document = html.fromstring(answer_response.content)
        answer_title = answer_document.xpath("string(//title)").strip()
        answer_content = answer_document.xpath('//*[@id="printcontent"]')
        if answer_content:
            answer_text = clean_text(answer_content[0])
        else:
            answer_text = clean_text(answer_document.xpath("//body")[0])
        is_captcha = any(word in answer_text for word in ("填入算式结果", "点我验证", "安全验证"))
        if not is_captcha and len(answer_text) > 80 and "答案" in answer_title:
            answer_file = folder / f"{safe_segment(title)}_答案键.md"
            answer_file.write_text(
                "\n".join(
                    [
                        f"# {title}答案键",
                        "",
                        f"- 答案来源：公开真题库答案页，网站未说明该答案的原始机构来源。",
                        f"- 答案页：{answer_response.url}",
                        f"- 对应题面：{paper_url}",
                        f"- 采集日期：{datetime.now().date().isoformat()}",
                        "",
                        answer_text,
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            answer_path = answer_file.relative_to(ROOT).as_posix()
            answer_status = "已保存公开答案键"
        elif is_captcha:
            answer_status = "答案页要求验证，未采集"
        else:
            answer_status = f"答案页无答案内容或结构未知：{answer_response.url}"
    except requests.RequestException as error:
        answer_status = f"答案页请求失败：{type(error).__name__}"

    return {
        "status": "已保存题面文字版",
        "paper_url": paper_url,
        "paper_path": paper_path.relative_to(ROOT).as_posix(),
        "paper_sha256": paper_hash,
        "answer_url": answer_url,
        "answer_path": answer_path,
        "answer_status": answer_status,
        "explanation_url": f"{BASE_URL}/explain/{paper_id}",
        "explanation_status": "链接已登记；此站解析页可能要求算式验证",
    }


def main() -> None:
    list_pages = {
        "安徽": [
            f"{BASE_URL}/paper?cls=%E8%A1%8C%E6%B5%8B&province=%E5%AE%89%E5%BE%BD",
            f"{BASE_URL}/paper?cls=%E7%94%B3%E8%AE%BA&province=%E5%AE%89%E5%BE%BD",
        ],
        "国考": [
            f"{BASE_URL}/paper?cls=%E8%A1%8C%E6%B5%8B&province=%E5%9B%BD%E8%80%83",
            f"{BASE_URL}/paper?cls=%E7%94%B3%E8%AE%BA&province=%E5%9B%BD%E8%80%83",
        ],
    }
    records = []
    for province, urls in list_pages.items():
        for index_url in urls:
            try:
                response = SESSION.get(index_url, timeout=40)
                response.raise_for_status()
                index = html.fromstring(response.content)
            except requests.RequestException as error:
                records.append(
                    {
                        "exam": province,
                        "source_index": index_url,
                        "status": f"目录请求失败：{type(error).__name__}",
                    }
                )
                continue

            for anchor in index.xpath('//a[contains(@href, "/paper/")]'):
                title = " ".join("".join(anchor.itertext()).split())
                if province == "安徽" and "安徽" not in title:
                    continue
                if province == "国考" and not any(
                    marker in title
                    for marker in ("国考", "国家公考", "国家公务员", "国家录用公务员")
                ):
                    continue
                classification = classify_paper(title, province)
                if not classification:
                    continue
                year, subject, form, core_scope = classification
                if int(year) not in YEARS:
                    continue
                paper_url = urljoin(BASE_URL, anchor.get("href"))
                try:
                    result = save_paper(paper_url, title, province, year, subject, form)
                except requests.RequestException as error:
                    result = {
                        "status": f"题面请求失败：{type(error).__name__}",
                        "paper_url": paper_url,
                        "answer_url": "",
                        "answer_status": "未检查",
                        "explanation_url": "",
                    }
                records.append(
                    {
                        "exam": province,
                        "year": year,
                        "subject": subject,
                        "form": form,
                        "core_scope": core_scope,
                        "title": title,
                        "paper_id": paper_url.rsplit("/", 1)[-1],
                        "source_index": index_url,
                        **result,
                    }
                )
                time.sleep(0.18)

    output = ROOT / "90_来源与覆盖清单" / "公开真题库采集记录.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({field for record in records for field in record})
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)

    report = {
        "record_count": len(records),
        "paper_texts_saved": sum(bool(row.get("paper_path")) for row in records),
        "answer_keys_saved": sum(bool(row.get("answer_path")) for row in records),
        "captcha_or_gate": sum("验证" in row.get("answer_status", "") for row in records),
        "status_counts": {},
    }
    for record in records:
        status = record.get("status", "未标记")
        report["status_counts"][status] = report["status_counts"].get(status, 0) + 1
    (output.parent / "公开真题库采集汇总.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
