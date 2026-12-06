#!/usr/bin/env python3
"""V4.2 Step 8: Export approved 10-field spoken scripts to clean deliverable XLSX."""
import argparse, json, pathlib
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

HEADERS = [
    "编号", "行业", "平台", "漏斗", "体裁",
    "01目标受众", "02选题", "03内容切入点",
    "04封面主标题", "05封面副标题", "06黄金开场(0-3秒)",
    "07 3-8秒营销", "08正文", "09 Calling", "10独立评论", "质检结论"
]

def main():
    ap = argparse.ArgumentParser(description="Export V4.2 approved scripts to XLSX")
    ap.add_argument("--input", required=True, help="JSON list of approved scripts")
    ap.add_argument("--output", required=True, help="Output .xlsx path")
    args = ap.parse_args()

    rows = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))
    if isinstance(rows, dict):
        rows = [rows]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "十字段口播交付表"

    hdr_fill = PatternFill("solid", fgColor="1E3A5F")
    hdr_font = Font(color="FFFFFF", bold=True, size=11)
    for c, h in enumerate(HEADERS, 1):
        cell = ws.cell(1, c, h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    keys = ["id", "track", "platform", "funnel", "format", "audience", "topic", "angle", "cover_main", "cover_sub", "hook_0_3", "bridge_3_8", "body", "calling", "comment", "verdict"]
    for r_idx, row in enumerate(rows, 2):
        for c_idx, k in enumerate(keys, 1):
            cell = ws.cell(r_idx, c_idx, str(row.get(k, "")))
            cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 24
    wb.save(args.output)
    print(f"Exported {len(rows)} script(s) to {args.output}")

if __name__ == "__main__":
    main()
