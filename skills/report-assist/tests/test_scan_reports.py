"""Tests for scan_reports module."""
from datetime import date
from pathlib import Path

from scripts import scan_reports as sr


# ---------- current_iso_week ----------
def test_iso_week_midweek():
    start, end, label = sr.current_iso_week(today=date(2026, 4, 22))  # Wed
    assert start == date(2026, 4, 20)
    assert end == date(2026, 4, 26)
    assert label == "2026-W17"


def test_iso_week_monday_boundary():
    start, end, label = sr.current_iso_week(today=date(2026, 4, 20))  # Mon
    assert start == date(2026, 4, 20)
    assert end == date(2026, 4, 26)


def test_iso_week_sunday_boundary():
    start, end, label = sr.current_iso_week(today=date(2026, 4, 26))  # Sun
    assert start == date(2026, 4, 20)
    assert end == date(2026, 4, 26)


def test_iso_week_year_boundary():
    # 2026-01-01 is Thursday → ISO W01 of 2026
    start, end, label = sr.current_iso_week(today=date(2026, 1, 1))
    assert label == "2026-W01"


# ---------- scan_daily_in_range ----------
def _touch(p: Path, content: str = "x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return p


def test_scan_daily_in_range_finds_dates(tmp_reports: Path):
    base = tmp_reports / "daily" / "2026" / "04"
    _touch(base / "2026-04-20.md")
    _touch(base / "2026-04-22.md")
    _touch(base / "2026-04-26.md")
    _touch(base / "2026-04-27.md")  # next week, should be excluded
    files = sr.scan_daily_in_range(tmp_reports, date(2026, 4, 20), date(2026, 4, 26))
    names = sorted(f.name for f in files)
    assert names == ["2026-04-20.md", "2026-04-22.md", "2026-04-26.md"]


def test_scan_daily_skips_non_md(tmp_reports: Path):
    base = tmp_reports / "daily" / "2026" / "04"
    _touch(base / "2026-04-22.md")
    _touch(base / "2026-04-22.txt")
    _touch(base / "notes.md")  # 不是日期格式
    files = sr.scan_daily_in_range(tmp_reports, date(2026, 4, 20), date(2026, 4, 26))
    assert len(files) == 1
    assert files[0].name == "2026-04-22.md"


def test_scan_daily_empty_range(tmp_reports: Path):
    files = sr.scan_daily_in_range(tmp_reports, date(2026, 4, 20), date(2026, 4, 26))
    assert files == []


# ---------- scan_weekly_in_month ----------
def test_scan_weekly_in_month(tmp_reports: Path):
    base = tmp_reports / "weekly" / "2026"
    _touch(base / "2026-W14" / "report.md")
    _touch(base / "2026-W15" / "report.md")
    _touch(base / "2026-W16" / "report.md")
    _touch(base / "2026-W17" / "report.md")
    _touch(base / "2026-W18" / "report.md")  # next month
    files = sr.scan_weekly_in_month(tmp_reports, 2026, 4)
    names = sorted(f.parent.name for f in files)
    # April 2026: W14 starts 2026-03-30 (March), W15-W17 in April, W18 starts 2026-04-27 (April)
    # Filter rule: include week if it overlaps the month
    assert "2026-W15" in names
    assert "2026-W16" in names
    assert "2026-W17" in names


# ---------- scan_attachments ----------
def test_scan_attachments_categorizes(tmp_reports: Path):
    folder = tmp_reports / "weekly" / "2026" / "2026-W17" / "attachments"
    _touch(folder / "sales.xlsx")
    _touch(folder / "chart.png")
    _touch(folder / "notes.docx")
    result = sr.scan_attachments(folder)
    assert [p.name for p in result["xlsx"]] == ["sales.xlsx"]
    assert [p.name for p in result["image"]] == ["chart.png"]
    assert [p.name for p in result["other"]] == ["notes.docx"]


def test_scan_attachments_missing_folder_returns_empty(tmp_reports: Path):
    folder = tmp_reports / "nonexistent"
    result = sr.scan_attachments(folder)
    assert result == {"xlsx": [], "image": [], "other": []}


# ---------- scan_samples ----------
def test_scan_samples_returns_recent_first(tmp_reports: Path):
    base = tmp_reports / "templates" / "weekly"
    f1 = _touch(base / "old.md")
    f2 = _touch(base / "new.md")
    # 强制设置 mtime
    import os
    os.utime(f1, (1000, 1000))
    os.utime(f2, (2000, 2000))
    result = sr.scan_samples(tmp_reports, "weekly")
    assert result[0].name == "new.md"
    assert result[1].name == "old.md"


def test_scan_samples_caps_at_max(tmp_reports: Path):
    base = tmp_reports / "templates" / "weekly"
    for i in range(5):
        _touch(base / f"sample_{i}.md")
    result = sr.scan_samples(tmp_reports, "weekly", max_count=3)
    assert len(result) == 3
