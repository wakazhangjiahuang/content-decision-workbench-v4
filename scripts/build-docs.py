#!/usr/bin/env python3
"""Publish the supplied guide and SOP workbook without changing either original."""
from html import escape
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import quote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "workbench.config.json").read_text(encoding="utf-8"))
FILES = CONFIG["inputs"]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

def write(relative, content):
    (ROOT / relative).write_text(content, encoding="utf-8")

def tree(archive, member):
    return ET.fromstring(archive.read(member))

def paragraph(node):
    parts = {W + "tab": "\t", W + "br": "\n", W + "cr": "\n"}
    return "".join(item.text or "" if item.tag == W + "t" else parts.get(item.tag, "") for item in node.iter())

def build_guide():
    with ZipFile(ROOT / FILES["guide"]) as original:
        body = tree(original, "word/document.xml").find(W + "body")
        assert original.read("word/media/image1.png") == (ROOT / FILES["originalDiagram"]).read_bytes()
    md, page, toc = [], [], []
    title = CONFIG["name"] + " V4.2 工程落地指导书"
    scope = "当前工作台只覆盖小红书、抖音和微信视频号。以下为上传 Word 原文。文中的旧范围、条目数和原包实测结论保留为来源记录，现行范围和独立复测见本轮核验档案。"
    diagram = quote(FILES["originalDiagram"].removeprefix("docs/"))
    ordered = 0
    for node in body:
        if node.tag == W + "p":
            content = paragraph(node).strip()
            if node.find(".//" + W + "drawing") is not None:
                md.append(f"![指导书内嵌架构图]({diagram})")
                page.append(f'<figure class="diagram"><a href="../docs/{diagram}"><img src="../docs/{diagram}" loading="lazy" alt="指导书内嵌架构图"></a></figure>')
            if not content:
                continue
            chapter = re.match(r"第 (\d+) 章 ", content)
            section = re.match(r"(\d+\.\d+) ", content)
            source_toc = "\t" in content
            style = node.find(f"{W}pPr/{W}pStyle")
            style = style.get(W + "val") if style is not None else ""
            if not md:
                md.append("# " + content)
                page.append(f"<h1>{escape(content)}</h1>")
            elif (chapter or section) and not source_toc:
                key = "chapter-" + chapter[1] if chapter else "section-" + section[1].replace(".", "-")
                level = 2 if chapter else 3
                md.append("#" * level + " " + content)
                page.append(f'<h{level} id="{key}">{escape(content)}</h{level}>')
                if chapter:
                    toc.append(f'<a href="#{key}">{escape(content)}</a>')
            elif style in ("ListBullet", "ListNumber"):
                ordered = ordered + 1 if style == "ListNumber" else 0
                lead = f"{ordered}." if ordered else "-"
                md.append(f"{lead} {content}")
                page.append(f"<p>{lead} {escape(content)}</p>")
            else:
                ordered = 0
                md.append(content)
                page.append(f"<p>{escape(content)}</p>")
        elif node.tag == W + "tbl":
            ordered = 0
            rows = [["\n".join(paragraph(p) for p in cell.findall(W + "p")) for cell in row.findall(W + "tc")]
                    for row in node.findall(W + "tr")]
            def md_row(row):
                cells = [cell.replace("|", "\\|").replace("\n", "<br>") for cell in row]
                return "| " + " | ".join(cells) + " |"
            md.append("\n".join([md_row(rows[0]), md_row(["---"] * len(rows[0])), *(md_row(row) for row in rows[1:])]))
            table = ['<div class="table-scroll" tabindex="0"><table>']
            for i, row in enumerate(rows):
                tag = "th" if i == 0 else "td"
                table.append("<tr>" + "".join(f"<{tag}>{escape(cell).replace(chr(10), '<br>')}</{tag}>" for cell in row) + "</tr>")
            table.append("</table></div>")
            page.extend(table)
    md.insert(1, "> " + scope)
    write("docs/guide-v42.md", "\n\n".join(md) + "\n")
    docx = quote(FILES["guide"])
    write("workbench/guide.html", f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><link rel="stylesheet" href="styles.css"></head><body>
<header class="masthead"><a href="content.html?asset=guide-v42">← 资料档案</a><a href="./">进入操作工作台</a></header>
<main class="guide"><p class="result warn">{scope} <a href="content.html?asset=scope-audit-v42">核验档案</a></p><div class="actions"><a href="../{docx}" download>下载原始 DOCX</a><a href="../docs/guide-v42.md" download>下载完整 Markdown</a></div>
<nav aria-label="指导书目录" class="chapter-nav">{''.join(toc)}</nav><article class="box">{''.join(page)}</article></main>
</body></html>\n''')

def build_sop():
    with ZipFile(ROOT / FILES["sop"]) as original:
        workbook = tree(original, "xl/workbook.xml")
        relations = {rel.get("Id"): rel.get("Target") for rel in tree(original, "xl/_rels/workbook.xml.rels")}
        shared = []
        if "xl/sharedStrings.xml" in original.namelist():
            shared = ["".join(n.text or "" for n in item.iter(X + "t")) for item in tree(original, "xl/sharedStrings.xml")]
        items, notes = [], []
        for sheet in workbook.find(X + "sheets"):
            name = sheet.get("name")
            if not name.endswith("_通用标准检查表"):
                continue
            target = relations[sheet.get(REL + "id")]
            target = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            worksheet = tree(original, target)
            platform = {
                "小红书": "小红书", "抖音": "抖音", "短视频": "微信视频号"
            }[name.split("_")[0]]
            for row in worksheet.find(X + "sheetData"):
                fields = {}
                for cell in row:
                    key = re.match(r"[A-Z]+", cell.get("r")).group()
                    value = cell.findtext(X + "v") or ""
                    if cell.get("t") == "s":
                        value = shared[int(value)]
                    elif cell.get("t") == "inlineStr":
                        value = "".join(node.text or "" for node in cell.iter(X + "t"))
                    fields[key] = value
                ident = fields.get("A", "")
                if re.fullmatch(r"[A-Z]+-\d+-\d+", ident):
                    items.append({
                        "id": ident, "platform": platform, "sheet": name, "row": int(row.get("r")),
                        "module": fields["B"], "submodule": fields["C"], "detail": fields["D"],
                        "checkpoint": fields["E"], "standard": fields["F"], "pitfall": fields["G"],
                        "basis": fields["H"], "priority": fields.get("I", ""),
                        "source_status": fields.get("J", ""), "source_note": fields.get("K", ""),
                    })
                elif int(row.get("r")) <= 8 and ident:
                    notes.append({"platform": platform, "sheet": name, "row": int(row.get("r")),
                                  "title": ident, "content": fields.get("B", "")})
    assert len(set(x["id"] for x in items)) == len(items)
    available = {x["id"] for x in items if "★Q1" in x["priority"]}
    q1 = json.loads((ROOT / "platform-sop/q1_checklist.json").read_text(encoding="utf-8"))
    assert q1["total"] == len(q1["items"]) and {x["id"] for x in q1["items"]} == available
    write("platform-sop/full-checklist.json", json.dumps({
        "source": FILES["sop"], "total": len(items), "notes": notes, "items": items
    }, ensure_ascii=False, indent=2) + "\n")

if __name__ == "__main__":
    build_guide()
    build_sop()
