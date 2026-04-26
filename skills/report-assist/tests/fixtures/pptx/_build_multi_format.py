"""构造 multi_format.pptx — 段落级格式保留测试用 fixture。

re-run 脚本即可重新生成。生成的 .pptx 中第 0 张 slide 上的第一个 textbox 含 4 段：
  paragraph 0: 粗体标题（rPr.b="1"）
  paragraph 1: 项目符号（pPr 含 <a:buChar char="•"/>）
  paragraph 2: 空段（无 <a:r>）
  paragraph 3: 自动编号（pPr 含 <a:buAutoNum type="arabicPeriod"/>）
"""
from copy import deepcopy
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
A = f"{{{NS_A}}}"


def _ensure_pPr(p):
    pPr = p.find(f"{A}pPr")
    if pPr is None:
        pPr = etree.Element(f"{A}pPr")
        p.insert(0, pPr)
    return pPr


def _set_buChar(p, char="•"):
    pPr = _ensure_pPr(p)
    for tag in ("buChar", "buAutoNum", "buNone"):
        for el in pPr.findall(f"{A}{tag}"):
            pPr.remove(el)
    etree.SubElement(pPr, f"{A}buChar", char=char)


def _set_buAutoNum(p, btype="arabicPeriod"):
    pPr = _ensure_pPr(p)
    for tag in ("buChar", "buAutoNum", "buNone"):
        for el in pPr.findall(f"{A}{tag}"):
            pPr.remove(el)
    etree.SubElement(pPr, f"{A}buAutoNum", type=btype)


def main():
    prs = Presentation()
    blank_layout = prs.slide_layouts[5]
    slide = prs.slides.add_slide(blank_layout)

    tb = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5))
    tb.name = "MultiFormatBox"
    tf = tb.text_frame

    # paragraph 0: heading (bold)
    p0 = tf.paragraphs[0]
    p0.text = "标题示例"
    p0.runs[0].font.bold = True
    p0.runs[0].font.size = Pt(20)

    # paragraph 1: bullet (•)
    p1 = tf.add_paragraph()
    p1.text = "项目符号示例"
    p1.runs[0].font.size = Pt(14)
    _set_buChar(p1._p, "•")

    # paragraph 2: empty
    tf.add_paragraph()  # text 默认为空，不会出现 <a:r>

    # paragraph 3: numbered (arabic period auto-num)
    p3 = tf.add_paragraph()
    p3.text = "编号示例"
    p3.runs[0].font.size = Pt(14)
    _set_buAutoNum(p3._p, "arabicPeriod")

    out = Path(__file__).parent / "multi_format.pptx"
    prs.save(str(out))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
