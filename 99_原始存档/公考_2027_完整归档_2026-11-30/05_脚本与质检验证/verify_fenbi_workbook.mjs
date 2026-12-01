import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root =
  "C:/Users/Administrator/.codex/visualizations/2026/11/30/01a229d3-cf6c-7be0-a637-31499d041cec";
const workbookPath = path.join(root, "fenbi_4059_错题总表.xlsx");
const outputDir = path.join(root, "outputs");

const input = await FileBlob.load(workbookPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const sheets = await workbook.inspect({
  kind: "sheet",
  include: "id,name",
  maxChars: 4000,
});
const overview = await workbook.inspect({
  kind: "region",
  sheetId: "总览",
  range: "A1:I17",
  maxChars: 5000,
  tableMaxRows: 20,
  tableMaxCols: 12,
});
const detail = await workbook.inspect({
  kind: "region",
  sheetId: "逐题总表",
  range: "A1:S8",
  maxChars: 5000,
  tableMaxRows: 8,
  tableMaxCols: 19,
});
const p0 = await workbook.inspect({
  kind: "region",
  sheetId: "P0清单",
  range: "A1:H10",
  maxChars: 5000,
  tableMaxRows: 10,
  tableMaxCols: 8,
});
const notes = await workbook.inspect({
  kind: "region",
  sheetId: "说明与校验",
  range: "A1:G24",
  maxChars: 5000,
  tableMaxRows: 24,
  tableMaxCols: 7,
});
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 100 },
  summary: "exported workbook formula error scan",
});

await fs.mkdir(outputDir, { recursive: true });
await fs.writeFile(path.join(outputDir, "saved_sheet_inspect.ndjson"), sheets.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "saved_overview_inspect.ndjson"), overview.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "saved_detail_inspect.ndjson"), detail.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "saved_p0_inspect.ndjson"), p0.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "saved_notes_inspect.ndjson"), notes.ndjson, "utf8");
await fs.writeFile(path.join(outputDir, "saved_formula_errors.ndjson"), errors.ndjson, "utf8");

for (const [sheetName, range, filename] of [
  ["P0清单", "A1:H25", "p0_verified.png"],
  ["说明与校验", "A1:G25", "notes_verified.png"],
]) {
  const preview = await workbook.render({
    sheetName,
    range,
    autoCrop: "all",
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    path.join(outputDir, filename),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

console.log(JSON.stringify({
  workbookPath,
  size: (await fs.stat(workbookPath)).size,
  sheets: sheets.ndjson,
  formulaErrors: errors.ndjson,
  previews: ["p0_verified.png", "notes_verified.png"],
}));
