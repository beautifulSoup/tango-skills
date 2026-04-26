"""复制样例 pptx + 在副本上替换文本/图表/表格/图片。inspect 模式只输出计划不写文件。"""
from __future__ import annotations

import copy as _copy
import shutil
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.shapes import MSO_SHAPE_TYPE

from scripts.pptx_xml import A as _A
from scripts.pptx_xml import classify_paragraph as _classify


def _find_text_frame(slide, shape_name: str | None):
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        if shape_name is None or shape.name == shape_name:
            return shape
    return None


def _replace_paragraphs_in_shape(
    shape, requested: list[dict], plan: list[str], slide_idx: int
) -> None:
    """新 paragraphs schema 的核心：按 type 找模板段 → deepcopy → 改 <a:t> → 替换。"""
    tf = shape.text_frame
    txBody = tf._txBody  # python-pptx 私有，但稳定多年
    # 收集模板段 — 按 type 首次出现的 <a:p> 元素
    templates: dict = {}
    for p in tf.paragraphs:
        ptype = _classify(p._p)
        if ptype not in templates:
            templates[ptype] = p._p
    fallback_template = next(iter(templates.values()))  # 一定有（至少一段）

    # 删原所有 <a:p>
    existing_p = txBody.findall(f"{_A}p")
    for p in existing_p:
        txBody.remove(p)

    # 重新写入
    used_fallback: list[str] = []
    for entry in requested:
        wanted_type = entry.get("type", "plain")
        new_text = entry.get("text", "")
        template = templates.get(wanted_type)
        if template is None:
            template = fallback_template
            used_fallback.append(wanted_type)
        new_p = _copy.deepcopy(template)
        # 把第一个 <a:r> 的 <a:t> 文本改掉，删除其余 <a:r> 与 <a:br>
        runs = new_p.findall(f"{_A}r")
        if runs:
            first_run = runs[0]
            t_el = first_run.find(f"{_A}t")
            if t_el is not None:
                t_el.text = new_text
            # 删除剩下的 <a:r>
            for extra_run in runs[1:]:
                new_p.remove(extra_run)
            # 删除任何 <a:br>
            for br in new_p.findall(f"{_A}br"):
                new_p.remove(br)
        elif wanted_type != "empty" and new_text:
            # fallback 模板没有 run（如纯占位符），但请求方需要写入文本：
            # 现场补一个最小 <a:r><a:t>…</a:t></a:r>
            from lxml import etree as _etree
            r_el = _etree.SubElement(new_p, f"{_A}r")
            t_el = _etree.SubElement(r_el, f"{_A}t")
            t_el.text = new_text
        # empty 段没有 run，直接复制即可
        txBody.append(new_p)

    plan.append(
        f"text @ slide {slide_idx} shape={shape.name!r}: "
        f"replaced {len(requested)} paragraphs, types={[e.get('type') for e in requested]}"
    )
    if used_fallback:
        plan.append(
            f"  WARN: types {sorted(set(used_fallback))} 在源 textframe 里无对应模板段，已用 fallback (首段) 替代"
        )


def _replace_texts(prs, text_replacements: list[dict], plan: list[str]) -> None:
    for rep in text_replacements:
        idx = rep["slide_index"]
        slide = prs.slides[idx]
        if "paragraphs" in rep:
            shape = _find_text_frame(slide, rep.get("shape_name"))
            if shape is None:
                plan.append(f"text @ slide {idx}: SKIPPED (no matching text frame)")
                continue
            _replace_paragraphs_in_shape(shape, rep["paragraphs"], plan, idx)
            continue
        # ----- 旧路径（保持不动） -----
        match = rep.get("match")
        new_text = rep["new_text"]
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            tf = shape.text_frame
            if match is None or match in tf.text:
                old = tf.text
                # 简化做法：把整个 text_frame 的 text 用第一个 paragraph 重写
                # 保留第一段第一 run 的格式（python-pptx 的常用 idiom）
                if tf.paragraphs and tf.paragraphs[0].runs:
                    # 先清空所有段落
                    p0 = tf.paragraphs[0]
                    for run in p0.runs[1:]:
                        run.text = ""
                    p0.runs[0].text = new_text if match is None else old.replace(match, new_text)
                    # 删除多余段落
                    for p in list(tf.paragraphs[1:]):
                        p._p.getparent().remove(p._p)
                else:
                    tf.text = new_text if match is None else old.replace(match, new_text)
                plan.append(f"text @ slide {idx}: {old!r} → {tf.text!r}")
                break


def _replace_charts(prs, chart_replacements: list[dict], plan: list[str]) -> None:
    for rep in chart_replacements:
        idx = rep["slide_index"]
        slide = prs.slides[idx]
        for shape in slide.shapes:
            if shape.has_chart:
                cd = CategoryChartData()
                cd.categories = rep["categories"]
                for series in rep["series"]:
                    cd.add_series(series["name"], series["values"])
                shape.chart.replace_data(cd)
                plan.append(f"chart @ slide {idx}: replaced data ({len(rep['categories'])} categories)")
                break


def _replace_tables(prs, table_replacements: list[dict], plan: list[str]) -> None:
    for rep in table_replacements:
        idx = rep["slide_index"]
        new_rows: list[list[str]] = rep["rows"]
        slide = prs.slides[idx]
        for shape in slide.shapes:
            if shape.has_table:
                table = shape.table
                for r_idx, row in enumerate(new_rows):
                    if r_idx >= len(table.rows):
                        break
                    for c_idx, val in enumerate(row):
                        if c_idx >= len(table.columns):
                            break
                        table.cell(r_idx, c_idx).text = str(val)
                plan.append(f"table @ slide {idx}: {len(new_rows)} rows replaced")
                break


def _replace_pictures(prs, picture_replacements: list[dict], plan: list[str]) -> None:
    for rep in picture_replacements:
        idx = rep["slide_index"]
        new_image_path = Path(rep["image_path"])
        if not new_image_path.exists():
            plan.append(f"picture @ slide {idx}: SKIPPED (image not found: {new_image_path})")
            continue
        slide = prs.slides[idx]
        # 找第一个 picture shape
        for shape in list(slide.shapes):
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                left, top = shape.left, shape.top
                width, height = shape.width, shape.height
                sp = shape._element
                sp.getparent().remove(sp)
                slide.shapes.add_picture(str(new_image_path), left, top, width, height)
                plan.append(f"picture @ slide {idx}: replaced with {new_image_path.name}")
                break


def clone_and_replace(
    sample_pptx: Path,
    output_pptx: Path,
    replacements: dict,
    inspect: bool = False,
) -> dict:
    """复制样例 → 在副本上原地替换。inspect=True 时只返回 plan 不写文件。

    replacements 格式：
        {
          "texts":    [{"slide_index": int, "match": str|None, "new_text": str}, ...],
          "charts":   [{"slide_index": int, "categories": [...], "series": [{"name":..., "values":[...]}, ...]}, ...],
          "tables":   [{"slide_index": int, "rows": [[...], [...]]}, ...],
          "pictures": [{"slide_index": int, "image_path": str}, ...],
        }
    """
    if not sample_pptx.exists():
        raise FileNotFoundError(f"样例 pptx 不存在: {sample_pptx}")

    plan: list[str] = []
    output_pptx.parent.mkdir(parents=True, exist_ok=True)

    if inspect:
        # 只读模式：用样例文件本体生成 plan，不写
        prs = Presentation(str(sample_pptx))
    else:
        shutil.copy(sample_pptx, output_pptx)
        prs = Presentation(str(output_pptx))

    _replace_texts(prs, replacements.get("texts", []), plan)
    _replace_charts(prs, replacements.get("charts", []), plan)
    _replace_tables(prs, replacements.get("tables", []), plan)
    _replace_pictures(prs, replacements.get("pictures", []), plan)

    if inspect:
        return {"written": False, "plan": plan}

    prs.save(str(output_pptx))
    return {"written": True, "plan": plan, "output": str(output_pptx)}
