# skill/tests/test_xlsx_to_md.py
from pathlib import Path

import pytest

from scripts import xlsx_to_md as x2m


def test_sales_xlsx_renders_table(fixtures_dir: Path):
    md = x2m.xlsx_to_markdown(fixtures_dir / "xlsx" / "sales.xlsx")
    assert "## Sales" in md
    assert "| 日期 | 销售额 | 退款 |" in md
    assert "| 2026-04-20 | 1200 | 50 |" in md


def test_multi_sheet_renders_each_as_section(fixtures_dir: Path):
    md = x2m.xlsx_to_markdown(fixtures_dir / "xlsx" / "multi_sheet.xlsx")
    assert "## ProductA" in md
    assert "## ProductB" in md
    assert "DAU" in md


def test_empty_workbook_returns_note(fixtures_dir: Path):
    md = x2m.xlsx_to_markdown(fixtures_dir / "xlsx" / "empty.xlsx")
    assert "(empty)" in md.lower() or "（空）" in md


def test_max_rows_truncates(fixtures_dir: Path):
    md = x2m.xlsx_to_markdown(fixtures_dir / "xlsx" / "sales.xlsx", max_rows=3)
    # 应该显示截断提示
    assert "truncated" in md.lower() or "截断" in md or "..." in md


def test_missing_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        x2m.xlsx_to_markdown(tmp_path / "missing.xlsx")


def test_cell_pipe_is_escaped():
    rendered = x2m._render_sheet("S", [["h1", "h2"], ["a|b", "c"]], max_rows=10)
    assert "| a\\|b | c |" in rendered


def test_cell_newline_is_replaced():
    rendered = x2m._render_sheet("S", [["h"], ["line1\nline2"]], max_rows=10)
    # newline must not appear inside the data row
    data_lines = [ln for ln in rendered.splitlines() if ln.startswith("| line")]
    assert len(data_lines) == 1
    assert "line1 line2" in data_lines[0]
