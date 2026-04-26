# skill/tests/test_read_pptx.py
from pathlib import Path

import pytest

from scripts import read_pptx as rp


def test_read_pptx_returns_slide_count(fixtures_dir: Path):
    result = rp.read_pptx_structure(fixtures_dir / "pptx" / "sample.pptx")
    assert result["slide_count"] == 3


def test_read_pptx_lists_charts(fixtures_dir: Path):
    result = rp.read_pptx_structure(fixtures_dir / "pptx" / "sample.pptx")
    charts = result["charts"]
    assert len(charts) == 1
    assert charts[0]["slide_index"] == 1  # 0-indexed, second slide
    assert "销售额" in charts[0]["series"][0]
    assert charts[0]["categories"] == ["Mon", "Tue", "Wed", "Thu", "Fri"]


def test_read_pptx_lists_tables(fixtures_dir: Path):
    result = rp.read_pptx_structure(fixtures_dir / "pptx" / "sample.pptx")
    tables = result["tables"]
    assert len(tables) == 1
    assert tables[0]["rows"] == 3
    assert tables[0]["cols"] == 2


def test_read_pptx_lists_text_placeholders(fixtures_dir: Path):
    result = rp.read_pptx_structure(fixtures_dir / "pptx" / "sample.pptx")
    texts = result["text_placeholders"]
    # title text from slide 1 should be there
    found_titles = [t["text"] for t in texts if "周报样例" in t["text"]]
    assert len(found_titles) >= 1


def test_read_pptx_missing_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        rp.read_pptx_structure(tmp_path / "missing.pptx")


def test_inspect_textframe_types_lists_all_types(fixtures_dir: Path):
    info = rp.inspect_textframe_types(
        fixtures_dir / "pptx" / "multi_format.pptx",
        slide_index=0,
        shape_name="MultiFormatBox",
    )
    assert info["shape_name"] == "MultiFormatBox"
    types = {t["type"]: t for t in info["types"]}
    assert "heading" in types
    assert "bullet" in types
    assert "empty" in types
    assert "numbered" in types
    assert types["heading"]["example"] == "标题示例"


def test_inspect_textframe_types_missing_shape_raises(fixtures_dir: Path):
    with pytest.raises(ValueError):
        rp.inspect_textframe_types(
            fixtures_dir / "pptx" / "multi_format.pptx",
            slide_index=0,
            shape_name="DoesNotExist",
        )
