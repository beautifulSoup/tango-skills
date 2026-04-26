"""测试 write_pptx 克隆+替换功能。"""
import shutil
from pathlib import Path

import pytest

from scripts import read_pptx as rp
from scripts import write_pptx as wp


def test_clone_only_no_replacements(fixtures_dir: Path, tmp_path: Path):
    sample = fixtures_dir / "pptx" / "sample.pptx"
    out = tmp_path / "out.pptx"
    result = wp.clone_and_replace(sample, out, replacements={})
    assert out.exists()
    assert result["written"] is True
    # 用 read_pptx 二次校验：结构应当与原文件一致
    orig = rp.read_pptx_structure(sample)
    new = rp.read_pptx_structure(out)
    assert orig["slide_count"] == new["slide_count"]
    assert len(orig["charts"]) == len(new["charts"])


def test_text_replacement(fixtures_dir: Path, tmp_path: Path):
    sample = fixtures_dir / "pptx" / "sample.pptx"
    out = tmp_path / "out.pptx"
    wp.clone_and_replace(
        sample, out,
        replacements={
            "texts": [
                # 把 slide 0 的标题（"周报样例 - 2026 W15"）替换为新标题
                {"slide_index": 0, "match": "周报样例 - 2026 W15", "new_text": "周报 - 2026 W17"},
            ],
        },
    )
    new = rp.read_pptx_structure(out)
    titles = [t["text"] for t in new["text_placeholders"]]
    assert any("2026 W17" in t for t in titles)
    assert not any("W15" in t for t in titles)


def test_chart_data_replacement(fixtures_dir: Path, tmp_path: Path):
    sample = fixtures_dir / "pptx" / "sample.pptx"
    out = tmp_path / "out.pptx"
    wp.clone_and_replace(
        sample, out,
        replacements={
            "charts": [
                {
                    "slide_index": 1,
                    "categories": ["A", "B", "C"],
                    "series": [{"name": "新销售", "values": [10, 20, 30]}],
                },
            ],
        },
    )
    new = rp.read_pptx_structure(out)
    assert new["charts"][0]["categories"] == ["A", "B", "C"]
    assert "新销售" in new["charts"][0]["series"]


def test_inspect_mode_does_not_write(fixtures_dir: Path, tmp_path: Path):
    sample = fixtures_dir / "pptx" / "sample.pptx"
    out = tmp_path / "out.pptx"
    result = wp.clone_and_replace(
        sample, out,
        replacements={
            "texts": [{"slide_index": 0, "match": "Tester", "new_text": "Foo"}],
        },
        inspect=True,
    )
    assert not out.exists()
    assert result["written"] is False
    assert "plan" in result


def test_missing_sample_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        wp.clone_and_replace(tmp_path / "missing.pptx", tmp_path / "out.pptx", {})


def test_paragraphs_schema_preserves_per_paragraph_format(fixtures_dir: Path, tmp_path: Path):
    """生成后的每一段，其 rPr.b 与 pPr 的 buChar/buAutoNum 必须与请求的 type 对应模板一致。"""
    from lxml import etree
    from pptx import Presentation as _Presentation

    NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    A = f"{{{NS_A}}}"

    sample = fixtures_dir / "pptx" / "multi_format.pptx"
    out = tmp_path / "out.pptx"
    wp.clone_and_replace(
        sample, out,
        replacements={
            "texts": [{
                "slide_index": 0,
                "shape_name": "MultiFormatBox",
                "paragraphs": [
                    {"type": "heading", "text": "新标题1"},
                    {"type": "bullet", "text": "新要点1"},
                    {"type": "bullet", "text": "新要点2"},
                    {"type": "empty"},
                    {"type": "numbered", "text": "新编号1"},
                ],
            }],
        },
    )
    prs = _Presentation(str(out))
    shape = next(s for s in prs.slides[0].shapes if s.name == "MultiFormatBox")
    paras = list(shape.text_frame.paragraphs)
    assert len(paras) == 5

    def _bold(p):
        rs = p._p.findall(f"{A}r")
        if not rs:
            return None
        rPr = rs[0].find(f"{A}rPr")
        return rPr.get("b") if rPr is not None else None

    def _bu(p, tag):
        pPr = p._p.find(f"{A}pPr")
        return pPr.find(f"{A}{tag}") if pPr is not None else None

    # heading
    assert _bold(paras[0]) == "1"
    assert paras[0].text == "新标题1"
    # bullet 1
    assert _bold(paras[1]) is None
    assert _bu(paras[1], "buChar") is not None
    assert paras[1].text == "新要点1"
    # bullet 2 — 复用同一个 bullet 模板
    assert _bu(paras[2], "buChar") is not None
    assert paras[2].text == "新要点2"
    # empty
    assert paras[3]._p.findall(f"{A}r") == []
    # numbered
    assert _bu(paras[4], "buAutoNum") is not None
    assert paras[4].text == "新编号1"


def test_paragraphs_schema_unknown_type_falls_back_with_warning(fixtures_dir: Path, tmp_path: Path):
    sample = fixtures_dir / "pptx" / "multi_format.pptx"
    out = tmp_path / "out.pptx"
    result = wp.clone_and_replace(
        sample, out,
        replacements={
            "texts": [{
                "slide_index": 0,
                "shape_name": "MultiFormatBox",
                "paragraphs": [
                    {"type": "callout", "text": "这是个未识别类型"},
                ],
            }],
        },
    )
    # 用 fallback（首段，即 heading 模板）
    assert any("WARN" in line and "callout" in line for line in result["plan"])


def test_paragraphs_schema_default_shape(fixtures_dir: Path, tmp_path: Path):
    """不指定 shape_name 时使用 slide 上第一个有 text_frame 的 shape。"""
    sample = fixtures_dir / "pptx" / "multi_format.pptx"
    out = tmp_path / "out.pptx"
    wp.clone_and_replace(
        sample, out,
        replacements={
            "texts": [{
                "slide_index": 0,
                "paragraphs": [
                    {"type": "heading", "text": "无 shape_name 也能工作"},
                ],
            }],
        },
    )
    from pptx import Presentation as _P
    prs = _P(str(out))
    shape = next(s for s in prs.slides[0].shapes if s.has_text_frame)
    assert "无 shape_name 也能工作" in shape.text_frame.text
