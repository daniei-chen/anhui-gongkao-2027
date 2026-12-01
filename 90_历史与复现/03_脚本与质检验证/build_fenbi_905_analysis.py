from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW_PATH = ROOT / "fenbi_error_pages_complete.json"
MANIFEST_PATH = ROOT / "fenbi_asset_manifest.json"
DETAIL_JSON_PATH = ROOT / "fenbi_905_逐题分析.json"
DETAIL_CSV_PATH = ROOT / "fenbi_905_逐题分析.csv"
GROUP_CSV_PATH = ROOT / "fenbi_905_材料组汇总.csv"
REPORT_PATH = ROOT / "fenbi_905_错题分布与错因分析.md"
HANDOFF_PATH = ROOT / "HANDOFF_资料分析905题.md"


def clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def has_any(text: str, terms: tuple[str, ...] | list[str]) -> bool:
    return any(term in text for term in terms)


def theme_tags(text: str) -> list[str]:
    rules = [
        (
            "宏观经济与金融财政",
            (
                "贷款", "货币", "融资", "利率", "金融", "证券", "股票", "债券",
                "期货", "银行", "保险", "财政", "税收", "基金", "理财", "GDP",
                "地区生产总值", "经济运行", "市场主体", "社会消费品零售",
            ),
        ),
        (
            "工业产业与能源",
            (
                "工业", "制造业", "产量", "发电", "电力", "能源", "原油",
                "天然气", "钢", "铁", "铝", "煤炭", "水泥", "机器人", "汽车",
                "软件业务", "电子信息", "电容器", "化工", "白酒", "啤酒",
                "储能",
            ),
        ),
        (
            "贸易与开放",
            (
                "进出口", "出口", "进口", "外贸", "贸易", "一带一路", "欧盟",
                "美国", "国家（地区）", "外商", "顺差", "跨境电商",
            ),
        ),
        (
            "人口就业与民生",
            (
                "人口", "居民", "就业", "工资", "可支配收入", "消费支出",
                "民政", "养老", "社会保障", "医保", "医疗保险", "劳动",
                "民生", "贫困", "农民工", "城市化", "城镇人口",
            ),
        ),
        (
            "交通物流与通信",
            (
                "客运", "货运", "铁路", "公路", "航空", "机场", "快递",
                "物流", "移动互联网", "移动电话", "基站", "光缆", "通信",
                "流量", "邮政", "交通", "船舶",
            ),
        ),
        (
            "消费文旅与文化",
            (
                "旅游", "游客", "消费品", "零售", "商品", "电影", "演出",
                "文化", "图书", "文旅", "酒店", "住宿", "餐饮", "免税",
                "体育", "景区",
            ),
        ),
        (
            "科技创新与知识产权",
            (
                "专利", "发明", "R&D", "研发", "科技", "知识产权",
                "人工智能", "创新指数", "数字产业", "网络经济", "技术合同",
            ),
        ),
        (
            "农业资源与生态环境",
            (
                "农业", "农产品", "粮食", "作物", "种子", "林业", "水产",
                "畜牧", "水利", "贫困", "生态", "湿地", "环保", "环境",
                "天气", "雨季", "风暴潮", "绿色",
            ),
        ),
        (
            "房地产与工程建设",
            (
                "房地产", "商品房", "房屋", "建筑", "施工", "固定资产投资",
                "公路密度", "工程", "卫生机构", "基础设施",
            ),
        ),
        (
            "公共卫生与食品安全",
            (
                "卫生", "疾病", "医院", "药品", "食品安全", "抽检", "健康",
                "护士", "防疫", "流感", "医药",
            ),
        ),
        (
            "教育与人才",
            ("教育", "招生", "毕业生", "学历", "科技人力资源", "人才"),
        ),
    ]
    tags = [label for label, terms in rules if has_any(text, terms)]
    return tags or ["其他综合统计"]


def classify_question(question: dict, group: dict) -> dict:
    stem = clean(question.get("stem"))
    options_text = " ".join(clean(option.get("text")) for option in question.get("options", []))
    material = clean(group.get("material"))
    context = f"{material} {stem}"
    full_text = f"{stem} {options_text}"

    graphic_terms = ("折线图", "饼状图", "柱状图", "统计图", "图中", "图表", "曲线图", "图示")
    multi_terms = ("有几项", "有几条", "有几个", "有多少条", "下列信息中")
    forecast_terms = (
        "若保持", "若按", "按照", "假设", "预计", "推测", "到哪一年",
        "将首次", "将达到", "则到", "持续增长", "同比增量不变", "增速不变",
    )
    judge_terms = (
        "能够从", "能从", "可以推出", "推出的是", "不能从", "无法从",
        "无法推出", "不正确", "错误的是", "正确的是", "说法正确",
        "说法错误", "表述正确", "表述错误", "与资料相符", "相符合",
        "直接推断",
    )
    rank_terms = (
        "排序", "排名", "最高", "最低", "最大", "最小", "最多", "最少",
        "最快", "最慢", "第几", "从高到低", "从低到高", "变化幅度",
    )
    range_terms = ("范围", "区间", "以下哪个范围", "在以下哪个")
    growth_terms = (
        "同比", "环比", "增速", "增长率", "增幅", "增量", "下降",
        "百分点", "变化量", "变化幅度", "翻番",
    )
    ratio_terms = (
        "比重", "占比", "占", "倍", "平均", "每家", "每件", "每人",
        "每户", "每万人", "单位面积", "单位", "单价", "人均", "均值",
        "贡献率", "拉动",
    )
    time_terms = (
        "同比", "环比", "累计", "当月", "当期", "月均", "上半年",
        "下半年", "季度", "年末", "期末", "同期", "基期",
    )

    has_graph = has_any(stem, graphic_terms) or (
        bool(question.get("images"))
        and has_any(stem, ("下图", "图形", "哪个选项", "哪项最", "如下"))
    )
    has_multi = bool(re.search(r"[①②③④⑤⑥⑦]", stem) or has_any(stem, multi_terms))
    has_forecast = has_any(stem, forecast_terms)
    has_judge = has_any(stem, judge_terms)
    has_rank = has_any(stem, rank_terms)
    has_range = has_any(stem, range_terms)
    has_growth = has_any(stem, growth_terms)
    has_ratio = has_any(stem, ratio_terms)
    has_time = has_any(stem, time_terms)

    if has_graph:
        if has_any(stem, ("饼", "构成", "占全年比重")):
            primary_type = "图表识别：结构与饼图"
            graphic_action = "先按最大、次大、最小关系排除，再核对各部分相对比例。"
        elif has_any(stem, ("折线", "趋势", "变化趋势")):
            primary_type = "图表识别：折线与趋势"
            graphic_action = "先还原时间序列和单位，再区分变化方向、斜率与增速大小。"
        elif has_any(stem, ("柱状", "柱形")):
            primary_type = "图表识别：柱状图"
            graphic_action = "逐项核对横轴标签、柱高、单位和正负方向。"
        else:
            primary_type = "图表识别：综合图表"
            graphic_action = "先看坐标轴、单位、图例和材料口径，再找候选系列。"
        main_cause = "图表与数据序列对应错误"
        secondary_cause = "时间口径或占比关系复核不足"
    elif has_multi:
        primary_type = "综合判断：多陈述核验"
        main_cause = "多陈述未逐项核对"
        secondary_cause = "把“材料提过”误当成“能够推出”"
        graphic_action = ""
    elif has_forecast:
        primary_type = "条件预测与跨期外推"
        main_cause = "条件假设或外推模型选错"
        secondary_cause = "增量不变与增速不变混淆"
        graphic_action = ""
    elif has_rank:
        primary_type = "排序、极值与趋势比较"
        main_cause = "比较对象、方向或负增长处理错误"
        secondary_cause = "未统一指标、时间或单位"
        graphic_action = ""
    elif has_judge:
        primary_type = "综合判断与资料推出"
        main_cause = "证据链不完整或反向验证不足"
        secondary_cause = "漏看“不能/错误/无法推出”等限定词"
        graphic_action = ""
    elif has_range:
        primary_type = "范围估算"
        main_cause = "估算精度或选项区间判断错误"
        secondary_cause = "数量级或单位换算错误"
        graphic_action = ""
    elif has_growth and has_ratio:
        primary_type = "复合计算：增长与占比/平均"
        main_cause = "增长公式与分子分母关系混用"
        secondary_cause = "基期、总量口径或百分点与百分比混淆"
        graphic_action = ""
    elif has_growth:
        primary_type = "增长率、增量与变化量"
        main_cause = "增长公式或基期还原错误"
        secondary_cause = "同比、环比、累计和当期口径混淆"
        graphic_action = ""
    elif has_ratio:
        primary_type = "占比、倍数与平均数"
        main_cause = "分子、分母或总体口径错误"
        secondary_cause = "平均关系、单位量或倍数方向错误"
        graphic_action = ""
    else:
        primary_type = "基础量推算与直接计算"
        main_cause = "数据定位、列式或基础运算错误"
        secondary_cause = "单位换算或题目限定词遗漏"
        graphic_action = ""

    if has_graph:
        training_action = graphic_action
    elif has_multi:
        training_action = "每个陈述单列一行，依次写“成立 / 不成立 / 无法判断”，再汇总数量。"
    elif has_forecast:
        training_action = "先圈出题设保持的是增量、增速还是比例，再把外推公式完整写出。"
    elif has_rank:
        training_action = "先统一比较指标和单位；涉及负增长时，画出基期量和当期量后再比大小。"
    elif has_ratio:
        training_action = "列式前强制写出“分子是什么、分母是什么、时间是否一致”。"
    elif has_growth:
        training_action = "把现期量、基期量、增长量、增长率四栏写清楚，再选公式。"
    elif has_judge:
        training_action = "先还原题干要求的方向，再对每个选项做材料证据或反例核验。"
    else:
        training_action = "先在材料中圈出指标、时间和单位，再写完整算式，最后用选项做量级检查。"

    secondary_skills = []
    if has_time:
        secondary_skills.append("时间与基期口径")
    if has_growth:
        secondary_skills.append("增长/增量/百分点")
    if has_ratio:
        secondary_skills.append("分子分母与平均数")
    if has_rank:
        secondary_skills.append("比较排序与极值")
    if has_graph:
        secondary_skills.append("图表转换")
    if has_multi or has_judge:
        secondary_skills.append("逐项验证")
    if has_forecast:
        secondary_skills.append("条件外推")
    if has_range:
        secondary_skills.append("估算与区间")

    complexity = (
        2
        + int(bool(material))
        + int(has_graph)
        + int(has_multi)
        + int(has_forecast)
        + int(has_time)
        + int(has_judge)
        + int(len(stem) > 70)
        + int(len(material) > 700)
    )
    complexity_band = "高" if complexity >= 8 else "中" if complexity >= 5 else "低"
    priority = "高" if (
        primary_type.startswith("图表")
        or has_multi
        or has_forecast
        or primary_type.startswith("复合计算")
    ) else "中" if has_judge or has_rank or has_growth or has_ratio else "常规"

    return {
        "题型": primary_type,
        "主错因标签": main_cause,
        "次错因标签": secondary_cause,
        "能力标签": secondary_skills or ["数据定位与基础计算"],
        "主题标签": theme_tags(context),
        "训练动作": training_action,
        "复习优先级": priority,
        "复杂度代理": complexity,
        "复杂度档": complexity_band,
        "含图": "是" if has_graph else "否",
        "含资源": "是" if question.get("images") or question.get("materialImages") else "否",
        "多陈述": "是" if has_multi else "否",
        "条件预测": "是" if has_forecast else "否",
        "时间口径": "是" if has_time else "否",
        "综合判断": "是" if has_judge else "否",
    }


def analyse() -> None:
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    asset_by_url = {item["url"]: item for item in manifest}

    pages = sorted(raw["pages"], key=lambda page: page["active"])
    questions = [question for page in pages for question in page["questions"]]
    numbers = [question["number"] for question in questions]
    assert len(pages) == 91, f"Expected 91 pages, got {len(pages)}"
    assert len(questions) == 905, f"Expected 905 questions, got {len(questions)}"
    assert numbers == list(range(1, 906)), "Question numbers are not continuous"
    assert all(item.get("local_path") for item in manifest), "Asset download failure"

    groups = []
    current_group = None
    current_material_key = None
    records = []

    for question in questions:
        material = clean(question.get("material"))
        material_images = question.get("materialImages", [])
        material_key = (material, tuple(material_images))
        starts_material_group = bool(material or material_images)
        if (
            current_group is None
            or (starts_material_group and material_key != current_material_key)
        ):
            current_group = {
                "group_id": len(groups) + 1,
                "start": question["number"],
                "material": material,
                "material_images": material_images,
                "questions": [],
            }
            groups.append(current_group)
        current_group["questions"].append(question)
        current_group["end"] = question["number"]
        if starts_material_group:
            current_material_key = material_key

        classification = classify_question(question, current_group)
        image_urls = question.get("images", [])
        all_urls = image_urls + material_images
        local_images = [asset_by_url[url]["local_path"] for url in image_urls if url in asset_by_url]
        local_material_images = [
            asset_by_url[url]["local_path"] for url in material_images if url in asset_by_url
        ]
        question["images_local"] = local_images
        question["materialImages_local"] = local_material_images
        records.append(
            {
                "题号": question["number"],
                "所在页": (question["number"] - 1) // 10 + 1,
                "材料组": current_group["group_id"],
                "材料范围": f"{current_group['start']}-{current_group['end']}",
                "题型": classification["题型"],
                "主题标签": "；".join(classification["主题标签"]),
                "能力标签": "；".join(classification["能力标签"]),
                "主错因标签": classification["主错因标签"],
                "次错因标签": classification["次错因标签"],
                "复习优先级": classification["复习优先级"],
                "复杂度代理": classification["复杂度代理"],
                "复杂度档": classification["复杂度档"],
                "含图": classification["含图"],
                "含资源": classification["含资源"],
                "多陈述": classification["多陈述"],
                "条件预测": classification["条件预测"],
                "时间口径": classification["时间口径"],
                "综合判断": classification["综合判断"],
                "材料字数": len(material),
                "题干字数": len(clean(question.get("stem"))),
                "材料摘要": material[:260],
                "题干": clean(question.get("stem")),
                "选项": " | ".join(
                    f"{chr(65 + index)}. {clean(option.get('text'))}"
                    for index, option in enumerate(question.get("options", []))
                ),
                "本地题目图片": " | ".join(local_images),
                "本地材料图片": " | ".join(local_material_images),
                "训练动作": classification["训练动作"],
                "诊断边界": "错题页未提供原选项、正确答案、解析和耗时；此标签是按题面结构生成的首要诊断假设。",
            }
        )

    for group in groups:
        group["count"] = len(group["questions"])

    for question in questions:
        group = next(
            group
            for group in groups
            if group["start"] <= question["number"] <= group["end"]
        )
        question["material_group_id"] = group["group_id"]
        question["material_range"] = f"{group['start']}-{group['end']}"

    counts = {
        "questions": len(records),
        "pages": len(pages),
        "groups": len(groups),
        "questions_with_images": sum(record["含图"] == "是" for record in records),
        "questions_with_resources": sum(record["含资源"] == "是" for record in records),
        "multi_statement": sum(record["多陈述"] == "是" for record in records),
        "forecast": sum(record["条件预测"] == "是" for record in records),
        "time_scope": sum(record["时间口径"] == "是" for record in records),
        "integrated": sum(record["综合判断"] == "是" for record in records),
    }
    type_counts = Counter(record["题型"] for record in records)
    cause_counts = Counter(record["主错因标签"] for record in records)
    secondary_cause_counts = Counter(record["次错因标签"] for record in records)
    priority_counts = Counter(record["复习优先级"] for record in records)
    complexity_counts = Counter(record["复杂度档"] for record in records)
    theme_counts = Counter()
    for record in records:
        for theme in record["主题标签"].split("；"):
            theme_counts[theme] += 1

    topic_type = defaultdict(Counter)
    for record in records:
        primary_theme = record["主题标签"].split("；")[0]
        topic_type[primary_theme][record["题型"]] += 1

    group_size_counts = Counter(group["count"] for group in groups)
    detail_payload = {
        "source_url": raw["source"],
        "captured_on": str(date(2026, 11, 30)),
        "scope": "粉笔“我的错题”中的资料分析模块",
        "counts": counts,
        "type_counts": dict(type_counts),
        "main_cause_counts": dict(cause_counts),
        "secondary_cause_counts": dict(secondary_cause_counts),
        "priority_counts": dict(priority_counts),
        "complexity_counts": dict(complexity_counts),
        "theme_counts": dict(theme_counts),
        "group_size_counts": dict(group_size_counts),
        "records": records,
    }
    DETAIL_JSON_PATH.write_text(
        json.dumps(detail_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    fieldnames = list(records[0].keys())
    with DETAIL_CSV_PATH.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    with GROUP_CSV_PATH.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["材料组", "题号范围", "题数", "材料字数", "材料图片数", "材料摘要"],
        )
        writer.writeheader()
        for group in groups:
            writer.writerow(
                {
                    "材料组": group["group_id"],
                    "题号范围": f"{group['start']}-{group['end']}",
                    "题数": group["count"],
                    "材料字数": len(group["material"]),
                    "材料图片数": len(group["material_images"]),
                    "材料摘要": group["material"][:220],
                }
            )

    def table_rows(counter: Counter, total: int) -> list[str]:
        return [f"| {name} | {count} | {count / total:.1%} |" for name, count in counter.most_common()]

    top_priority = priority_counts.get("高", 0)
    top_three_types = type_counts.most_common(3)
    top_three_types_text = "、".join(f"{name}（{count}）" for name, count in top_three_types)
    top_cause = cause_counts.most_common(1)[0]
    high_share = top_priority / len(records)

    report = [
        "# 粉笔资料分析 905 道错题分布与错因分析",
        "",
        f"**数据日期：** 2026-11-30  ",
        f"**数据范围：** 粉笔“我的错题”当前筛选条件下的资料分析模块，91 页、905 题，题号 1—905 连续且无重复。  ",
        f"**材料覆盖：** {len(groups)} 个材料组；{counts['questions_with_resources']} 道题含图表、公式或图形资源，其中 {counts['questions_with_images']} 道需要直接识别图表；763 个题目资源已下载到本项目。",
        "",
        "## 核心结论",
        "",
        f"这份错题库的主体不是零散知识漏洞，而是资料分析中的结构化失误。题量最多的三类为 {top_three_types_text}；首选诊断标签中出现最多的是“{top_cause[0]}”，共 {top_cause[1]} 题。按现有规则，高优先级题 {top_priority} 道，占 {high_share:.1%}。",
        "",
        "这组结论反映的是“错题库存的构成”，不是各题型的真实错误率。因为没有该模块每类题的作答总数，不能把 905 题内部的占比直接解释成某种题型必然更差；要计算真实错误率，还需要累计练习量和各题型正确率。",
        "",
        "另外，错题列表没有显示你的原始选项、标准答案、解析和每题耗时。因此本文能逐题判断题型、数据口径和可能失误点，却不能确认你当时究竟是不会、算错、看错、二选一错，还是时间不够。报告把确定性较强的题型诊断与需要作答记录的个人错因分开处理。",
        "",
        "## 一、错题库结构",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 总错题 | {len(records)} |",
        f"| 页面 | {len(pages)} |",
        f"| 材料组 | {len(groups)} |",
        f"| 单题材料组 | {group_size_counts.get(1, 0)} |",
        f"| 两题材料组 | {group_size_counts.get(2, 0)} |",
        f"| 三题材料组 | {group_size_counts.get(3, 0)} |",
        f"| 四题材料组 | {group_size_counts.get(4, 0)} |",
        f"| 含图表/公式资源题 | {counts['questions_with_resources']} |",
        f"| 直接识别图表题 | {counts['questions_with_images']} |",
        f"| 多陈述题 | {counts['multi_statement']} |",
        f"| 条件预测题 | {counts['forecast']} |",
        f"| 涉及时间口径 | {counts['time_scope']} |",
        f"| 综合判断类 | {counts['integrated']} |",
        "",
        "单题和两题材料组占多数，说明错误覆盖的材料场景很广。复习时应按“能力标签”抽题，不必按照原页面顺序连续重做。含图题、多陈述题和条件预测题应单独成题包。",
        "",
        "## 二、题型分布",
        "",
        "| 题型 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(type_counts, len(records)),
        "",
        "题型标签允许一道题同时具备多个能力，例如增长题也可能涉及时间口径，但主表按首要题型互斥统计，所以各题型占比合计为 100%。",
        "",
        "## 三、错因标签分布",
        "",
        "| 主错因标签 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(cause_counts, len(records)),
        "",
        "| 次错因标签 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(secondary_cause_counts, len(records)),
        "",
        "这些标签是逐题诊断假设。最值得先处理的是能在多个题型中重复出现的失误，例如时间口径、分母选择、图表序列和限定词。单题型才会出现的错误放在专题训练中处理。",
        "",
        "## 四、主题分布",
        "",
        "| 材料主题 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(theme_counts, len(records)),
        "",
        "主题题数会大于 905，因为一道材料可能同时涉及经济、贸易、就业等多个标签。主题分布用于生成训练材料，不直接代表知识短板；资料分析真正决定得失的是口径、公式和比较关系。",
        "",
        "## 五、复杂度与复习优先级",
        "",
        "| 复杂度档 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(complexity_counts, len(records)),
        "",
        "| 复习优先级 | 题数 | 占 905 题 |",
        "|---|---:|---:|",
        *table_rows(priority_counts, len(records)),
        "",
        "复杂度是多特征的代理指标，由材料长度、题干宽度、图表、多陈述、时间口径、综合判断和条件预测共同构成，不是官方难度。高优先级表示这类题容易形成连续失误或迁移价值高，不代表单纯计算更复杂。",
        "",
        "## 六、按主题看主要题型",
        "",
        "| 主题 | 题量 | 最主要的三个题型 |",
        "|---|---:|---|",
    ]

    for theme, count in theme_counts.most_common():
        top_types = "；".join(
            f"{name} {type_count} 题" for name, type_count in topic_type[theme].most_common(3)
        )
        report.append(f"| {theme} | {count} | {top_types or '—'} |")

    report += [
        "",
        "## 七、错因归类：建议使用的八类个人标签",
        "",
        "1. **口径读错：** 同比与环比、累计与当期、上半年与全年、月末与当期。",
        "2. **分母错：** 分子找对，但总体、基期或比较对象选错；常见于占比、平均、倍数和人均。",
        "3. **公式错：** 增长量、增长率、基期量、比重变化、平均数变化不能正确列式。",
        "4. **计算/估算错：** 列式正确，运算、截位、数量级或单位换算出错。",
        "5. **图表错：** 坐标轴、单位、图例、时间顺序或系列对应错误。",
        "6. **比较错：** 排序、极值、负增长、百分点变化或变化方向判断错误。",
        "7. **判断错：** “能够/不能推出”“有几项”等题没有逐项核对证据。",
        "8. **执行问题：** 时间不足、跳跃、抄错数字、漏看“不正确”等限定词。",
        "",
        "实际复盘时，每题只选一个主错因和一个次错因。若当前只能凭题意判断，则优先使用前七类；第八类必须结合你的原始作答和耗时确认。",
        "",
        "## 八、结合 104 天计划的训练安排",
        "",
        "**第一周：处理高迁移风险的口径题。** 从逐题分析表中筛选“时间口径=是”，按同比、环比、累计、当期、基期分组。每题只写指标、时间、基期和公式，不急于计算。",
        "",
        "**第二周：处理分母与复合计算。** 筛选题型为“占比、倍数与平均数”和“复合计算”的题，强制写出分子与分母；连续做 20 题后，统计真实错误率和平均用时。",
        "",
        "**第三周：图表专题。** 使用项目内已下载的 763 个图表资源，按折线、饼图、柱状图和综合图表分组。先做候选序列识别，再做数值计算。",
        "",
        "**第四周：综合判断与条件预测。** 多陈述题逐项打勾，预测题先圈出“保持增量”还是“保持增速”。这两类题容易反复错，应做二次复盘而不是只看答案。",
        "",
        "后续每两周把新增错题补进同一套标签体系，比较各主错因的真实错误率、平均用时和重复错误次数。只有当某个标签在不同材料中反复出现时，才值得安排大块训练时间。",
        "",
        "## 九、文件说明",
        "",
        "- `fenbi_error_pages_complete.json`：修复后的 91 页原始结构化提取数据。",
        "- `fenbi_asset_manifest.json`：763 个题图、图表和公式资源的 URL、本地路径与校验信息。",
        "- `fenbi_error_assets/`：本地资源文件。",
        "- `fenbi_905_逐题分析.csv`：适合 Excel 筛选和标记的 905 行逐题分析表。",
        "- `fenbi_905_逐题分析.json`：结构更完整、可程序读取的版本。",
        f"- `fenbi_905_材料组汇总.csv`：{len(groups)} 个材料组的题号范围、题数与摘要。",
        "- `build_fenbi_905_analysis.py`：可重复运行的标注与汇总脚本。",
        "",
        "## 数据边界",
        "",
        "本次数据来自粉笔当前页面的资料分析错题列表；页面时间筛选范围为 2021-10-01 至 2026-11-30。首次提取在第 39—42 页发生分页抖动，已从第 1 页逐页重新校验到第 42 页并覆盖修复，最终题号 1—905 连续且无重复。逐题错因是根据题干、选项、材料和图表生成的诊断标签；个人真实错因仍需原始选项、标准答案和作答耗时才能最终确认。",
    ]
    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    handoff = [
        "# 资料分析 905 题分析交接",
        "",
        "## 当前状态",
        "",
        "- 已完整读取并修复粉笔资料分析错题：91 页、905 题。",
        "- 校验结果：题号 1—905 连续、无重复、无缺失。",
        f"- 已按材料重新组建 {len(groups)} 个材料组。",
        "- 已对全部 905 题生成题型、主题、能力、主/次错因、复杂度、复习优先级和训练动作标签。",
        "- 已下载 763 个图表、公式和图形资源，全部本地化。",
        "",
        "## 主要文件",
        "",
        "| 文件 | 用途 |",
        "|---|---|",
        "| `fenbi_905_错题分布与错因分析.md` | 面向阅读的总结报告 |",
        "| `fenbi_905_逐题分析.csv` | Excel 筛选、标注和二次复盘 |",
        "| `fenbi_905_逐题分析.json` | 程序读取和后续更新 |",
        "| `fenbi_905_材料组汇总.csv` | 查看材料与小题的连接关系 |",
        "| `fenbi_error_pages_complete.json` | 原始结构化数据，含题图本地路径 |",
        "| `fenbi_asset_manifest.json` | 资源 URL 与本地文件对应关系 |",
        "| `fenbi_error_assets/` | 763 个本地图片/公式资源 |",
        "| `build_fenbi_905_analysis.py` | 重新生成全部分析文件 |",
        "",
        "## 关键口径",
        "",
        "- 数据源：粉笔“我的错题”资料分析模块。",
        "- 筛选范围：2021-10-01 至 2026-11-30，新添加在前。",
        "- 粉笔当前统计：政治理论 251、常识 205、数量 373、言语 922、判断 1402、资料分析 905。本次只分析资料分析 905 题。",
        "- 每题估分：结合用户已确认的安徽行测口径，按每题 0.8 分估算。",
        "",
        "## 已知限制",
        "",
        "错题列表没有提供原选项、正确答案、解析、单题耗时或统一练习总量。因此：",
        "",
        "1. 逐题“主错因标签”是按题目结构生成的诊断假设，不是已验证的个人真实错因。",
        "2. 905 题内部占比不能直接当成各题型真实错误率。",
        "3. 无法仅凭当前数据区分“不会、算错、看错、二选一错、超时”。",
        "",
        "## 下一步",
        "",
        "1. 在 `fenbi_905_逐题分析.csv` 中增加两列：`个人原选项`、`正确答案`。",
        "2. 再增加 `作答耗时`、`是否二选一`、`实际主错因`、`实际次错因`。",
        "3. 用 `build_fenbi_905_analysis.py` 保留当前结构标签，并按实际记录计算各题型错误率、平均用时和重复错误率。",
        "4. 与 104 天计划联动：高优先级题进入每周专题，普通题进入日常限时训练，不从头到尾机械重刷。",
        "",
        "## 复现",
        "",
        "```powershell",
        "python build_fenbi_905_analysis.py",
        "```",
        "",
        "若后续重新采集原始页面，先保持 `fenbi_error_pages_complete.json` 的 905 题连续性，再运行上述脚本。",
        "",
        "## 提取故障记录",
        "",
        "首轮分页在第 39—42 页发生状态抖动，原始文件一度出现编号 381—390、401—410 重复，并缺少 391—400、411—420。已从第 1 页开始逐页重读到第 42 页，用正确页面覆盖 39—42 页后修复。最终完整性断言已通过。",
    ]
    HANDOFF_PATH.write_text("\n".join(handoff), encoding="utf-8")

    (ROOT / "fenbi_error_pages_complete.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    summary = {
        "counts": counts,
        "top_types": type_counts.most_common(10),
        "top_main_causes": cause_counts.most_common(10),
        "top_themes": theme_counts.most_common(10),
        "priority": priority_counts.most_common(),
        "complexity": complexity_counts.most_common(),
        "outputs": [
            str(DETAIL_JSON_PATH),
            str(DETAIL_CSV_PATH),
            str(GROUP_CSV_PATH),
            str(REPORT_PATH),
            str(HANDOFF_PATH),
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    analyse()
