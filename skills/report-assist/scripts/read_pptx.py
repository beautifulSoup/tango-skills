"""读 .pptx 模板结构：slide 数 / 图表清单 / 表格清单 / 文本占位符 / 图片清单。"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from scripts.pptx_xml import classify_paragraph as _classify_paragraph


def _extract_chart_info(shape, slide_idx: int) -> dict:
    chart = shape.chart
    plot = chart.plots[0]
    categories = list(plot.categories)
    series = [s.name for s in plot.series]
    return {
        "slide_index": slide_idx,
        "title": chart.chart_title.text_frame.text if chart.has_title else "",
        "type": str(chart.chart_type),
        "categories": [str(c) for c in categories],
        "series": series,
        "category_count": len(categories),
    }


def _extract_table_info(shape, slide_idx: int) -> dict:
    table = shape.table
    rows = len(table.rows)
    cols = len(table.columns)
    headers: list[str] = []
    if rows > 0:
        for c in range(cols):
            headers.append(table.cell(0, c).text)
    return {
        "slide_index": slide_idx,
        "rows": rows,
        "cols": cols,
        "headers": headers,
    }


def _extract_picture_info(shape, slide_idx: int) -> dict:
    return {
        "slide_index": slide_idx,
        "left_emu": shape.left,
        "top_emu": shape.top,
        "width_emu": shape.width,
        "height_emu": shape.height,
    }


def _extract_text_info(shape, slide_idx: int) -> dict:
    return {
        "slide_index": slide_idx,
        "shape_name": shape.name,
        "text": shape.text_frame.text,
    }


def read_pptx_structure(pptx_path: Path) -> dict:
    if not pptx_path.exists():
        raise FileNotFoundError(f"pptx 文件不存在: {pptx_path}")
    prs = Presentation(str(pptx_path))
    charts: list[dict] = []
    tables: list[dict] = []
    pictures: list[dict] = []
    text_placeholders: list[dict] = []
    for idx, slide in enumerate(prs.slides):
        for shape in slide.shapes:
            if shape.has_chart:
                charts.append(_extract_chart_info(shape, idx))
            elif shape.has_table:
                tables.append(_extract_table_info(shape, idx))
            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                pictures.append(_extract_picture_info(shape, idx))
            elif shape.has_text_frame and shape.text_frame.text.strip():
                text_placeholders.append(_extract_text_info(shape, idx))
    return {
        "slide_count": len(prs.slides),
        "charts": charts,
        "tables": tables,
        "pictures": pictures,
        "text_placeholders": text_placeholders,
    }


def inspect_textframe_types(
    pptx_path: Path,
    slide_index: int,
    shape_name: str | None = None,
) -> dict:
    """返回某 slide 上 textframe 的段落类型分布。

    shape_name 缺省时取 slide 上第一个含 text_frame 的 shape。
    返回 {"shape_name": str, "types": [{"type": str, "example": str, "count": int}, ...]}，
    types 按首次出现顺序排序，每个 type 仅出现一次（合并计数）。
    """
    if not pptx_path.exists():
        raise FileNotFoundError(f"pptx 文件不存在: {pptx_path}")
    prs = Presentation(str(pptx_path))
    slide = prs.slides[slide_index]
    target = None
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        if shape_name is None or shape.name == shape_name:
            target = shape
            break
    if target is None:
        raise ValueError(f"slide {slide_index} 上没有匹配 shape_name={shape_name!r} 的 text frame")

    seen: dict = {}
    order: list = []
    for p in target.text_frame.paragraphs:
        ptype = _classify_paragraph(p._p)
        if ptype not in seen:
            seen[ptype] = {"type": ptype, "example": p.text, "count": 0}
            order.append(ptype)
        seen[ptype]["count"] += 1
    return {
        "shape_name": target.name,
        "types": [seen[t] for t in order],
    }
