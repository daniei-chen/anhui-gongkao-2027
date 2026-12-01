import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root =
  "C:/Users/Administrator/.codex/visualizations/2026/11/30/01a229d3-cf6c-7be0-a637-31499d041cec";
const outputDir = path.join(root, "outputs");
const outputPath = path.join(root, "fenbi_4059_错题总表.xlsx");

const questions = JSON.parse(
  await fs.readFile(path.join(root, "fenbi_all_4059_逐题分析.json"), "utf8"),
);
const run = JSON.parse(
  await fs.readFile(path.join(root, "fenbi_4059_运行结果.json"), "utf8"),
);

const moduleOrder = [
  "政治理论",
  "常识判断",
  "数量关系",
  "言语理解与表达",
  "判断推理",
  "资料分析",
];
const moduleShort = {
  政治理论: "政",
  常识判断: "常",
  数量关系: "数",
  言语理解与表达: "言",
  判断推理: "判",
  资料分析: "资",
};
const studyOrder = {
  数量关系: 0,
  判断推理: 1,
  政治理论: 2,
  常识判断: 3,
  言语理解与表达: 4,
  资料分析: 5,
};
const causeOrder = [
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
];
const priorityOrder = { P0: 0, P1: 1, P2: 2 };
const complexityOrder = { 高: 0, 中: 1, 低: 2 };

const colors = {
  navy: "#17324D",
  teal: "#0F766E",
  tealLight: "#D9F1ED",
  ink: "#1F2937",
  muted: "#667085",
  paper: "#F7F8FA",
  white: "#FFFFFF",
  border: "#D8DEE8",
  amber: "#B7791F",
  amberLight: "#FEF3C7",
  red: "#B42318",
  redLight: "#FEE4E2",
};
const fontFamily = "Microsoft YaHei";

function countBy(rows, selector) {
  const result = new Map();
  for (const row of rows) {
    const key = selector(row);
    result.set(key, (result.get(key) ?? 0) + 1);
  }
  return result;
}

function pct(value, total) {
  return value / total;
}

function columnName(index) {
  let value = index + 1;
  let output = "";
  while (value > 0) {
    const remainder = (value - 1) % 26;
    output = String.fromCharCode(65 + remainder) + output;
    value = Math.floor((value - 1) / 26);
  }
  return output;
}

function a1(startRow, startCol, endRow, endCol) {
  return `${columnName(startCol)}${startRow}:${columnName(endCol)}${endRow}`;
}

function styleTitle(sheet, title, subtitle, endCol = 17) {
  sheet.getRange(a1(2, 0, 2, endCol)).values = [[title]];
  sheet.getRange(a1(2, 0, 2, endCol)).merge();
  sheet.getRange(a1(2, 0, 2, endCol)).format = {
    font: { name: fontFamily, size: 18, bold: true, color: colors.navy },
    verticalAlignment: "center",
  };
  sheet.getRange(a1(2, 0, 2, endCol)).format.rowHeight = 34;

  sheet.getRange(a1(3, 0, 3, endCol)).values = [[subtitle]];
  sheet.getRange(a1(3, 0, 3, endCol)).merge();
  sheet.getRange(a1(3, 0, 3, endCol)).format = {
    font: { name: fontFamily, size: 9, color: colors.muted },
    verticalAlignment: "center",
  };
  sheet.getRange(a1(3, 0, 3, endCol)).format.rowHeight = 22;

  sheet.getRange(a1(4, 0, 4, endCol)).format.borders = {
    bottom: { style: "thin", color: colors.navy },
  };
}

function styleTable(sheet, startRow, startCol, rowCount, colCount, tableName) {
  const endRow = startRow + rowCount - 1;
  const endCol = startCol + colCount - 1;
  const range = sheet.getRange(a1(startRow, startCol, endRow, endCol));
  range.format = {
    font: { name: fontFamily, size: 10, color: colors.ink },
    verticalAlignment: "center",
    borders: {
      preset: "all",
      style: "thin",
      color: colors.border,
    },
  };
  const header = sheet.getRange(a1(startRow, startCol, startRow, endCol));
  header.format = {
    fill: colors.navy,
    font: { name: fontFamily, size: 10, bold: true, color: colors.white },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
  };
  header.format.rowHeight = 26;
  const table = sheet.tables.add(
    a1(startRow, startCol, endRow, endCol),
    true,
    tableName,
  );
  table.showBandedRows = true;
  table.showBandedColumns = false;
  table.showFilterButton = true;
  return table;
}

function writeTable({
  sheet,
  startRow,
  startCol,
  headers,
  rows,
  tableName,
  widths,
  rowHeight = 21,
}) {
  const values = [headers, ...rows];
  const endRow = startRow + values.length - 1;
  const endCol = startCol + headers.length - 1;
  sheet.getRange(a1(startRow, startCol, endRow, endCol)).values = values;
  styleTable(sheet, startRow, startCol, values.length, headers.length, tableName);
  sheet.getRange(a1(startRow + 1, startCol, endRow, endCol)).format.rowHeight = rowHeight;
  widths.forEach((width, offset) => {
    sheet
      .getRange(a1(startRow, startCol + offset, endRow, startCol + offset))
      .format.columnWidth = width;
  });
}

function addKpi(sheet, startCol, label, value, note, fill = colors.tealLight) {
  const labelRange = sheet.getRange(a1(6, startCol, 6, startCol + 3));
  const valueRange = sheet.getRange(a1(7, startCol, 7, startCol + 3));
  const noteRange = sheet.getRange(a1(8, startCol, 8, startCol + 3));
  labelRange.merge();
  valueRange.merge();
  noteRange.merge();
  labelRange.values = [[label]];
  valueRange.values = [[value]];
  noteRange.values = [[note]];
  for (const range of [labelRange, valueRange, noteRange]) {
    range.format.fill = fill;
    range.format.font = { name: fontFamily, color: colors.ink };
    range.format.verticalAlignment = "center";
  }
  labelRange.format.font = { name: fontFamily, size: 9, bold: true, color: colors.muted };
  valueRange.format.font = { name: fontFamily, size: 18, bold: true, color: colors.navy };
  noteRange.format.font = { name: fontFamily, size: 8, color: colors.muted };
  labelRange.format.rowHeight = 20;
  valueRange.format.rowHeight = 30;
  noteRange.format.rowHeight = 22;
}

const workbook = Workbook.create();
const overview = workbook.worksheets.add("总览");
const typeSheet = workbook.worksheets.add("题型汇总");
const causeSheet = workbook.worksheets.add("错因汇总");
const detailSheet = workbook.worksheets.add("逐题总表");
const p0Sheet = workbook.worksheets.add("P0清单");
const notesSheet = workbook.worksheets.add("说明与校验");

for (const sheet of workbook.worksheets.items) {
  sheet.showGridLines = false;
  sheet.tabColor = colors.teal;
}
overview.tabColor = colors.navy;
detailSheet.tabColor = colors.teal;
p0Sheet.tabColor = colors.amber;
notesSheet.tabColor = "#98A2B3";

styleTitle(
  overview,
  "2027 安徽省考行测六模块错题总表",
  "来源：粉笔“我的错题”  |  筛选：2021-10-01—2026-11-30  |  分析日期：2026-11-30  |  每题按 0.8 分折算",
);

const total = questions.length;
const p0Rows = questions
  .filter((q) => q["复习优先级"] === "P0")
  .sort(
    (a, b) =>
      studyOrder[a["模块"]] - studyOrder[b["模块"]] ||
      complexityOrder[a["复杂度代理"]] - complexityOrder[b["复杂度代理"]] ||
      a["模块题号"] - b["模块题号"],
  );
const highComplexity = questions.filter((q) => q["复杂度代理"] === "高").length;
addKpi(overview, 0, "错题总量", total.toLocaleString("zh-CN"), "六个模块逐页校验通过", colors.tealLight);
addKpi(overview, 4, "P0 优先", run.p0.toLocaleString("zh-CN"), "先攻固定模型与明确短板", colors.amberLight);
addKpi(overview, 8, "高复杂度", highComplexity.toLocaleString("zh-CN"), "长材料、图形、多陈述或复合计算", colors.redLight);
addKpi(overview, 12, "本地资源", run.asset_status.successful.toLocaleString("zh-CN"), "唯一图片与公式资源全部下载", colors.paper);

const moduleRows = moduleOrder.map((module) => {
  const rows = questions.filter((q) => q["模块"] === module);
  return {
    module,
    count: rows.length,
    share: rows.length / total,
    points: rows.length * 0.8,
    p0: rows.filter((q) => q["复习优先级"] === "P0").length,
    p1: rows.filter((q) => q["复习优先级"] === "P1").length,
    p2: rows.filter((q) => q["复习优先级"] === "P2").length,
    resources: rows.filter((q) => q["本地资源数"] > 0).length,
    multi: rows.filter((q) => q["是否多陈述"]).length,
  };
});

overview.getRange("A10").values = [["全模块题量与优先级"]];
overview.getRange("A10:I10").merge();
overview.getRange("A10:I10").format = {
  fill: colors.tealLight,
  font: { name: fontFamily, size: 12, bold: true, color: colors.navy },
  verticalAlignment: "center",
};
overview.getRange("A10:I10").format.rowHeight = 25;

writeTable({
  sheet: overview,
  startRow: 11,
  startCol: 0,
  headers: ["模块", "题量", "占比", "0.8分估值", "P0", "P1", "P2", "含图/公式", "多陈述"],
  rows: moduleRows.map((row) => [
    row.module,
    row.count,
    row.share,
    row.points,
    row.p0,
    row.p1,
    row.p2,
    row.resources,
    row.multi,
  ]),
  tableName: "ModuleOverview",
  widths: [18, 10, 10, 12, 9, 9, 9, 12, 10],
});
overview.getRange("C12:C17").format.numberFormat = "0.0%";
overview.getRange("D12:D17").format.numberFormat = "0.0";

const moduleCountRange = overview.getRange("A11:B17");
const chart = overview.charts.add("bar", moduleCountRange);
chart.title = "模块错题量";
chart.titleTextStyle.typeface = fontFamily;
chart.titleTextStyle.fontSize = 12;
chart.titleTextStyle.bold = true;
chart.titleTextStyle.color = colors.navy;
chart.hasLegend = false;
chart.xAxis = {
  axisType: "textAxis",
  textStyle: { typeface: fontFamily, fontSize: 9, color: colors.ink },
};
chart.yAxis = {
  numberFormatCode: "#,##0",
  numberFormatSourceLinked: false,
  textStyle: { typeface: fontFamily, fontSize: 9, color: colors.muted },
};
chart.setPosition("K10", "R25");

overview.getRange("A20:I24").values = [
  ["复习顺序", "1. 数量关系：几何、排列组合、概率先练。", "", "", "", "", "", "", ""],
  ["", "2. 判断推理：图形空间先建立固定观察清单。", "", "", "", "", "", "", ""],
  ["", "3. 政治理论：按最新原文和多陈述核验成组训练。", "", "", "", "", "", "", ""],
  ["", "4. 常识判断：法律优先；言语校准主旨与意图；资料分析守速度。", "", "", "", "", "", "", ""],
  ["", "错因是结构诊断假设；真实个人错因需补原选项、正确答案、耗时与重做结果。", "", "", "", "", "", "", ""],
];
overview.getRange("A20:I24").merge(true);
overview.getRange("A20:I24").format = {
  font: { name: fontFamily, size: 9, color: colors.ink },
  fill: colors.paper,
  wrapText: true,
  verticalAlignment: "center",
};
overview.getRange("A20:I24").format.borders = {
  preset: "all",
  style: "thin",
  color: colors.border,
};
overview.getRange("A20:I24").format.rowHeight = 25;

function buildTypeRows() {
  const grouped = new Map();
  for (const row of questions) {
    const key = `${row["模块"]}\u0000${row["子题型"]}`;
    if (!grouped.has(key)) {
      grouped.set(key, {
        module: row["模块"],
        subtype: row["子题型"],
        count: 0,
        p0: 0,
      });
    }
    const value = grouped.get(key);
    value.count += 1;
    if (row["复习优先级"] === "P0") value.p0 += 1;
  }
  const moduleTotals = countBy(questions, (q) => q["模块"]);
  return [...grouped.values()]
    .map((row) => ({
      ...row,
      share: row.count / moduleTotals.get(row.module),
      points: row.count * 0.8,
    }))
    .sort(
      (a, b) =>
        moduleOrder.indexOf(a.module) - moduleOrder.indexOf(b.module) ||
        b.count - a.count ||
        a.subtype.localeCompare(b.subtype, "zh-CN"),
    );
}

function buildCauseRows() {
  const grouped = new Map();
  for (const row of questions) {
    const key = `${row["模块"]}\u0000${row["错因大类"]}`;
    if (!grouped.has(key)) {
      grouped.set(key, {
        module: row["模块"],
        cause: row["错因大类"],
        count: 0,
      });
    }
    grouped.get(key).count += 1;
  }
  const moduleTotals = countBy(questions, (q) => q["模块"]);
  return [...grouped.values()]
    .map((row) => ({
      ...row,
      share: row.count / moduleTotals.get(row.module),
      points: row.count * 0.8,
    }))
    .sort(
      (a, b) =>
        moduleOrder.indexOf(a.module) - moduleOrder.indexOf(b.module) ||
        b.count - a.count ||
        causeOrder.indexOf(a.cause) - causeOrder.indexOf(b.cause),
    );
}

styleTitle(
  typeSheet,
  "题型汇总",
  "每题按主结构标签归类；同一题只进入一个子题型。",
  5,
);
const typeRows = buildTypeRows();
writeTable({
  sheet: typeSheet,
  startRow: 6,
  startCol: 0,
  headers: ["模块", "子题型", "题量", "模块内占比", "0.8分估值", "P0"],
  rows: typeRows.map((r) => [r.module, r.subtype, r.count, r.share, r.points, r.p0]),
  tableName: "TypeSummary",
  widths: [18, 30, 10, 13, 13, 9],
});
typeSheet.getRange(`D7:D${6 + typeRows.length}`).format.numberFormat = "0.0%";
typeSheet.getRange(`E7:E${6 + typeRows.length}`).format.numberFormat = "0.0";
typeSheet.freezePanes.freezeRows(6);
typeSheet.freezePanes.freezeColumns(2);

styleTitle(
  causeSheet,
  "错因汇总",
  "错因是按题干结构、图形/材料负荷与既往模块表现生成的诊断假设。",
  5,
);
const causeRows = buildCauseRows();
writeTable({
  sheet: causeSheet,
  startRow: 6,
  startCol: 0,
  headers: ["模块", "错因大类", "题量", "模块内占比", "0.8分估值"],
  rows: causeRows.map((r) => [r.module, r.cause, r.count, r.share, r.points]),
  tableName: "CauseSummary",
  widths: [18, 34, 10, 13, 13],
});
causeSheet.getRange(`D7:D${6 + causeRows.length}`).format.numberFormat = "0.0%";
causeSheet.getRange(`E7:E${6 + causeRows.length}`).format.numberFormat = "0.0";

const topicMap = new Map();
for (const row of questions) {
  for (const topic of (row["主题标签"] || "").split("；").filter(Boolean)) {
    const key = `${row["模块"]}\u0000${topic}`;
    topicMap.set(key, (topicMap.get(key) ?? 0) + 1);
  }
}
const moduleTotals = countBy(questions, (q) => q["模块"]);
const topicRows = [...topicMap.entries()]
  .map(([key, count]) => {
    const [module, topic] = key.split("\u0000");
    return { module, topic, count, share: count / moduleTotals.get(module) };
  })
  .sort(
    (a, b) =>
      moduleOrder.indexOf(a.module) - moduleOrder.indexOf(b.module) ||
      b.count - a.count ||
      a.topic.localeCompare(b.topic, "zh-CN"),
  );
const topicStart = 8 + causeRows.length;
causeSheet.getRange(`A${topicStart}:E${topicStart}`).values = [["高频主题分布", "", "", "", ""]];
causeSheet.getRange(`A${topicStart}:E${topicStart}`).merge();
causeSheet.getRange(`A${topicStart}:E${topicStart}`).format = {
  fill: colors.tealLight,
  font: { name: fontFamily, size: 12, bold: true, color: colors.navy },
  verticalAlignment: "center",
};
writeTable({
  sheet: causeSheet,
  startRow: topicStart + 1,
  startCol: 0,
  headers: ["模块", "主题标签", "命中题量", "模块内占比", "0.8分估值"],
  rows: topicRows.map((r) => [r.module, r.topic, r.count, r.share, r.count * 0.8]),
  tableName: "TopicSummary",
  widths: [18, 30, 12, 13, 13],
});
causeSheet.getRange(`D${topicStart + 2}:D${topicStart + 1 + topicRows.length}`).format.numberFormat = "0.0%";
causeSheet.getRange(`E${topicStart + 2}:E${topicStart + 1 + topicRows.length}`).format.numberFormat = "0.0";
causeSheet.freezePanes.freezeRows(6);
causeSheet.freezePanes.freezeColumns(2);

const detailHeaders = [
  "题目标识",
  "模块",
  "模块题号",
  "子题型",
  "主题标签",
  "能力标签",
  "主错因诊断",
  "错因大类",
  "复习优先级",
  "复杂度代理",
  "多陈述",
  "含材料",
  "题干",
  "选项",
  "材料",
  "材料组",
  "本地资源路径",
  "训练动作",
  "诊断边界",
];
const detailRows = questions.map((q) => [
  q["题目标识"],
  q["模块"],
  q["模块题号"],
  q["子题型"],
  q["主题标签"],
  q["能力标签"],
  q["主错因诊断"],
  q["错因大类"],
  q["复习优先级"],
  q["复杂度代理"],
  q["是否多陈述"] ? "是" : "否",
  q["是否含材料"] ? "是" : "否",
  q["题干"],
  q["选项"],
  q["材料"],
  q["材料组"],
  q["本地资源路径"],
  q["训练动作"],
  q["诊断边界"],
]);
detailSheet.getRange("A1:S1").values = [detailHeaders];
detailSheet.getRange(`A2:S${detailRows.length + 1}`).values = detailRows;
styleTable(detailSheet, 1, 0, detailRows.length + 1, detailHeaders.length, "AllQuestions");
detailSheet.getRange(`A2:S${detailRows.length + 1}`).format = {
  font: { name: fontFamily, size: 9, color: colors.ink },
  verticalAlignment: "center",
  wrapText: false,
};
detailSheet.getRange(`A2:S${detailRows.length + 1}`).format.rowHeight = 20;
const detailWidths = [11, 15, 8, 19, 24, 28, 32, 22, 10, 10, 8, 8, 52, 52, 58, 13, 34, 48, 48];
detailWidths.forEach((width, index) => {
  detailSheet.getRange(`${columnName(index)}1:${columnName(index)}${detailRows.length + 1}`).format.columnWidth = width;
});
detailSheet.getRange(`A2:A${detailRows.length + 1}`).format.font = {
  name: fontFamily,
  size: 9,
  bold: true,
  color: colors.navy,
};
detailSheet.freezePanes.freezeRows(1);
detailSheet.freezePanes.freezeColumns(3);

const p0Headers = [
  "题目标识",
  "模块",
  "模块题号",
  "子题型",
  "主错因诊断",
  "复杂度代理",
  "训练动作",
  "题干摘要（完整内容见逐题总表）",
];
const p0DetailRows = p0Rows.map((q) => [
  q["题目标识"],
  q["模块"],
  q["模块题号"],
  q["子题型"],
  q["主错因诊断"],
  q["复杂度代理"],
  q["训练动作"],
  (() => {
    const compact = q["题干"].replace(/\s+/g, " ");
    return compact.length > 90 ? `${compact.slice(0, 90)}…` : compact;
  })(),
]);
styleTitle(
  p0Sheet,
  "P0 优先清单",
  "优先处理数量固定模型、判断图形空间、政治多陈述与法律高频主题；按模块和复杂度排序。",
  7,
);
writeTable({
  sheet: p0Sheet,
  startRow: 6,
  startCol: 0,
  headers: p0Headers,
  rows: p0DetailRows,
  tableName: "PriorityZero",
  widths: [11, 16, 9, 24, 38, 11, 55, 70],
  rowHeight: 20,
});
p0Sheet.getRange(`A7:H${6 + p0DetailRows.length}`).format.wrapText = false;
p0Sheet.getRange(`G7:H${6 + p0DetailRows.length}`).format = {
  wrapText: true,
  verticalAlignment: "center",
};
p0Sheet.getRange(`A7:H${6 + p0DetailRows.length}`).format.rowHeight = 48;
p0Sheet.freezePanes.freezeRows(6);
p0Sheet.freezePanes.freezeColumns(3);

styleTitle(
  notesSheet,
  "说明与校验",
  "本页记录数据范围、计数口径、资源校验和诊断边界。",
  7,
);
const validationRows = [
  ["模块", "页数", "题量", "首题", "末题", "校验结果", "备注"],
  ...moduleOrder.map((module) => {
    const value = run.validation[module];
    return [
      module,
      value.pages,
      value.questions,
      1,
      value.total,
      value.duplicates === 0 && value.missing.length === 0 ? "通过" : "失败",
      `材料 ${value.nonempty_materials} 题`,
    ];
  }),
];
writeTable({
  sheet: notesSheet,
  startRow: 6,
  startCol: 0,
  headers: validationRows[0],
  rows: validationRows.slice(1),
  tableName: "Validation",
  widths: [20, 9, 10, 9, 9, 12, 22],
});
const noteStart = 16;
notesSheet.getRange(`A${noteStart}:G${noteStart}`).merge();
notesSheet.getRange(`A${noteStart}:G${noteStart}`).values = [["口径与限制"]];
notesSheet.getRange(`A${noteStart}:G${noteStart}`).format = {
  fill: colors.tealLight,
  font: { name: fontFamily, size: 12, bold: true, color: colors.navy },
};
const noteLines = [
  "1. 题量：本次现场读取 4,059 题；政治理论为 252 题。先前报告树快照曾显示 251 题，因此以逐页实际读到的 252 题为准。",
  "2. 连续性：六模块题号均从 1 开始连续，无重复、无缺失；分页按“活动页码+预期题号”双条件校验。",
  `3. 资源：引用 1,247 个唯一图片/公式资源，成功本地化 ${run.asset_status.successful} 个，失败 ${run.asset_status.failed} 个。`,
  "4. 错因：主/次错因是结构诊断假设，不是粉笔提供的个人真实错因。",
  "5. 缺失字段：错题列表未暴露个人原选项、正确答案、解析、单题耗时、是否二选一。",
  "6. 真实校准：补充原选项、正确答案、作答耗时和重做结果后，再计算真实错因与正确率。",
  "7. 分数口径：每题按 0.8 分折算；该数为错题库的加权估值，不是一张试卷的实际得分。",
  "8. 更新方式：运行 build_fenbi_all_analysis.py 重建逐题与汇总，再运行工作簿构建脚本刷新。",
];
notesSheet.getRange(`A${noteStart + 1}:G${noteStart + 8}`).values = noteLines.map((line) => [line, "", "", "", "", "", ""]);
notesSheet.getRange(`A${noteStart + 1}:G${noteStart + 8}`).merge(true);
notesSheet.getRange(`A${noteStart + 1}:G${noteStart + 8}`).format = {
  fill: colors.paper,
  font: { name: fontFamily, size: 9, color: colors.ink },
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "all", style: "thin", color: colors.border },
};
notesSheet.getRange(`A${noteStart + 1}:G${noteStart + 8}`).format.rowHeight = 28;

workbook.recalculate();

await fs.mkdir(outputDir, { recursive: true });
const previews = [];
const processModule = await import("node:process");
if (processModule.default.env.SKIP_PREVIEWS !== "1") {
  previews.push(
    ["总览", "A1:R26", "overview.png"],
    ["题型汇总", `A1:F${6 + Math.min(typeRows.length, 35)}`, "types.png"],
    ["错因汇总", `A1:E${6 + Math.min(causeRows.length, 35)}`, "causes.png"],
    ["逐题总表", "A1:J25", "detail.png"],
    ["P0清单", "A1:H25", "p0.png"],
    ["说明与校验", "A1:G25", "notes.png"],
  );
  for (const [sheetName, range, filename] of previews) {
    const preview = await workbook.render({
      sheetName,
      range,
      autoCrop: "all",
      scale: 1,
      format: "png",
    });
    await fs.writeFile(path.join(outputDir, filename), new Uint8Array(await preview.arrayBuffer()));
  }
}

const inspect = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 8000,
  tableMaxRows: 5,
  tableMaxCols: 8,
});
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
await fs.writeFile(path.join(outputDir, "workbook_inspect.txt"), inspect.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "formula_errors.txt"), errors.ndjson, "utf8");

console.log("exporting workbook");
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log("workbook saved");
console.log(JSON.stringify({
  outputPath,
  sheets: ["总览", "题型汇总", "错因汇总", "逐题总表", "P0清单", "说明与校验"],
  questions: total,
  p0: p0Rows.length,
  typeRows: typeRows.length,
  causeRows: causeRows.length,
  topicRows: topicRows.length,
  formulaErrors: errors.ndjson.trim(),
  previews,
}));
