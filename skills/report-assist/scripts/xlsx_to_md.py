"""xlsx → markdown 表。每个 sheet 一个 ## 段落。"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook


def _format_cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    s = str(v)
    # Escape pipes to prevent corrupting GFM table structure
    s = s.replace("|", "\\|")
    # Replace newlines with space to prevent breaking table rows
    s = s.replace("\n", " ").replace("\r", " ")
    return s


def _render_sheet(sheet_name: str, rows: list[list], max_rows: int) -> str:
    parts: list[str] = [f"## {sheet_name}", ""]
    if not rows or all(not any(_format_cell(c) for c in r) for r in rows):
        parts.append("_(empty)_")
        return "\n".join(parts)
    truncated = False
    if len(rows) > max_rows + 1:  # +1 for header row
        rows = rows[: max_rows + 1]
        truncated = True
    header = rows[0]
    body = rows[1:]
    parts.append("| " + " | ".join(_format_cell(c) for c in header) + " |")
    parts.append("|" + "|".join(["---"] * len(header)) + "|")
    for r in body:
        # pad row to header length
        padded = list(r) + [None] * (len(header) - len(r))
        parts.append("| " + " | ".join(_format_cell(c) for c in padded[: len(header)]) + " |")
    if truncated:
        parts.append("")
        parts.append(f"_(truncated to first {max_rows} rows)_")
    return "\n".join(parts)


def xlsx_to_markdown(xlsx_path: Path, max_rows: int = 50) -> str:
    if not xlsx_path.exists():
        raise FileNotFoundError(f"xlsx 文件不存在: {xlsx_path}")
    wb = load_workbook(xlsx_path, data_only=True, read_only=True)
    sections: list[str] = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = [list(row) for row in ws.iter_rows(values_only=True)]
        sections.append(_render_sheet(sheet_name, rows, max_rows))
    wb.close()
    return "\n\n".join(sections)
