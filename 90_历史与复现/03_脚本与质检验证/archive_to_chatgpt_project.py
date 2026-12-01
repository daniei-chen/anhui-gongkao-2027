from __future__ import annotations

import csv
import hashlib
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path


ANALYSIS_ROOT = Path(
    r"C:\Users\Administrator\.codex\visualizations\2026\11\30"
    r"\01a229d3-cf6c-7be0-a637-31499d041cec"
)
EXAM_ROOT = Path(r"D:\公考\省考\考情分析")
ANTIGRAVITY_ROOT = Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain"
    r"\90adf819-712b-4c26-8cc4-ce451d973fe5"
)
OLD_ARCHIVE_ROOT = Path(r"D:\AI\Gemini\1")
CHATGPT_PROJECT = Path(r"D:\我的文档\Documents\ChatGPT\公考")

ARCHIVE_NAME = "公考_2027_完整归档_2026-11-30.zip"
ARCHIVE_PATH = EXAM_ROOT / ARCHIVE_NAME


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_file(source: Path, destination_dir: Path) -> Path:
    ensure_dir(destination_dir)
    target = destination_dir / source.name
    if target.exists() and source.resolve() == target.resolve():
        return target
    shutil.copy2(source, target)
    return target


def copy_tree(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    shutil.copytree(source, destination, dirs_exist_ok=True, copy_function=shutil.copy2)


def classify_analysis_file(path: Path) -> Path:
    name = path.name
    if name.startswith("行测104天"):
        return CHATGPT_PROJECT / "03_104天训练计划"
    if name in {
        "analysis_run.log",
        "build_fenbi_905_analysis.py",
        "build_fenbi_all_analysis.py",
        "build_fenbi_workbook.mjs",
        "build_xingce_104day_schedule.py",
        "download_fenbi_all_assets.py",
        "download_fenbi_assets.py",
        "verify_fenbi_workbook.mjs",
    } or name.endswith(".inspect.ndjson"):
        return CHATGPT_PROJECT / "05_脚本与质检验证"
    if (
        name.startswith("fenbi_905")
        or name
        in {
            "fenbi_asset_manifest.json",
            "fenbi_error_pages_complete.json",
            "fenbi_error_pages_partial.json",
            "fenbi_error_pages_repaired.json",
            "fenbi_error_pages.json",
            "HANDOFF_资料分析905题.md",
        }
    ):
        return CHATGPT_PROJECT / "02_六模块错题分析" / "06_历史单模块与旧版"
    if name in {
        "fenbi_all_4059_逐题分析.csv",
        "fenbi_all_4059_逐题分析.json",
        "fenbi_4059_重点清单.csv",
        "fenbi_4059_材料组汇总.csv",
    }:
        return CHATGPT_PROJECT / "02_六模块错题分析" / "02_逐题数据"
    if name in {
        "fenbi_error_pages_all_complete.json",
        "fenbi_all_asset_manifest.json",
    }:
        return CHATGPT_PROJECT / "02_六模块错题分析" / "03_原始页面与资源索引"
    return CHATGPT_PROJECT / "02_六模块错题分析" / "01_主交付与汇总"


def classify_analysis_directory(path: Path) -> Path | None:
    if path.name in {"node_modules", "__pycache__"}:
        return None
    if path.name == "fenbi_all_assets":
        return CHATGPT_PROJECT / "02_六模块错题分析" / "04_图片与公式资源"
    if path.name in {"fenbi_error_assets", "fenbi_error_raw"}:
        return CHATGPT_PROJECT / "02_六模块错题分析" / "07_旧版原始抓取与资源"
    if path.name == "outputs":
        return CHATGPT_PROJECT / "05_脚本与质检验证" / "表格渲染检查"
    return CHATGPT_PROJECT / "02_六模块错题分析" / "08_其他中间数据"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_index() -> None:
    index = """# 2027 安徽省考“公考”项目归档索引

归档日期：2026-11-30  
当前会话：`01a229d3-cf6c-7be0-a637-31499d041cec`  
ChatGPT 项目：`公考`，项目 ID：`g-p-6b0d1c450818819197e7cc9c88cdadd2`  
外部来源对话：https://chatgpt.com/share/6b0cc682-0bc0-83ee-b9a9-5d7c9332d462

## 先看什么

1. `02_六模块错题分析/01_主交付与汇总/fenbi_4059_错题总表.xlsx`：六模块 4,059 题主表。
2. `02_六模块错题分析/01_主交付与汇总/fenbi_4059_六模块错题总报告.md`：结论、模块分布与复习顺序。
3. `02_六模块错题分析/01_主交付与汇总/HANDOFF_六模块4059题.md`：数据口径、限制和复现说明。
4. `03_104天训练计划/行测104天每周每日训练安排_4059题版.md`：当前执行版计划。
5. `03_104天训练计划/行测104天每日安排.csv` 与 `行测104天周计划.csv`：可导入日历或表格。

## 目录

- `01_考情与真题`：2025、2026 安徽行测 PDF，以及考情深度分析。
- `02_六模块错题分析`：汇总、逐题 CSV/JSON、原始页面、1,247 个图片公式资源、旧版中间数据。
- `03_104天训练计划`：104 天逐日安排、15 周计划与执行规则。
- `04_上下文与原始方案`：Antigravity 早期对话方案、PDF 提取中间文件、此前完整存档。
- `05_脚本与质检验证`：数据生成、资源下载、XLSX 构建与 QA 文件。
- `06_归档包`：可由本目录整体迁移的完整 ZIP。

## 核心口径

- 六模块总题数：4,059。
- 模块题数：政治理论 252、常识判断 205、数量关系 373、言语理解与表达 922、判断推理 1,402、资料分析 905。
- 优先级：P0 618、P1 1,778、P2 1,663。
- 图片、公式和示意图：1,247 个，全部下载成功，失败 0。
- XLSX 已重新导入验证：6 个工作表、逐题表 4,059 行、公式错误 0。
- 每题 0.8 分只用于错题库加权估值，不代表某张试卷的真实得分。

## 重要限制

粉笔页面没有提供个人原选项、正确答案、解析、单题耗时、是否二选一和重做结果。因此逐题“错因”是可执行的诊断假设，不是已经证实的个人错因。下一步优先补充 P0/P1 的真实作答数据，再重算错因。

## 完整性说明

本目录保留全部业务资料与校验产物，包括逐页抓取结果、历史中间版本、完整图片公式资源、脚本和 Excel 校验缓存。仅未复制 `node_modules` 依赖目录和 Python `__pycache__` 缓存；这两项属于可重建的运行环境，不是分析内容。
"""
    (CHATGPT_PROJECT / "00_归档索引.md").write_text(index, encoding="utf-8")

    handoff = """# 当前会话与考试上下文

## 用户目标

- 目标考试：2027 年安徽省公务员考试。
- 当前预计笔试日期：2027-03-14；具体日期仍以安徽官方公告为准。
- 用户自述：行测上次省考约 70 分，三大板块约 80% 正确率，数量关系没时间做，政治理论和常识判断约 50%—60%。
- 当前目标：按每题 0.8 分口径，把可争取分数提高到约 81—86 分。
- 工作状态：半全职，政府见习，行测优先，申论未纳入本轮 104 天表。

## 已完成内容

- 分析 2025、2026 安徽行测回忆版试卷及考情。
- 完整提取粉笔六个模块错题，共 4,059 题。
- 统一 10 类错因口径，并生成模块、题型、主题、错因和优先级汇总。
- 下载全部 1,247 个图片、公式和示意图资源。
- 制作并校验 `fenbi_4059_错题总表.xlsx`。
- 生成 2026-11-30 至 2027-03-13 的 104 天逐日训练计划，预计考试日为 2027-03-14。

## 关键备考判断

- 最大增量在数量关系：重点练几何、排列组合与概率，确保考场有时间做可拿分题。
- 判断推理先攻图形、空间和条件推理。
- 政治理论按最新政策原文成组核验，重点抓主体、范围、程度和关键词偷换。
- 常识判断以法律为主，冷门知识不追求全覆盖。
- 言语理解校准主旨、意图、细节和下文推断，避免习惯性选择“最全面”选项。
- 资料分析以保速为主，释放时间给数量。

## 数据边界

逐题错因来自题干结构、题型与既往表现，属于诊断假设。真实错因需要在总表中补充个人原选项、正确答案、耗时、是否二选一和重做结果。
"""
    (CHATGPT_PROJECT / "00_会话上下文交接.md").write_text(handoff, encoding="utf-8")


def main() -> None:
    ensure_dir(CHATGPT_PROJECT)

    for path in EXAM_ROOT.iterdir():
        if path.is_file():
            if path.name.startswith("行测104天"):
                copy_file(path, CHATGPT_PROJECT / "03_104天训练计划")
            else:
                copy_file(path, CHATGPT_PROJECT / "01_考情与真题")
    if (EXAM_ROOT / "tmp").exists():
        copy_tree(EXAM_ROOT / "tmp", CHATGPT_PROJECT / "04_上下文与原始方案" / "PDF提取中间文件")

    for path in ANALYSIS_ROOT.iterdir():
        if path.is_dir():
            target_dir = classify_analysis_directory(path)
            if target_dir is not None:
                copy_tree(path, target_dir / path.name)
        elif not path.name.startswith(ARCHIVE_NAME):
            copy_file(path, classify_analysis_file(path))

    for path in ANTIGRAVITY_ROOT.iterdir():
        if path.is_file():
            copy_file(
                path,
                CHATGPT_PROJECT / "04_上下文与原始方案" / "Antigravity早期对话与方案",
            )

    for path in OLD_ARCHIVE_ROOT.iterdir():
        if path.is_file():
            copy_file(
                path,
                CHATGPT_PROJECT / "04_上下文与原始方案" / "旧版完整存档",
            )

    write_index()

    all_files = sorted(
        (
            path
            for path in CHATGPT_PROJECT.rglob("*")
            if path.is_file() and path.name not in {
                "归档文件清单.csv",
                "归档校验汇总.json",
            }
        ),
        key=lambda path: str(path.relative_to(CHATGPT_PROJECT)).lower(),
    )

    manifest_path = CHATGPT_PROJECT / "归档文件清单.csv"
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["相对路径", "字节数", "SHA256"])
        for path in all_files:
            writer.writerow(
                [
                    path.relative_to(CHATGPT_PROJECT).as_posix(),
                    path.stat().st_size,
                    sha256(path),
                ]
            )

    category_counts: dict[str, dict[str, int]] = {}
    for path in all_files:
        relative = path.relative_to(CHATGPT_PROJECT)
        category = relative.parts[0] if len(relative.parts) > 1 else "[根目录]"
        entry = category_counts.setdefault(category, {"files": 0, "bytes": 0})
        entry["files"] += 1
        entry["bytes"] += path.stat().st_size

    summary = {
        "archive_date": "2026-11-30",
        "thread_id": "01a229d3-cf6c-7be0-a637-31499d041cec",
        "chatgpt_project_id": "g-p-6b0d1c450818819197e7cc9c88cdadd2",
        "chatgpt_project_folder": str(CHATGPT_PROJECT),
        "question_count": 4059,
        "asset_count": 1247,
        "priority_counts": {"P0": 618, "P1": 1778, "P2": 1663},
        "files_manifested": len(all_files),
        "bytes_manifested": sum(path.stat().st_size for path in all_files),
        "categories": category_counts,
        "excluded_rebuildable_items": ["node_modules", "__pycache__"],
    }
    (CHATGPT_PROJECT / "归档校验汇总.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    archive_dir = ensure_dir(CHATGPT_PROJECT / "06_归档包")
    portable_archive = archive_dir / ARCHIVE_NAME
    with zipfile.ZipFile(
        portable_archive,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=6,
    ) as archive:
        for path in sorted(
            (item for item in CHATGPT_PROJECT.rglob("*") if item.is_file()),
            key=lambda item: str(item.relative_to(CHATGPT_PROJECT)).lower(),
        ):
            if path == portable_archive or path == ARCHIVE_PATH:
                continue
            archive.write(path, arcname=path.relative_to(CHATGPT_PROJECT).as_posix())

    shutil.copy2(portable_archive, ARCHIVE_PATH)
    print(
        json.dumps(
            {
                **summary,
                "portable_archive": str(portable_archive),
                "portable_archive_bytes": portable_archive.stat().st_size,
                "workspace_copy": str(ARCHIVE_PATH),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
