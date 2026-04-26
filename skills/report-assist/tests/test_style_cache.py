import time
from pathlib import Path

import pytest

from scripts import style_cache as sc


# ---------- parse / serialize frontmatter ----------
def test_parse_frontmatter_basic():
    content = "---\nkey: value\nnum: 42\n---\n# Body\ncontent here"
    meta, body = sc.parse_frontmatter(content)
    assert meta == {"key": "value", "num": 42}
    assert body.startswith("# Body")


def test_parse_frontmatter_no_frontmatter_returns_empty():
    meta, body = sc.parse_frontmatter("# Just body")
    assert meta == {}
    assert body == "# Just body"


def test_serialize_roundtrip():
    meta = {"a": 1, "b": "x"}
    body = "## Section\nstuff"
    serialized = sc.serialize_frontmatter(meta, body)
    re_meta, re_body = sc.parse_frontmatter(serialized)
    assert re_meta == meta
    assert re_body.strip() == body.strip()


# ---------- load / save cache ----------
def test_load_cache_missing_returns_empty(tmp_reports: Path):
    meta, body = sc.load_cache(tmp_reports)
    assert meta == {}
    assert body == ""


def test_save_then_load_cache(tmp_reports: Path):
    meta = {"last_analyzed": "2026-04-22T14:30:00"}
    body = "## Daily\n- 章节: A / B"
    sc.save_cache(tmp_reports, meta, body)
    loaded_meta, loaded_body = sc.load_cache(tmp_reports)
    assert loaded_meta == meta
    assert "A / B" in loaded_body


# ---------- is_cache_valid ----------
def _write_sample(samples_dir: Path, name: str, content: str = "x") -> Path:
    samples_dir.mkdir(parents=True, exist_ok=True)
    f = samples_dir / name
    f.write_text(content)
    return f


def test_is_cache_valid_no_cache(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    _write_sample(samples, "a.md")
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is False


def test_is_cache_valid_no_samples_no_cache(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    samples.mkdir(parents=True, exist_ok=True)
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is False


def test_is_cache_valid_matching_mtime(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    f = _write_sample(samples, "a.md")
    mtime = int(f.stat().st_mtime)
    sc.save_cache(
        tmp_reports,
        {"sources": {"daily": [{"path": str(f), "mtime": mtime}]}},
        "## Daily\n- ok",
    )
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is True


def test_is_cache_valid_changed_mtime(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    f = _write_sample(samples, "a.md")
    sc.save_cache(
        tmp_reports,
        {"sources": {"daily": [{"path": str(f), "mtime": 0}]}},  # 旧 mtime
        "## Daily\n",
    )
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is False


def test_is_cache_valid_new_sample_added(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    f1 = _write_sample(samples, "a.md")
    sc.save_cache(
        tmp_reports,
        {"sources": {"daily": [{"path": str(f1), "mtime": int(f1.stat().st_mtime)}]}},
        "## Daily\n",
    )
    # 用户加了新样例
    _write_sample(samples, "b.md")
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is False


def test_is_cache_valid_sample_deleted(tmp_reports: Path):
    samples = tmp_reports / "templates" / "daily"
    f = _write_sample(samples, "a.md")
    sc.save_cache(
        tmp_reports,
        {"sources": {"daily": [{"path": str(f), "mtime": int(f.stat().st_mtime)}]}},
        "## Daily\n",
    )
    f.unlink()
    assert sc.is_cache_valid(tmp_reports, "daily", samples) is False
