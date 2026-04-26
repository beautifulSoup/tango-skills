"""pptx 内部 XML 共享常量与工具，供 read_pptx / write_pptx 复用。"""
from __future__ import annotations

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
A = f"{{{NS_A}}}"


def classify_paragraph(p_element) -> str:
    """按 priority 给 <a:p> 元素分类。

    优先级：empty > heading (rPr.b="1") > numbered (buAutoNum) >
    bullet (buChar) > nobullet (buNone) > plain
    """
    runs = p_element.findall(f"{A}r")
    if not runs:
        return "empty"
    rPr = runs[0].find(f"{A}rPr")
    if rPr is not None and rPr.get("b") == "1":
        return "heading"
    pPr = p_element.find(f"{A}pPr")
    if pPr is not None:
        if pPr.find(f"{A}buAutoNum") is not None:
            return "numbered"
        if pPr.find(f"{A}buChar") is not None:
            return "bullet"
        if pPr.find(f"{A}buNone") is not None:
            return "nobullet"
    return "plain"
