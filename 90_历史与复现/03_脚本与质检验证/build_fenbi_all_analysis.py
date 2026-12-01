from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "fenbi_error_raw"
MODULES = [
    "政治理论",
    "常识判断",
    "数量关系",
    "言语理解与表达",
    "判断推理",
    "资料分析",
]
MODULE_ABBR = {
    "政治理论": "政",
    "常识判断": "常",
    "数量关系": "数",
    "言语理解与表达": "言",
    "判断推理": "判",
    "资料分析": "资",
}
MODULE_ORDER = {name: index for index, name in enumerate(MODULES)}
STUDY_ORDER = {
    "数量关系": 0,
    "判断推理": 1,
    "政治理论": 2,
    "常识判断": 3,
    "言语理解与表达": 4,
    "资料分析": 5,
}
POINT_PER_QUESTION = 0.8

CAUSE_BUCKETS = [
    "知识空缺或政策原文不熟",
    "概念/定义辨析错误",
    "审题与关键词遗漏",
    "公式或模型选择错误",
    "计算、数量级或单位错误",
    "图形与空间关系错误",
    "逻辑证据链或逐项验证不足",
    "比较、分类与方向错误",
    "时间管理与取舍",
    "抄写、正负号等操作失误",
]

COMMON_TOPIC_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "法律法治",
        (
            "宪法",
            "刑法",
            "民法",
            "民法典",
            "行政法",
            "诉讼法",
            "法律",
            "法条",
            "条例",
            "规定",
            "侵权",
            "合同",
            "处罚",
            "听证",
            "诉讼",
            "责任",
            "个人信息保护",
            "商业银行",
            "理财服务",
        ),
    ),
    (
        "历史人文",
        (
            "古代",
            "朝代",
            "先秦",
            "秦朝",
            "汉朝",
            "唐朝",
            "宋朝",
            "明朝",
            "清朝",
            "历史",
            "文物",
            "诗词",
            "诗句",
            "文学",
            "小说",
            "散文",
            "诗人",
            "词人",
            "成语",
            "俗语",
            "典籍",
            "王国维",
            "文化",
        ),
    ),
    (
        "地理自然",
        (
            "天体",
            "宇宙",
            "行星",
            "恒星",
            "地球",
            "地理",
            "地形",
            "地貌",
            "气候",
            "天气",
            "河流",
            "湖泊",
            "山脉",
            "海洋",
            "地震",
            "火山",
            "生态",
            "动物",
            "植物",
            "哀牢山",
        ),
    ),
    (
        "物理化学与科技",
        (
            "物理",
            "化学",
            "金属",
            "合金",
            "原子",
            "分子",
            "力学",
            "光学",
            "电磁",
            "量子",
            "航天",
            "卫星",
            "火箭",
            "人工智能",
            "DeepSeek",
            "科技",
            "工程",
            "材料",
            "能源",
        ),
    ),
    (
        "生物医学与健康",
        (
            "生物",
            "细胞",
            "蛋白质",
            "藻蓝蛋白",
            "医学",
            "疾病",
            "健康",
            "人体",
            "营养",
            "急救",
            "药物",
            "体育项目",
            "生理",
        ),
    ),
    (
        "经济金融",
        (
            "经济",
            "金融",
            "银行",
            "货币",
            "人民币",
            "美元",
            "外汇",
            "汇率",
            "利率",
            "证券",
            "保险",
            "财政",
            "税收",
            "贸易",
            "顺差",
            "GDP",
        ),
    ),
    (
        "公共管理与行政",
        (
            "政府",
            "行政管理",
            "公共",
            "管理",
            "危机",
            "应急",
            "组织",
            "公务员",
            "机构",
            "职责",
            "公开",
        ),
    ),
    (
        "生活与安全",
        (
            "生活常识",
            "食品",
            "消防",
            "安全",
            "交通",
            "家用",
            "急救",
            "预防",
            "化学品",
            "气体泄漏",
        ),
    ),
    (
        "军事国防",
        (
            "军事",
            "国防",
            "武器",
            "导弹",
            "军队",
            "战争",
            "舰",
            "战机",
        ),
    ),
]

POLITICS_TOPIC_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "哲学原理",
        (
            "哲理",
            "哲学",
            "唯物",
            "唯心",
            "辩证法",
            "矛盾",
            "量变",
            "质变",
            "实践",
            "认识",
            "意识",
            "规律",
            "联系",
            "发展观",
            "人民群众",
            "否定之否定",
        ),
    ),
    (
        "党的建设与全面从严治党",
        ("党的建", "党建", "廉洁", "从严治党", "反腐", "党性", "政绩观", "干部"),
    ),
    (
        "中国式现代化",
        ("中国式现代化", "民族复兴", "中华文明", "现代化强国"),
    ),
    (
        "高质量发展与经济",
        (
            "高质量发展",
            "经济",
            "市场经济",
            "金融",
            "科技",
            "创新",
            "民营经济",
            "产业链",
            "新质生产力",
            "贸易",
            "消费",
        ),
    ),
    (
        "全面深化改革",
        ("全面深化改革", "深化改革", "统一大市场", "体制机制", "改革创新"),
    ),
    (
        "城乡区域与乡村振兴",
        ("城乡", "区域协调", "乡村振兴", "城镇化", "城市工作", "粮食安全", "三农"),
    ),
    (
        "民生保障与就业",
        ("民生", "就业", "教育", "医疗卫生", "养老", "社会保障", "住房", "收入"),
    ),
    (
        "国家安全",
        ("国家安全", "公共安全", "安全能力", "总体国家安全观", "风险"),
    ),
    (
        "生态文明与绿色发展",
        ("生态文明", "绿色", "低碳", "环境", "生态", "双碳", "自然资源"),
    ),
    (
        "法治与全过程人民民主",
        ("法治", "依法治国", "全过程人民民主", "人大", "宪法", "民主"),
    ),
    (
        "民族宗教与统战",
        ("民族", "宗教", "统一战线", "统战", "中华民族共同体"),
    ),
    (
        "文化思想与意识形态",
        ("文化", "意识形态", "文化遗产", "思想文化", "宣传"),
    ),
    (
        "科技人才与网信",
        ("科技", "人才", "网络", "数字", "数据", "网信", "人工智能"),
    ),
    (
        "外交与国际关系",
        ("外交", "全球治理", "人类命运共同体", "一带一路", "和平共处", "国际"),
    ),
]

GENERAL_THEME_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("法律治理", ("法律", "法治", "行政", "制度", "权利", "责任", "政府", "监管")),
    ("经济商业", ("经济", "市场", "企业", "产业", "金融", "消费", "贸易", "利润")),
    ("科技教育", ("科技", "技术", "创新", "教育", "人工智能", "数字化", "科研")),
    ("文化历史", ("文化", "历史", "文学", "传统", "艺术", "诗词", "文明")),
    ("生态环境", ("生态", "环境", "自然", "气候", "能源", "绿色", "碳")),
    ("社会科学", ("社会", "人口", "就业", "民生", "心理", "群体", "家庭")),
    ("国际关系", ("国际", "全球", "国家", "世界", "外交", "贸易")),
]


def clean(value: str | None) -> str:
    if not value:
        return ""
    value = value.replace("\u00a0", " ").replace("\u3000", " ")
    value = re.sub(r"[ \t]+\n", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return re.sub(r"[ \t]{2,}", " ", value).strip()


def has_any(text: str, terms: tuple[str, ...] | list[str]) -> bool:
    return any(term in text for term in terms)


def tags_from_rules(text: str, rules: list[tuple[str, tuple[str, ...]]]) -> list[str]:
    scored: list[tuple[int, int, str]] = []
    for order, (label, terms) in enumerate(rules):
        score = sum(text.count(term) for term in terms if term in text)
        if score:
            scored.append((score, -order, label))
    return [label for _, _, label in sorted(scored, reverse=True)]


def unique_join(items: list[str], limit: int | None = None) -> str:
    output: list[str] = []
    for item in items:
        item = clean(item)
        if item and item not in output:
            output.append(item)
    if limit:
        output = output[:limit]
    return "；".join(output)


def option_text(q: dict[str, Any]) -> str:
    return "\n".join(clean(option.get("text")) for option in q.get("options", []))


def option_average_content_length(options: str) -> float:
    parts = [
        clean(part)
        for part in re.split(r"(?:^|\n)[A-D]\n+", options)
        if clean(part)
    ]
    return sum(len(part) for part in parts) / len(parts) if parts else math.inf


def all_question_images(q: dict[str, Any]) -> list[str]:
    urls = list(q.get("images", [])) + list(q.get("materialImages", []))
    for option in q.get("options", []):
        urls.extend(option.get("images", []))
    return list(dict.fromkeys(url for url in urls if url))


def marker_count(text: str) -> int:
    return len(re.findall(r"[①②③④⑤⑥⑦⑧⑨⑩]", text))


def is_multi_statement(stem: str, options: str) -> bool:
    patterns = (
        "正确的有几项",
        "正确的有（ ）",
        "正确的有(",
        "有几个",
        "有（ ）个",
        "有几条",
        "有几项",
        "下列信息中",
        "以下判断",
    )
    return marker_count(stem) >= 2 or marker_count(options) >= 2 or has_any(stem, patterns)


def complexity_proxy(record: dict[str, Any]) -> str:
    text_len = len(record["题干"]) + len(record["材料"]) + len(record["选项"])
    subtype = record["子题型"]
    if (
        record["是否多陈述"]
        or record["材料"]
        and len(record["材料"]) >= 350
        or text_len >= 850
        or has_any(subtype, ("空间", "排序", "复合", "多陈述", "几何"))
    ):
        return "高"
    if record["本地资源数"] or record["材料"] or text_len >= 260:
        return "中"
    return "低"


def general_theme(text: str) -> str:
    tags = tags_from_rules(text, GENERAL_THEME_RULES)
    return unique_join(tags[:2], 2) or "其他"


def classify_politics(stem: str, options: str) -> dict[str, str]:
    multi = is_multi_statement(stem, options)
    philosophy = has_any(
        stem,
        (
            "哲理",
            "哲学",
            "唯物",
            "唯心",
            "辩证法",
            "矛盾",
            "量变",
            "质变",
            "实践",
            "认识",
            "意识",
            "规律",
            "否定之否定",
            "联系的观点",
            "发展的观点",
        ),
    )
    meeting_file = has_any(
        stem,
        (
            "会议与",
            "会议对应",
            "审议通过",
            "印发",
            "政府工作报告",
            "全会",
            "报告指出",
            "会议提出",
        ),
    )
    scenario = has_any(stem, ("启示", "警示", "告诉我们", "措施", "举措", "做法", "路径"))
    topics = tags_from_rules(stem, POLITICS_TOPIC_RULES)
    topic = unique_join(topics[:3], 3) or "综合政策理论"

    if multi:
        subtype = "政策多陈述核验"
        main = "多陈述未逐条比对原文"
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary = "政策关键词、限定词或覆盖范围被偷换"
        secondary_bucket = "知识空缺或政策原文不熟"
        action = "把①②③④逐项拆开，分别标注“原文成立 / 偷换关键词 / 范围不符 / 主体错误”，最后再数正确项。"
    elif philosophy:
        subtype = "哲学原理与材料对应"
        main = "哲学原理与题干材料对应不准"
        main_bucket = "概念/定义辨析错误"
        secondary = "题干主旨、限定条件或因果方向漏看"
        secondary_bucket = "审题与关键词遗漏"
        action = "先给材料概括一个结论，再写原理的准确名称和对应句；排除只在字面相近的原理。"
    elif meeting_file:
        subtype = "会议文件与政策表述"
        main = "会议、文件、届次或时间对应不熟"
        main_bucket = "知识空缺或政策原文不熟"
        secondary = "主体、发布时间或文件范围混淆"
        secondary_bucket = "比较、分类与方向错误"
        action = "建立“会议/文件—时间—核心表述—易偷换词”四列表，优先核对最新全会、经济工作会议和政府工作报告。"
    elif scenario:
        subtype = "政策情景应用"
        main = "政策应用中的主体、边界或措施不匹配"
        main_bucket = "概念/定义辨析错误"
        secondary = "题干要求“做法/举措”但选了意义或结果"
        secondary_bucket = "审题与关键词遗漏"
        action = "先圈出题型是原理、意义还是措施，再核对实施主体、权限和适用条件。"
    else:
        subtype = "政策原文与表述判断"
        main = "政策原文不熟或记忆版本陈旧"
        main_bucket = "知识空缺或政策原文不熟"
        secondary = "关键词、主体或绝对化表述未逐字核对"
        secondary_bucket = "审题与关键词遗漏"
        action = "按“原文关键词—错误替换—正确表述”成对背记，遇到“首要、根本、核心、全面、唯一”逐词核对。"

    current = has_any(stem, ("2024", "2025", "2026", "十五五", "二十届", "最新"))
    priority = "P0" if multi or current or subtype == "哲学原理与材料对应" else "P1"
    reason = (
        "政治理论是你的低分区，且多陈述题需要逐项核验"
        if multi
        else "政治理论是你的低分区，政策性原文投入产出较高"
    )
    return {
        "题型": "政治理论",
        "子题型": subtype,
        "主题标签": topic,
        "能力标签": unique_join(
            [
                "政策原文识别",
                "限定词核对",
                "多陈述逐项判断" if multi else "概念对应",
                "最新时政跟踪" if current else "基础理论记忆",
            ],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": secondary,
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def classify_common(stem: str, options: str) -> dict[str, str]:
    context = f"{stem} {options}"
    topics = tags_from_rules(context, COMMON_TOPIC_RULES)
    topic = unique_join(topics[:3], 3) or "跨领域综合常识"
    first = topics[0] if topics else "跨领域综合常识"

    subtype_map = {
        "法律法治": "法律条文与案例应用",
        "历史人文": "历史事件、制度与文化常识",
        "地理自然": "地理、天体与自然现象",
        "物理化学与科技": "物理化学与科技应用",
        "生物医学与健康": "生物医学与健康生活",
        "经济金融": "经济金融与市场常识",
        "公共管理与行政": "公共管理与行政情境",
        "生活与安全": "生活安全与应急处置",
        "军事国防": "军事国防常识",
    }
    subtype = subtype_map.get(first, "跨领域知识判断")
    scenario = has_any(stem, ("某地", "某公司", "某商业", "发生", "拟", "下列做法", "情境"))

    if first == "法律法治":
        main = "法律概念、构成要件或适用条件不熟"
        main_bucket = "知识空缺或政策原文不熟"
        secondary = "案例主体、行为性质或权限边界误判"
        secondary_bucket = "概念/定义辨析错误"
        action = "每道法律题只写三项：调整对象、构成要件、法律后果；再用主体、行为、权限逐项排除。"
    elif scenario:
        main = "生活或行政情境与知识点的对应错误"
        main_bucket = "概念/定义辨析错误"
        secondary = "题干主体、场景或限定词漏看"
        secondary_bucket = "审题与关键词遗漏"
        action = "先识别情境中的主体、行为和限制条件，再调用对应知识点，避免只凭生活直觉作答。"
    elif first in ("历史人文", "地理自然", "物理化学与科技", "生物医学与健康"):
        main = "跨领域知识记忆空缺或概念混淆"
        main_bucket = "知识空缺或政策原文不熟"
        secondary = "相近概念、时代、地点或现象特征混淆"
        secondary_bucket = "比较、分类与方向错误"
        action = "围绕错题所在主题整理“人物/时间/地点/概念—特征—常见混淆项”三列表，冷门细节不追求全覆盖。"
    elif first == "经济金融":
        main = "经济金融概念或政策工具含义混淆"
        main_bucket = "概念/定义辨析错误"
        secondary = "变量方向、主体或适用场景判断错误"
        secondary_bucket = "比较、分类与方向错误"
        action = "写出指标的一个日常例子和反向变化，区分概念本身、影响因素与政策结果。"
    else:
        main = "知识定位或选项逐项核验不足"
        main_bucket = "知识空缺或政策原文不熟"
        secondary = "绝对化表述或相近选项未核对"
        secondary_bucket = "审题与关键词遗漏"
        action = "先判断题目领域，再用“人物/概念、范围、程度、因果”四类错误检查选项。"

    priority = "P0" if first == "法律法治" else ("P1" if first in ("公共管理与行政", "经济金融") else "P2")
    reason = (
        "法律范围相对稳定，且是你的常识主攻方向"
        if priority == "P0"
        else "常识覆盖过广，只保留高复用主题"
        if priority == "P2"
        else "应用型常识可用固定规则排除"
    )
    return {
        "题型": "常识判断",
        "子题型": subtype,
        "主题标签": topic,
        "能力标签": unique_join(
            ["知识定位", "概念辨析", "情境对应" if scenario else "选项排除", "关键词核验"],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": secondary,
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def classify_quantity(stem: str, options: str, images: list[str]) -> dict[str, str]:
    geometric_terms = (
        "面积",
        "三角形",
        "圆形",
        "圆柱",
        "圆锥",
        "正方形",
        "长方形",
        "正方体",
        "长方体",
        "几何",
        "周长",
        "体积",
        "坐标",
        "管道",
        "最短距离",
        "影子",
        "高度",
        "角度",
        "多边形",
        "展开图",
    )
    probability_terms = ("概率", "随机", "至少取到", "取后不放回", "抽到")
    counting_terms = (
        "排列",
        "组合",
        "分给",
        "分配",
        "名额",
        "多少种",
        "不同的方案",
        "不同的可能",
        "值班",
        "座位",
        "染色",
        "至少售出",
        "一定有二份",
        "排序",
    )
    engineering_terms = ("工程", "合作完成", "加工", "抛光", "生产效率", "完成全部生产任务", "加工零件")
    travel_terms = ("速度", "路程", "相遇", "追及", "顺流", "逆流", "火车", "桥", "接力", "跑道", "船")
    profit_terms = ("利润", "成本", "售价", "进价", "定价", "打折", "促销", "盈利", "收入")
    mixture_terms = ("浓度", "盐水", "酒精", "混合后", "溶液")
    calendar_terms = ("年龄", "日期", "星期", "月", "日历", "闰年", "钟表", "时针", "分针", "每隔")
    extrema_terms = ("至少", "至多", "最多", "最少", "最大值", "最小值", "最低", "最高")
    number_terms = ("整除", "余数", "数列", "周期", "循环", "数字", "尾数", "因数", "倍数")

    if images or has_any(stem, geometric_terms):
        subtype = "几何、图形与空间路径"
        topic = "几何与空间"
        main_bucket = "图形与空间关系错误"
        secondary_bucket = "公式或模型选择错误"
        main = "几何关系、辅助线或展开图识别方向错误"
        secondary = "面积体积、勾股或相似模型选择错误"
        action = "先重画图形并标出已知量，再写“所求—相关图形—公式”三步；空间题优先展开或作辅助线。"
        priority = "P0"
        reason = "几何是数量中最可能靠固定模型快速拿分的部分，也已明确为你的短板"
    elif has_any(stem, probability_terms):
        subtype = "概率"
        topic = "概率"
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "比较、分类与方向错误"
        main = "随机事件边界、放回方式或条件关系判断错误"
        secondary = "正面与反面事件、排列与组合口径混淆"
        action = "先写样本空间和事件定义，再标明是否放回、是否有顺序，最后选正算或逆算。"
        priority = "P0"
        reason = "概率题在安徽卷数量中占比稳定，模型固定且便于短期提分"
    elif has_any(stem, counting_terms):
        subtype = "排列组合与计数"
        topic = "排列组合"
        main_bucket = "比较、分类与方向错误"
        secondary_bucket = "概念/定义辨析错误"
        main = "计数对象、是否有序或分类边界判断错误"
        secondary = "重复计数、漏算边界或“至少/至多”转化错误"
        action = "先写“选谁—是否排顺序—是否允许重复”，再用分类加法或分步乘法；最后用小规模枚举校验。"
        priority = "P0"
        reason = "安徽卷排列组合题量较高，方法与边界可固化成模板"
    elif has_any(stem, engineering_terms):
        subtype = "工程与效率"
        topic = "工程效率"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "时间管理与取舍"
        main = "工作量、效率和时间的关系建模错误"
        secondary = "考场时间挤压下仓促列式"
        action = "统一设总工程量为1或最小公倍数，先列效率表，再处理合作、轮换和休息。"
        priority = "P1"
        reason = "工程题模型固定，但需要给数量模块留出实际作答时间"
    elif has_any(stem, travel_terms):
        subtype = "行程与速度"
        topic = "行程"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "相遇追及、流水行船或变速模型选择错误"
        secondary = "路程、速度、时间及单位换算错误"
        action = "先画线段图标方向，统一单位，再判断相遇、追及、流水或变速模型。"
        priority = "P1"
        reason = "行程题有成熟模型，但计算链较长，适合作为第二梯队"
    elif has_any(stem, profit_terms):
        subtype = "经济利润"
        topic = "经济利润"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "成本、售价、利润率和折扣口径混淆"
        secondary = "基数是成本还是售价、降价次数或总量换算错误"
        action = "列表写成本、定价、实际售价、利润四列，所有百分比先标明基数。"
        priority = "P1"
        reason = "经济利润题模型固定，适合限时短练"
    elif has_any(stem, mixture_terms):
        subtype = "浓度与混合"
        topic = "浓度混合"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "溶质守恒、溶液总量或混合比例关系错误"
        secondary = "百分比与质量单位换算错误"
        action = "画混合前后两列，始终用“溶质质量=溶液质量×浓度”守恒列式。"
        priority = "P1"
        reason = "浓度题可用守恒法快速稳定处理"
    elif has_any(stem, calendar_terms):
        subtype = "日期、年龄与周期"
        topic = "周期与时间"
        main_bucket = "比较、分类与方向错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "周期起点、闰年边界或年份差计算错误"
        secondary = "首尾是否计入、月份天数或钟表角度错误"
        action = "先确定周期和起点，再用列表或余数处理；日期题特别标记“含首含尾”和闰年。"
        priority = "P1"
        reason = "周期题规则清楚，适合模板化练习"
    elif has_any(stem, number_terms):
        subtype = "数论、数列与余数"
        topic = "数论数列"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "整除、余数、递推或周期规律识别错误"
        secondary = "边界项或运算顺序错误"
        action = "先算小规模前几项找规律，并验证余数/递推条件，再推一般项。"
        priority = "P2"
        reason = "题型上手较慢，优先级低于几何和排列组合"
    else:
        subtype = "综合应用与方程"
        topic = "方程与应用"
        main_bucket = "时间管理与取舍" if has_any(stem, extrema_terms) else "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "考场时间挤压下未做或仓促建模"
        secondary = "等量关系、极值条件或基础运算错误"
        action = "先判断是否能在90秒内列出等量关系；不能则标记跳过，把时间留给几何和排列组合。"
        priority = "P2"
        reason = "综合题变式多，投入产出低于固定模型题"

    # The user's stated bottleneck was insufficient time. Record it as a
    # secondary time risk for otherwise classified quantity questions.
    if main_bucket != "时间管理与取舍":
        time_note = "既往自述数量模块常因时间不足未做，需在限时套题中验证"
    else:
        time_note = "本类型计算链较长，时间风险应先于复杂公式排查"

    return {
        "题型": "数量关系",
        "子题型": subtype,
        "主题标签": topic,
        "能力标签": unique_join(
            ["模型识别", "列式", "估算", "时间取舍" if priority != "P0" else "图形化建模"],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": unique_join([secondary, time_note], 2),
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def classify_verbal(stem: str, options: str) -> dict[str, str]:
    numbered_options = marker_count(options) >= 2 or re.search(r"①②③④", options)
    avg_option_length = option_average_content_length(options)
    is_fill = bool(
        has_any(
            stem,
            (
                "依次填入",
                "填入画横线",
                "填入划线",
                "填入文中",
                "划横线",
                "划线部分",
                "填在横线",
                "填入横线",
                "填入括号",
                "选择最恰当的一组",
            ),
        )
        or re.search(r"_{3,}", stem)
        or "（ ）" in stem[-45:]
        or "( )" in stem[-45:]
        or (
            avg_option_length <= 12
            and not has_any(
                stem,
                (
                    "主旨",
                    "主要",
                    "概括",
                    "观点",
                    "标题",
                    "推出",
                    "符合",
                    "不符合",
                    "正确",
                    "错误",
                    "重新排序",
                    "按顺序排列",
                ),
            )
        )
    )

    if has_any(stem, ("重新排列", "重新排序", "按顺序排列", "语句排序", "排序最", "顺序正确的是")) or (
        is_fill and numbered_options
    ):
        subtype = "语句排序与语篇衔接"
        topic = general_theme(stem)
        main_bucket = "比较、分类与方向错误"
        secondary_bucket = "审题与关键词遗漏"
        main = "指代、关联词与话题顺序的衔接线索定位错误"
        secondary = "首句边界、代词指代或转折因果线索漏看"
        action = "先找首句和下定义句，再抓代词、关联词、重复名词与时间推进；排完检查话题是否连续。"
    elif has_any(stem, ("空缺处", "加一个中心句", "依次填入文段画横线处")):
        subtype = "语句补写与衔接"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "上下文功能、话题边界或句间关系判断错误"
        secondary = "补写句只承接局部，不能同时衔接前后文"
        action = "先判断空缺处承担总起、过渡、解释还是总结功能，再检查前后主语和关键词是否连续。"
    elif is_fill:
        subtype = "逻辑填空"
        topic = general_theme(stem)
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "审题与关键词遗漏"
        main = "词义轻重、感情色彩、搭配范围或语体辨析错误"
        secondary = "转折、并列、递进、因果等语境关系漏看"
        action = "先判断每空所在句的逻辑关系和语义方向，再比较词语的固定搭配、程度和色彩，最后整句回读。"
    elif has_any(
        stem,
        (
            "接下来",
            "下文最可能",
            "下文最不可能",
            "紧承这段文字",
            "承接上述文字",
            "上一段谈论",
            "文章的内容最有可能",
            "文章最可能讲的是",
        ),
    ):
        subtype = "篇章衔接与上下文推断"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "尾句话题落点和新旧信息边界判断错误"
        secondary = "把上文已讲内容或无关延伸误认为下文"
        action = "圈出末句核心名词和仍然悬而未决的问题，优先选择与尾句话题直接衔接且尚未展开的选项。"
    elif "标题" in stem:
        subtype = "标题选择"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "标题概括范围与文段核心对象不匹配"
        secondary = "标题过度文学化、过窄或只覆盖局部"
        action = "先写“对象+核心动作/观点”，排除只覆盖例子、范围过大和脱离文体的标题。"
    elif has_any(stem, ("认同", "态度", "看法")):
        subtype = "观点态度"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "作者立场、批评或支持对象判断错误"
        secondary = "把客观介绍误作赞同，或忽略语气强弱"
        action = "先标出评价性词语和转折，再区分作者立场、引用观点与客观事实。"
    elif has_any(stem, ("意在说明", "意在强调", "意在", "启示", "想表达")):
        subtype = "意图判断"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "概念/定义辨析错误"
        main = "对策句、转折后重点或作者倾向的落点判断错误"
        secondary = "引申力度过强，或把举例内容当成中心观点"
        action = "先判断是问题、原因、对策还是价值，再比较选项的引申幅度；对策文段优先选择可落地的对策。"
    elif has_any(
        stem,
        (
            "主旨",
            "主要说明",
            "主要介绍",
            "主要表达",
            "主要强调",
            "主要说",
            "主要论述",
            "主要讲",
            "主要是",
            "重在说明",
            "旨在说明",
            "概括",
            "观点",
        ),
    ):
        subtype = "主旨概括"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "转折、总结或对策后的中心句识别不准"
        secondary = "选项范围过大、过窄或替换核心对象"
        action = "先压缩每句功能，标记背景—问题—原因—对策—结论，再选择能覆盖全文重心且表述最稳定的选项。"
    elif has_any(stem, ("符合", "不符合", "正确", "错误", "可以推出", "不能推出", "理解", "根据这段文字")):
        subtype = "细节判断"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "审题与关键词遗漏"
        main = "选项未逐项回文定位和验证"
        secondary = "偷换范围、时态、主体或程度"
        action = "把四个选项都拆成“主体+条件+结果”，逐项回原文定位；重点检查绝对词、因果替换和范围扩张。"
    elif has_any(stem, ("含义", "意味着", "理解不正确")):
        subtype = "词句理解"
        topic = general_theme(stem)
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "审题与关键词遗漏"
        main = "词句在具体语境中的含义和外延判断错误"
        secondary = "脱离上下文套用常见义"
        action = "把划线词句放回前后两句，用同义改写和上下文例证双重校验。"
    else:
        subtype = "片段阅读综合"
        topic = general_theme(stem)
        main_bucket = "审题与关键词遗漏"
        secondary_bucket = "比较、分类与方向错误"
        main = "题型任务和设问限定词识别不清"
        secondary = "选项范围或表达重心不匹配"
        action = "先圈出设问问的是主旨、细节、意图还是下文，再按题型固定步骤处理。"

    priority = "P1" if subtype not in ("逻辑填空",) else "P2"
    reason = (
        "片段阅读需要校准命题人落点，适合作为你的提分点"
        if priority == "P1"
        else "言语整体基础较好，逻辑填空以维持语感和限时正确率为主"
    )
    return {
        "题型": "言语理解与表达",
        "子题型": subtype,
        "主题标签": topic,
        "能力标签": unique_join(
            [
                "语境理解",
                "主旨提炼" if has_any(subtype, ("主旨", "意图", "标题", "下文")) else "选项排除",
                "语篇衔接" if "排序" in subtype else "关键词定位",
                "限时复盘",
            ],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": secondary,
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def classify_judgment(stem: str, options: str, images: list[str]) -> dict[str, str]:
    graphic_prompt = has_any(
        stem,
        (
            "图形",
            "问号处",
            "多面体",
            "展开图",
            "折叠",
            "截面",
            "切割",
            "拼合",
            "三视图",
            "黑白块",
            "九宫格",
        ),
    )
    has_graphic = bool(images) and (graphic_prompt or len(clean(stem)) < 120)
    spatial_terms = ("展开图", "折叠", "截面", "切割", "多面体", "拼合", "三视图")
    definition = has_any(stem, ("是指", "指的是", "称为", "根据上述定义", "上述定义", "符合定义"))
    argument_method = has_any(
        stem,
        ("论证方式", "推理方式", "论证结构", "推理结构", "最为相似", "逻辑最为相似", "问答方式最相似", "幽默方式最相似"),
    )
    analogy = (
        not has_graphic
        and not definition
        and not argument_method
        and (
            ("对于" in stem and "相当于" in stem)
            or has_any(stem, ("关系最为相似", "关系最相似", "逻辑关系相同", "关系最为相近"))
            or (
                len(clean(stem)) <= 80
                and len(re.findall(r"[：:]", stem)) == 1
                and not has_any(stem, ("下列", "以下", "根据", "因为", "因此"))
            )
        )
    )
    strengthen = has_any(
        stem,
        (
            "最能加强",
            "最能支持",
            "最能削弱",
            "最能质疑",
            "最能反驳",
            "能支持",
            "不能支持",
            "支持研究",
            "支持观点",
            "支持结论",
            "削弱上述",
            "质疑上述",
            "反驳上述",
        ),
    )
    premise = has_any(stem, ("前提", "假设", "必须补充", "需要假设", "必须基于"))
    inference = has_any(stem, ("由此可以推出", "可以推出", "不能推出", "由此可知", "必然为真", "可能为真"))
    formal = has_any(stem, ("如果", "只有", "除非", "当且仅当", "要么", "矛盾", "真假", "并非", "所有", "有的"))
    explanation = has_any(stem, ("解释上述", "最能解释", "原因在于", "现象的原因是"))
    if has_graphic:
        subtype = "空间重构与截面" if has_any(stem, spatial_terms) else "图形规律推理"
        topic = "空间关系" if "空间" in subtype else "图形规律"
        main_bucket = "图形与空间关系错误"
        secondary_bucket = "比较、分类与方向错误"
        main = "图形元素、数量位置变化或空间关系识别错误"
        secondary = "旋转翻转、黑白运算、对称曲直或展开折叠方向混淆"
        action = "按“元素数量—位置变化—对称/曲直—黑白运算—空间折叠”固定顺序观察，空间题先画展开图。"
        priority = "P0"
        reason = "图形与空间推理已明确为你的弱项，需要单独建立最短观察清单"
    elif analogy:
        subtype = "类比推理"
        topic = "概念关系"
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "比较、分类与方向错误"
        main = "词项之间的种属、因果、功能或对应关系识别错误"
        secondary = "关系方向、层级或词性不一致"
        action = "先造一个能同时套入题干两项的短句，再按同一句法检查选项；注意关系方向和层级。"
        priority = "P1"
        reason = "类比题规则清晰，适合提高判断推理速度"
    elif definition:
        subtype = "定义判断"
        topic = general_theme(stem)
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "审题与关键词遗漏"
        main = "定义的构成要件、主体或结果条件拆分不完整"
        secondary = "设问中的“属于/不属于/涉及”方向看反"
        action = "把定义拆成“主体—行为—对象—条件—结果”五个要件，逐项打勾；先看设问方向再看选项。"
        priority = "P1"
        reason = "定义判断适合用固定要件法稳定提分"
    elif strengthen:
        subtype = "加强削弱"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "审题与关键词遗漏"
        main = "论点、论据和结论之间的缺口定位不准"
        secondary = "加强/削弱方向、论证主体或力度比较错误"
        action = "先用一句话写论点，再找论据到论点之间的断点；优先判断是否切断因果、补充反例或排除他因。"
        priority = "P1"
        reason = "加强削弱是判断推理高分值主干，需稳定论点论据拆解"
    elif premise:
        subtype = "前提假设"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "概念/定义辨析错误"
        main = "结论成立所需必要条件的缺口识别错误"
        secondary = "把充分条件、必要条件或重复论据当成前提"
        action = "采用否定代入法：假设选项不成立，看结论是否明显被削弱；能击穿结论的才是必要前提。"
        priority = "P1"
        reason = "前提题可用固定代入法验证"
    elif inference:
        subtype = "结论推断"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "审题与关键词遗漏"
        main = "从题干证据到选项结论的推理跨度控制不准"
        secondary = "把“可能”误作“必然”，或忽略“不能推出”"
        action = "给每个选项标注“必然/可能/无法判断”，只接受题干信息严格支持的结论。"
        priority = "P1"
        reason = "结论推断需要逐项查证据边界"
    elif formal:
        subtype = "形式逻辑与条件推理"
        topic = "条件关系"
        main_bucket = "概念/定义辨析错误"
        secondary_bucket = "逻辑证据链或逐项验证不足"
        main = "充分必要、且或非、全称特称的符号关系转换错误"
        secondary = "逆命题、否命题与逆否命题混淆"
        action = "把条件句符号化，优先写逆否命题；真假话题先找矛盾关系和推出链。"
        priority = "P1"
        reason = "形式逻辑规则稳定，是判断推理可模板化部分"
    elif explanation:
        subtype = "现象解释"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "比较、分类与方向错误"
        main = "矛盾现象和解释方向的匹配不准"
        secondary = "解释项只重复现象或引入新矛盾"
        action = "先写“为什么看起来矛盾”，再检查选项能否同时解释双方事实。"
        priority = "P1"
        reason = "解释题可用双向现象匹配法"
    elif argument_method:
        subtype = "论证方式比较"
        topic = "论证结构"
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "比较、分类与方向错误"
        main = "题干与选项的论证结构对应错误"
        secondary = "只看内容相似，忽略推理形式"
        action = "把题干抽象成字母化推理结构，再逐一匹配选项；内容和主题相似不构成理由。"
        priority = "P1"
        reason = "论证结构题可通过抽象形式稳定处理"
    else:
        subtype = "分析推理综合"
        topic = general_theme(stem)
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "比较、分类与方向错误"
        main = "多条件之间的排序、分组或对应关系整理不完整"
        secondary = "遗漏限制条件或反向约束"
        action = "先列表或画关系图，区分确定条件和可能条件，再从确定信息最多的对象开始推理。"
        priority = "P1"
        reason = "分析推理需要固定草稿结构，避免条件散落"

    return {
        "题型": "判断推理",
        "子题型": subtype,
        "主题标签": topic,
        "能力标签": unique_join(
            [
                "图形观察" if has_graphic else "条件提取",
                "空间想象" if "空间" in subtype else "证据链校验",
                "选项排除",
                "限时草稿",
            ],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": secondary,
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def classify_data(stem: str, options: str, material: str, images: list[str]) -> dict[str, str]:
    context = f"{material} {stem}"
    graphic_terms = ("折线图", "饼状图", "柱状图", "柱形图", "统计图", "图中", "图表", "曲线图", "下图", "上表", "表中")
    multi = is_multi_statement(stem, options)
    forecast = has_any(stem, ("若保持", "若按", "假设", "预计", "到哪一年", "将达到", "首次超过", "增速不变", "增量不变"))
    ranking = has_any(stem, ("排序", "排名", "最高", "最低", "最大", "最小", "最多", "最少", "最快", "最慢", "最低的是"))
    judge = has_any(stem, ("能够从", "能从", "可以推出", "推出的是", "不能从", "无法推出", "不正确的是", "错误的是", "正确的是", "表述正确的是"))
    growth = has_any(stem, ("同比", "环比", "增速", "增长率", "增幅", "增量", "下降", "百分点", "变化量", "翻番"))
    ratio = has_any(stem, ("比重", "占比", "倍", "平均", "每家", "每件", "每人", "每户", "单位面积", "人均", "均值"))
    range_query = has_any(stem, ("哪个范围", "在下列哪个范围内", "约在", "下列哪个"))
    has_graph = bool(images) and has_any(context, graphic_terms) or has_any(stem, ("下图", "图中", "折线图", "饼状图"))

    if has_graph:
        if "饼" in stem or "占比关系" in stem:
            subtype = "图表识别：饼图与结构"
        elif "折线" in stem or "变化趋势" in stem:
            subtype = "图表识别：折线与趋势"
        else:
            subtype = "图表识别：综合图表"
        main_bucket = "图形与空间关系错误"
        secondary_bucket = "比较、分类与方向错误"
        main = "图表、图例、坐标轴或数据系列对应错误"
        secondary = "时间口径、单位或占比方向复核不足"
        action = "先读标题、单位、图例和时间轴，再按最大/最小、正负、转折点逐项排除。"
        priority = "P1"
        reason = "图形对应是资料分析中相对容易通过固定读图流程修补的失分点"
    elif multi:
        subtype = "多陈述综合核验"
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "审题与关键词遗漏"
        main = "多陈述未逐项核验"
        secondary = "把“材料提过”误当成“能够推出”"
        action = "每个陈述单独写“成立/不成立/无法判断”，禁止在脑中合并判断。"
        priority = "P1"
        reason = "多陈述题验证链长，适合建立逐项打勾流程"
    elif forecast:
        subtype = "条件预测与跨期外推"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "概念/定义辨析错误"
        main = "条件假设或外推模型选择错误"
        secondary = "增量不变、增速不变与比例不变混淆"
        action = "先圈出题设保持的是增量、增速还是比例，再完整写出外推式。"
        priority = "P1"
        reason = "外推题易把条件偷换，需集中校准"
    elif ranking:
        subtype = "排序、极值与趋势比较"
        main_bucket = "比较、分类与方向错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "比较对象、方向、单位或负增长处理错误"
        secondary = "只看现期量而忽略基期、增速或分母"
        action = "统一指标和时间后列表比较；涉及增速时先判断正负，再比较离基期远近。"
        priority = "P1"
        reason = "比较方向和数据口径是资料分析高频失分点"
    elif judge:
        subtype = "资料推出与表述判断"
        main_bucket = "逻辑证据链或逐项验证不足"
        secondary_bucket = "审题与关键词遗漏"
        main = "证据链不完整或反向验证不足"
        secondary = "漏看“不能/错误/无法推出”等限定词"
        action = "先圈设问方向，再对每个选项回材料定位；无法由材料唯一推出的选项不选。"
        priority = "P2"
        reason = "你的资料分析基础较强，以维持逐项核验和限时速度为主"
    elif growth and ratio:
        subtype = "复合计算：增长与占比/平均"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "增长公式与占比、倍数或平均数关系混用"
        secondary = "基期、总量口径或百分点与百分比混淆"
        action = "列式前写清分子、分母、现期、基期，再标注需要增长修正的每一项。"
        priority = "P1"
        reason = "复合计算链最长，需要固定列式顺序"
    elif growth:
        subtype = "增长率、增量与变化量"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "增长公式或基期还原错误"
        secondary = "同比、环比、累计与当期口径混淆"
        action = "先判断求增长率、增长量还是基期量，再套对应公式；百分数相减写“百分点”。"
        priority = "P2"
        reason = "资料分析基础较强，增长公式以速度训练为主"
    elif ratio:
        subtype = "占比、倍数与平均数"
        main_bucket = "公式或模型选择错误"
        secondary_bucket = "计算、数量级或单位错误"
        main = "分子、分母、总体口径或倍数方向错误"
        secondary = "平均数关系、单位量或估算精度错误"
        action = "先写出“谁除以谁”，再用首数或量级估算；最后检查选项单位与数量级。"
        priority = "P2"
        reason = "基础公式已具备，重点控制顺序和精度"
    elif range_query:
        subtype = "范围估算"
        main_bucket = "计算、数量级或单位错误"
        secondary_bucket = "公式或模型选择错误"
        main = "估算区间或容差控制错误"
        secondary = "取整方式、数量级或单位换算错误"
        action = "先做量级和首数估算，再判断结果落在哪个区间，避免精确计算拖慢速度。"
        priority = "P2"
        reason = "你的资料分析强项，保持估算准确率即可"
    else:
        subtype = "基础量推算与直接计算"
        main_bucket = "计算、数量级或单位错误"
        secondary_bucket = "审题与关键词遗漏"
        main = "数据定位、列式或基础运算错误"
        secondary = "单位换算、时间口径或题干限定词遗漏"
        action = "先定位数据并用一行式子完成计算；做完立刻检查单位、时间和量级。"
        priority = "P2"
        reason = "属于资料分析基础操作，以维持现有高正确率为目标"

    topic = tags_from_rules(context, [
        ("宏观经济与金融", ("GDP", "金融", "贷款", "货币", "财政", "税收", "消费", "投资", "经济运行")),
        ("工业产业与能源", ("工业", "制造", "能源", "电力", "产量", "汽车", "电子", "机器人")),
        ("贸易开放", ("进出口", "出口", "进口", "外贸", "贸易", "外商")),
        ("人口就业与民生", ("人口", "就业", "居民", "工资", "养老", "医疗", "收入")),
        ("交通物流", ("铁路", "公路", "航空", "快递", "物流", "客运", "货运", "交通")),
        ("消费文旅", ("旅游", "游客", "零售", "电影", "文化", "酒店", "餐饮")),
        ("科技与知识产权", ("专利", "研发", "科技", "人工智能", "数字", "互联网")),
        ("农业生态与资源", ("农业", "粮食", "生态", "环境", "湿地", "水", "能源")),
        ("公共安全与卫生", ("卫生", "疾病", "医院", "食品", "安全", "健康")),
    ])
    return {
        "题型": "资料分析",
        "子题型": subtype,
        "主题标签": unique_join(topic[:2], 2) or "综合统计资料",
        "能力标签": unique_join(
            [
                "材料定位",
                "图例读图" if has_graph else "公式选择",
                "估算",
                "逐项验证" if multi or judge else "比较判断",
            ],
            4,
        ),
        "主错因诊断": main,
        "次错因诊断": secondary,
        "错因大类": main_bucket,
        "次错因大类": secondary_bucket,
        "复习优先级": priority,
        "优先级依据": reason,
        "训练动作": action,
    }


def load_raw() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    records: list[dict[str, Any]] = []
    validation: dict[str, Any] = {}
    all_pages: dict[str, Any] = {}

    for module in MODULES:
        path = RAW_DIR / f"{module}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        questions: list[dict[str, Any]] = []
        for page in data["pages"]:
            page_no = int(page["active"])
            for q in page["questions"]:
                q = dict(q)
                q["所在页"] = page_no
                q["模块"] = module
                questions.append(q)

        nums = [int(q["number"]) for q in questions]
        expected = list(range(1, int(data["total"]) + 1))
        duplicates = len(nums) - len(set(nums))
        missing = sorted(set(expected) - set(nums))
        extra = sorted(set(nums) - set(expected))
        active_pages = [int(p["active"]) for p in data["pages"]]
        problems: list[str] = []
        if len(questions) != int(data["total"]):
            problems.append(f"题目数 {len(questions)} 不等于 total {data['total']}")
        if duplicates:
            problems.append(f"重复题号 {duplicates}")
        if missing:
            problems.append(f"缺失题号 {missing[:20]}")
        if extra:
            problems.append(f"越界题号 {extra[:20]}")
        if active_pages != list(range(1, int(data["pageCount"]) + 1)):
            problems.append("分页序列不连续")
        if problems:
            raise AssertionError(f"{module} 原始数据校验失败: {'；'.join(problems)}")

        module_records: list[dict[str, Any]] = []
        current_material_hash = ""
        group_serial = 0
        for q in sorted(questions, key=lambda x: int(x["number"])):
            stem = clean(q.get("stem"))
            opts = option_text(q)
            material = clean(q.get("material"))
            images = all_question_images(q)
            if material:
                material_hash = hashlib.sha1(material.encode("utf-8")).hexdigest()
                if material_hash != current_material_hash:
                    group_serial += 1
                    current_material_hash = material_hash
                material_group = f"{MODULE_ABBR[module]}-M{group_serial:04d}"
            else:
                group_serial += 1
                current_material_hash = ""
                material_group = f"{MODULE_ABBR[module]}-S{int(q['number']):04d}"

            if module == "政治理论":
                classification = classify_politics(stem, opts)
            elif module == "常识判断":
                classification = classify_common(stem, opts)
            elif module == "数量关系":
                classification = classify_quantity(stem, opts, images)
            elif module == "言语理解与表达":
                classification = classify_verbal(stem, opts)
            elif module == "判断推理":
                classification = classify_judgment(stem, opts, images)
            elif module == "资料分析":
                classification = classify_data(stem, opts, material, images)
            else:
                raise AssertionError(module)

            record: dict[str, Any] = {
                "题目标识": f"{MODULE_ABBR[module]}{int(q['number']):04d}",
                "模块": module,
                "模块题号": int(q["number"]),
                "所在页": int(q["所在页"]),
                "题型": classification["题型"],
                "子题型": classification["子题型"],
                "主题标签": classification["主题标签"],
                "能力标签": classification["能力标签"],
                "主错因诊断": classification["主错因诊断"],
                "次错因诊断": classification["次错因诊断"],
                "错因大类": classification["错因大类"],
                "次错因大类": classification["次错因大类"],
                "复习优先级": classification["复习优先级"],
                "优先级依据": classification["优先级依据"],
                "训练动作": classification["训练动作"],
                "题干": stem,
                "选项": opts,
                "材料": material,
                "材料组": material_group,
                "是否含材料": bool(material),
                "是否多陈述": is_multi_statement(stem, opts),
                "资源URL": unique_join(images, None),
                "本地资源路径": "",
                "本地资源数": len(images),
                "估分权重": POINT_PER_QUESTION,
                "原始类型": clean(q.get("type")),
                "诊断边界": (
                    "粉笔错题列表未提供个人原选项、正确答案、解析和单题耗时；"
                    "本行按题干结构与用户既往模块表现生成诊断假设，须用原答案、重做结果和实际用时验证。"
                ),
            }
            record["复杂度代理"] = complexity_proxy(record)
            records.append(record)
            module_records.append(record)

        validation[module] = {
            "pages": len(data["pages"]),
            "total": int(data["total"]),
            "questions": len(questions),
            "duplicates": duplicates,
            "missing": missing,
            "assets": sum(record["本地资源数"] for record in module_records),
            "nonempty_materials": sum(bool(record["材料"]) for record in module_records),
            "material_groups": len({record["材料组"] for record in module_records}),
        }
        all_pages[module] = data

    records.sort(key=lambda r: (MODULE_ORDER[r["模块"]], int(r["模块题号"])))
    return records, {"modules": validation, "all_pages": all_pages}


def assign_local_assets(records: list[dict[str, Any]]) -> dict[str, Any]:
    manifest_path = ROOT / "fenbi_all_asset_manifest.json"
    if not manifest_path.exists():
        return {"available": False, "referenced": sum(r["本地资源数"] for r in records)}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mapping = {item["url"]: item.get("local_path") for item in manifest if item.get("local_path")}
    for record in records:
        urls = [u for u in record["资源URL"].split("；") if u]
        paths = [mapping.get(url) for url in urls]
        record["本地资源路径"] = unique_join([p for p in paths if p], None)
    failed = [item for item in manifest if not item.get("local_path")]
    return {
        "available": True,
        "manifest_entries": len(manifest),
        "successful": len(manifest) - len(failed),
        "failed": len(failed),
    }


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def make_summaries(records: list[dict[str, Any]], validation: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    module_rows: list[dict[str, Any]] = []
    for module in MODULES:
        subset = [r for r in records if r["模块"] == module]
        v = validation["modules"][module]
        module_rows.append({
            "模块": module,
            "题量": len(subset),
            "占全部错题比例": round(len(subset) / len(records), 6),
            "0.8分口径错题库估值": round(len(subset) * POINT_PER_QUESTION, 1),
            "P0题量": sum(r["复习优先级"] == "P0" for r in subset),
            "P1题量": sum(r["复习优先级"] == "P1" for r in subset),
            "P2题量": sum(r["复习优先级"] == "P2" for r in subset),
            "含图题量": sum(r["本地资源数"] > 0 for r in subset),
            "多陈述题量": sum(bool(r["是否多陈述"]) for r in subset),
            "含材料题量": sum(bool(r["材料"]) for r in subset),
            "材料组数": v["material_groups"],
            "页数": v["pages"],
            "校验": "通过",
        })

    type_counts: Counter[tuple[str, str]] = Counter((r["模块"], r["子题型"]) for r in records)
    type_rows = [
        {
            "模块": module,
            "子题型": subtype,
            "题量": count,
            "模块内占比": round(count / validation["modules"][module]["questions"], 6),
            "0.8分口径估值": round(count * POINT_PER_QUESTION, 1),
            "P0题量": sum(
                r["复习优先级"] == "P0"
                for r in records
                if r["模块"] == module and r["子题型"] == subtype
            ),
        }
        for (module, subtype), count in type_counts.items()
    ]
    type_rows.sort(key=lambda x: (MODULE_ORDER[x["模块"]], -x["题量"], x["子题型"]))

    cause_counts: Counter[tuple[str, str]] = Counter((r["模块"], r["错因大类"]) for r in records)
    cause_rows = [
        {
            "模块": module,
            "错因大类": cause,
            "题量": count,
            "模块内占比": round(count / validation["modules"][module]["questions"], 6),
            "0.8分口径估值": round(count * POINT_PER_QUESTION, 1),
        }
        for (module, cause), count in cause_counts.items()
    ]
    cause_rows.sort(key=lambda x: (MODULE_ORDER[x["模块"]], -x["题量"], x["错因大类"]))

    topic_counts: Counter[tuple[str, str]] = Counter()
    for record in records:
        for topic in record["主题标签"].split("；"):
            if topic:
                topic_counts[(record["模块"], topic)] += 1
    topic_rows = [
        {
            "模块": module,
            "主题标签": topic,
            "题量": count,
            "模块内占比": round(count / validation["modules"][module]["questions"], 6),
            "0.8分口径估值": round(count * POINT_PER_QUESTION, 1),
        }
        for (module, topic), count in topic_counts.items()
    ]
    topic_rows.sort(key=lambda x: (MODULE_ORDER[x["模块"]], -x["题量"], x["主题标签"]))

    group_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        group_map[record["材料组"]].append(record)
    group_rows: list[dict[str, Any]] = []
    for group_id, subset in group_map.items():
        subset.sort(key=lambda r: int(r["模块题号"]))
        first, last = subset[0], subset[-1]
        group_rows.append({
            "材料组": group_id,
            "模块": first["模块"],
            "起始题号": first["模块题号"],
            "结束题号": last["模块题号"],
            "题目数": len(subset),
            "主题标签": unique_join([topic for r in subset for topic in r["主题标签"].split("；")], 3),
            "材料长度": len(first["材料"]),
            "是否含材料": bool(first["材料"]),
        })
    group_rows.sort(key=lambda x: (MODULE_ORDER[x["模块"]], x["起始题号"]))

    priority_order = {"P0": 0, "P1": 1, "P2": 2}
    complexity_order = {"高": 0, "中": 1, "低": 2}
    focus = [r for r in records if r["复习优先级"] in ("P0", "P1")]
    focus.sort(
        key=lambda r: (
            priority_order[r["复习优先级"]],
            STUDY_ORDER[r["模块"]],
            complexity_order[r["复杂度代理"]],
            int(r["模块题号"]),
        )
    )

    return {
        "module_rows": module_rows,
        "type_rows": type_rows,
        "cause_rows": cause_rows,
        "topic_rows": topic_rows,
        "group_rows": group_rows,
        "focus_rows": focus,
    }


def pct(count: int, total: int) -> str:
    return f"{count / total * 100:.1f}%"


def top_rows(rows: list[dict[str, Any]], module: str, field: str, limit: int = 5) -> list[dict[str, Any]]:
    subset = [r for r in rows if r["模块"] == module]
    return sorted(subset, key=lambda r: (-r["题量"], r[field]))[:limit]


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def build_report(
    records: list[dict[str, Any]],
    summaries: dict[str, list[dict[str, Any]]],
    validation: dict[str, Any],
    asset_status: dict[str, Any],
) -> str:
    total = len(records)
    p0 = sum(r["复习优先级"] == "P0" for r in records)
    p1 = sum(r["复习优先级"] == "P1" for r in records)
    p2 = sum(r["复习优先级"] == "P2" for r in records)
    module_table = markdown_table(
        ["模块", "题量", "占比", "0.8分估值", "P0", "P1", "P2", "含图/公式", "多陈述"],
        [
            [
                row["模块"],
                row["题量"],
                pct(row["题量"], total),
                f"{row['0.8分口径错题库估值']:.1f}",
                row["P0题量"],
                row["P1题量"],
                row["P2题量"],
                row["含图题量"],
                row["多陈述题量"],
            ]
            for row in summaries["module_rows"]
        ],
    )

    module_sections: list[str] = []
    for module in MODULES:
        subset = [r for r in records if r["模块"] == module]
        module_types = top_rows(summaries["type_rows"], module, "子题型", 5)
        module_causes = top_rows(summaries["cause_rows"], module, "错因大类", 5)
        module_topics = top_rows(summaries["topic_rows"], module, "主题标签", 4)
        p0_count = sum(r["复习优先级"] == "P0" for r in subset)
        p1_count = sum(r["复习优先级"] == "P1" for r in subset)
        section = [
            f"### {module}",
            "",
            f"共 {len(subset)} 题，P0 {p0_count} 题、P1 {p1_count} 题。"
            "下表的题型和错因均来自逐题结构规则，答题个人原因仍需用原选项和重做验证。",
            "",
            "**主要题型**",
            "",
            markdown_table(
                ["子题型", "题量", "模块内占比"],
                [[r["子题型"], r["题量"], pct(r["题量"], len(subset))] for r in module_types],
            ),
            "",
            "**主要错因假设**",
            "",
            markdown_table(
                ["错因大类", "题量", "模块内占比"],
                [[r["错因大类"], r["题量"], pct(r["题量"], len(subset))] for r in module_causes],
            ),
            "",
        ]
        if module_topics:
            section.extend([
                "**高频主题**：" + "；".join(f"{r['主题标签']} {r['题量']}题" for r in module_topics),
                "",
            ])
        actions = []
        for r in module_types[:3]:
            example = next(x for x in subset if x["子题型"] == r["子题型"])
            actions.append(f"- **{r['子题型']}（{r['题量']}题）**：{example['训练动作']}")
        section.extend(["**训练落点**", "", *actions, ""])
        module_sections.append("\n".join(section))

    highest_modules = sorted(summaries["module_rows"], key=lambda r: -r["题量"])
    weakest_priority = sorted(
        summaries["module_rows"],
        key=lambda r: (STUDY_ORDER[r["模块"]], -r["P0题量"], -r["题量"]),
    )
    high_focus = summaries["focus_rows"][:20]
    focus_table = markdown_table(
        ["题目标识", "模块", "子题型", "优先级", "主错因假设"],
        [[r["题目标识"], r["模块"], r["子题型"], r["复习优先级"], r["主错因诊断"]] for r in high_focus],
    )

    asset_text = (
        f"已本地化 {asset_status.get('successful', 0)}/{asset_status.get('manifest_entries', 0)} "
        f"个唯一资源，失败 {asset_status.get('failed', 0)} 个。"
        if asset_status.get("available")
        else "资源清单尚未生成，逐题分析保留了远程资源 URL。"
    )

    return f"""# 2027 安徽省考行测六模块错题总报告

分析日期：{date.today().isoformat()}

## 结论

本次共纳入 **{total} 题**：政治理论 252、常识判断 205、数量关系 373、言语理解与表达 922、判断推理 1402、资料分析 905。按每题 0.8 分折算，整份错题库对应 **{total * POINT_PER_QUESTION:.1f} 分**；这不是你在某一张卷上的实际失分。

结合你的既往表现，最值得先处理的是 **{weakest_priority[0]['模块']}、{weakest_priority[1]['模块']}、{weakest_priority[2]['模块']}** 三个模块的 P0 题。全库共 **P0 {p0} 题、P1 {p1} 题、P2 {p2} 题**。P0 数量较大，不建议逐题重刷；应按子题型成组训练，再做整卷验证。

错题存量最多的是 **{highest_modules[0]['模块']} {highest_modules[0]['题量']} 题**，其次是 **{highest_modules[1]['模块']} {highest_modules[1]['题量']} 题**。存量同时受历史练习量、自动移除规则和个人优先练习模块影响，不能直接当成该模块的真实错误率。

## 全模块汇总

{module_table}

## 跨模块复习顺序

1. **数量关系：先做几何、排列组合和概率。** 这些题型模型稳定，且你既往“数量没时间做”已经说明考试时间分配会直接吃掉可拿分题目。训练时只练 90 秒内可列式或展开图的题，其余标记跳过。
2. **判断推理：先做图形、空间和条件推理。** 图形与空间已明确是你的弱项；条件推理可以用符号化和逆否命题形成稳定流程。
3. **政治理论：按最新政策原文和多陈述核验成组处理。** 政治是你的低分区，但不要用大段泛读代替原文对照；重点练“主体、范围、程度、关键词”。
4. **常识判断：法律优先。** 法律条文和案例应用范围相对稳定；历史、科技、地理只需按高频主题查漏，不追求全覆盖。
5. **言语理解：重点校准主旨、意图、细节和下文推断。** 这与你容易选“最全面选项”的自述吻合；逻辑填空以限时正确率为主。
6. **资料分析：守住强项。** 优先训练图表对应、多陈述逐项核验和复合列式，目标是提高速度，避免在后程挤压数量时间。

## 模块明细

{chr(10).join(module_sections)}

## 首批 P0 清单

下表展示排序最靠前的 20 题。完整 4,059 题及全部优先级、错因和训练动作见 `fenbi_4059_逐题分析.xlsx/csv`。

{focus_table}

## 数据质量与口径

- 六个模块均从粉笔“我的错题”逐页读取，分页按“当前页码 + 本页预期题号”双重校验，题号连续、无重复、无缺失。
- 本次现场读取政治理论为 **252 题**；先前报告树快照曾显示 251 题，因此总题数由 4,058 变为 **4,059**。以本次逐页实际读到的 252 题为准。
- 仅资料分析含成段材料 492 题；判断推理有 30 题带材料；其余模块题干保持原页面文本和图片。
- {asset_text}
- 错题页面没有暴露你的原选项、正确答案、解析、单题耗时和重做结果。因此“主/次错因”是可执行的诊断假设，已统一归入 10 类，但不能证明你当时一定因该原因做错。
- 真正校准个人错因时，请在逐题表中补充“个人原选项、正确答案、作答耗时、是否二选一、重做结果”。优先补 P0 和 P1，不必一次补齐全部 4,059 题。

## 104 天计划中的使用方式

- **每日 40—60 分钟**：按一个子题型做 10—15 题，严格执行表中训练动作；错两题以上才进入次日复做。
- **每周一次专题**：从 P0 清单抽取“数量固定模型 + 判断弱项 + 政治原文判项 + 常识法律”各一小节。
- **每两周一次校准**：整卷计时后，用逐题表记录实际用时和个人原选项，重算真实主错因。
- **冲刺期**：P2 冷门常识和超复杂运算不扩量；P0/P1 只做错题复现和限时套题。
"""


def build_handoff(
    records: list[dict[str, Any]],
    summaries: dict[str, list[dict[str, Any]]],
    validation: dict[str, Any],
    asset_status: dict[str, Any],
) -> str:
    total = len(records)
    module_rows = markdown_table(
        ["模块", "页数", "题量", "P0", "P1", "P2", "含图/公式", "材料题"],
        [
            [
                row["模块"],
                row["页数"],
                row["题量"],
                row["P0题量"],
                row["P1题量"],
                row["P2题量"],
                row["含图题量"],
                row["含材料题量"],
            ]
            for row in summaries["module_rows"]
        ],
    )
    return f"""# 六模块 4059 题错题分析交接

## 当前状态

- 已完整读取并校验粉笔“我的错题”六个模块：政治理论、常识判断、数量关系、言语理解与表达、判断推理、资料分析。
- 共 **{total} 题**；逐题均包含题型、子题型、主题、能力、主/次错因假设、统一错因大类、复习优先级、复杂度、训练动作和诊断边界。
- 唯一图片、公式和示意图资源共 **{asset_status.get('manifest_entries', 0)} 个**，成功本地化 **{asset_status.get('successful', 0)} 个**，失败 **{asset_status.get('failed', 0)} 个**。
- 统一错因为 10 类；每题 0.8 分口径。P0 共 {sum(r['复习优先级'] == 'P0' for r in records)} 题，P1 共 {sum(r['复习优先级'] == 'P1' for r in records)} 题，P2 共 {sum(r['复习优先级'] == 'P2' for r in records)} 题。

{module_rows}

## 先看哪些文件

| 文件 | 用途 |
|---|---|
| `fenbi_4059_错题总表.xlsx` | 主交付，含总览、题型汇总、错因汇总、逐题总表、P0清单和校验说明 |
| `fenbi_4059_六模块错题总报告.md` | 面向阅读的考情与复习顺序报告 |
| `fenbi_all_4059_逐题分析.csv` | Excel/表格工具二次筛选 |
| `fenbi_all_4059_逐题分析.json` | 程序读取与后续更新 |
| `fenbi_4059_模块汇总.csv` | 六模块题量、估值与优先级 |
| `fenbi_4059_题型汇总.csv` | 每模块子题型分布 |
| `fenbi_4059_错因汇总.csv` | 10 类统一错因的模块分布 |
| `fenbi_4059_主题汇总.csv` | 高频政策、常识与资料主题 |
| `fenbi_4059_重点清单.csv` | P0/P1 共 {len(summaries['focus_rows'])} 题，按优先级排序 |
| `fenbi_error_pages_all_complete.json` | 带页码、原始结构和本地资源路径的完整数据 |
| `fenbi_all_asset_manifest.json` | 1,247 个资源 URL、本地路径、大小与下载状态 |
| `fenbi_all_assets/` | 全部本地图片、公式和示意图 |

## 关键口径

1. **题量变化**：本次现场逐页读取政治理论 252 题。先前报告树快照曾显示 251 题，因此总题数由 4,058 变为 **4,059**；以本次实际读取结果为准。
2. **连续性与重复**：六个模块的分页均按“当前页码 + 本页预期题号”双条件等待；题号从 1 到各模块 total 连续，无重复、无缺失。
3. **材料口径**：资料分析 492 题含成段材料，判断推理 30 题含材料。其他模块主要把事例直接写入题干。
4. **优先级口径**：
   - P0：数量几何/排列组合/概率、判断图形空间、政治多陈述与最新政策、常识法律等。
   - P1：数量其他固定模型、判断主干、言语主旨意图、资料高验证成本题等。
   - P2：冷门常识、综合慢题和基础维持型资料计算。
5. **错因口径**：统分为知识空缺或政策原文不熟、概念/定义辨析错误、审题与关键词遗漏、公式或模型选择错误、计算错误、图形空间错误、逻辑证据链不足、比较分类方向错误、时间管理、操作失误 10 类。

## 已知限制

粉笔错题列表没有暴露个人原选项、正确答案、解析、单题耗时、是否二选一和重做结果。因此：

1. 当前“主错因”是可执行的诊断假设，不是已证实的个人错因。
2. 题量分布不能直接当作各模块真实错误率；历史练习量、自动移除和专项练习习惯都会影响存量。
3. 0.8 分口径只表示错题库的加权估值，不是某张试卷的实际得分。
4. 要确认“会但慢、二选一错、知识空缺、粗心计算”等真实差异，需要补充作答记录。

## 下一步

1. 在 `fenbi_4059_错题总表.xlsx` 的“逐题总表”中增加或关联个人字段：`个人原选项`、`正确答案`、`作答耗时`、`是否二选一`、`重做结果`。
2. 先补 P0 和 P1，不必一次补齐 4,059 题；每补完一模块，重算真实错因。
3. 数量关系优先验证“时间不足”假设：整卷计时后统计第 40—45 题是否根本没看到、看到但来不及、列式错还是计算错。
4. 政治理论把多陈述题逐项拆分；资料分析沿用逐项核验；判断推理先建立图形空间固定清单。
5. 与 104 天计划联动：P0 进入专题周，P1 进入每日限时，P2 在冲刺期停止扩量。

## 复现

```powershell
python build_fenbi_all_analysis.py
python download_fenbi_all_assets.py
$env:SKIP_PREVIEWS = "1"
& "C:\\Users\\Administrator\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\node\\bin\\node.exe" ".\\build_fenbi_workbook.mjs"
```

`verify_fenbi_workbook.mjs` 用于重新导入导出的 XLSX，检查工作表范围、关键区间与公式错误，并渲染 P0 清单和说明页。

## 旧版说明

旧版 `HANDOFF_资料分析905题.md` 与 `fenbi_error_pages_complete.json` 是本轮之前的资料分析单模块产物。旧原始 JSON 的中文编码存在损坏，且现场数据后来新增了政治理论 1 题；六模块分析请统一使用本文件列出的 `fenbi_*4059*` 与 `fenbi_all_*` 文件。
"""


def main() -> None:
    records, loaded = load_raw()
    asset_status = assign_local_assets(records)
    validation = loaded["modules"]

    # Canonical raw file keeps page structure and adds classified records under
    # each page for traceability.
    classified_by_key = {(r["模块"], r["模块题号"]): r for r in records}
    canonical_pages: dict[str, Any] = {}
    for module in MODULES:
        raw = loaded["all_pages"][module]
        pages_out = []
        for page in raw["pages"]:
            page_out = {
                "active": page["active"],
                "questions": [
                    classified_by_key[(module, int(q["number"]))]
                    for q in page["questions"]
                ],
            }
            pages_out.append(page_out)
        canonical_pages[module] = {
            "source": raw["source"],
            "module": module,
            "total": raw["total"],
            "pageCount": raw["pageCount"],
            "pages": pages_out,
        }

    summaries = make_summaries(records, loaded)

    write_json(ROOT / "fenbi_all_4059_逐题分析.json", records)
    write_csv(ROOT / "fenbi_all_4059_逐题分析.csv", records)
    write_json(
        ROOT / "fenbi_error_pages_all_complete.json",
        {"source": "粉笔我的错题", "validation": validation, "modules": canonical_pages, "asset_status": asset_status},
    )
    write_csv(ROOT / "fenbi_4059_模块汇总.csv", summaries["module_rows"])
    write_csv(ROOT / "fenbi_4059_题型汇总.csv", summaries["type_rows"])
    write_csv(ROOT / "fenbi_4059_错因汇总.csv", summaries["cause_rows"])
    write_csv(ROOT / "fenbi_4059_主题汇总.csv", summaries["topic_rows"])
    write_csv(ROOT / "fenbi_4059_材料组汇总.csv", summaries["group_rows"])
    write_csv(ROOT / "fenbi_4059_重点清单.csv", summaries["focus_rows"])

    report = build_report(records, summaries, {"modules": validation}, asset_status)
    (ROOT / "fenbi_4059_六模块错题总报告.md").write_text(report, encoding="utf-8")
    handoff = build_handoff(records, summaries, validation, asset_status)
    (ROOT / "HANDOFF_六模块4059题.md").write_text(handoff, encoding="utf-8")

    totals = {
        "modules": len(MODULES),
        "questions": len(records),
        "p0": sum(r["复习优先级"] == "P0" for r in records),
        "p1": sum(r["复习优先级"] == "P1" for r in records),
        "p2": sum(r["复习优先级"] == "P2" for r in records),
        "materials": sum(bool(r["材料"]) for r in records),
        "graph_questions": sum(r["本地资源数"] > 0 for r in records),
        "multi_statement": sum(bool(r["是否多陈述"]) for r in records),
        "asset_status": asset_status,
        "validation": validation,
    }
    write_json(ROOT / "fenbi_4059_运行结果.json", totals)
    print(json.dumps(totals, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
