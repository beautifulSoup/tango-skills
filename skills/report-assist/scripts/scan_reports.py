"""扫描 reports/ 目录：日报清单 / 周报清单 / 样例 / 附件分类。"""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

DAILY_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\.md$")
WEEKLY_FOLDER_RE = re.compile(r"^(\d{4})-W(\d{2})$")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


def current_iso_week(today: date | None = None) -> tuple[date, date, str]:
    """返回 (本周一, 本周日, "YYYY-WNN")。按 ISO 8601。"""
    today = today or date.today()
    iso_year, iso_week, iso_weekday = today.isocalendar()
    monday = today - timedelta(days=iso_weekday - 1)
    sunday = monday + timedelta(days=6)
    label = f"{iso_year}-W{iso_week:02d}"
    return monday, sunday, label


def scan_daily_in_range(reports_dir: Path, start: date, end: date) -> list[Path]:
    """扫描 daily/ 下所有 YYYY-MM-DD.md 文件，过滤在 [start, end] 范围内。"""
    daily_root = reports_dir / "daily"
    if not daily_root.exists():
        return []
    matched: list[Path] = []
    for path in daily_root.rglob("*.md"):
        m = DAILY_NAME_RE.match(path.name)
        if not m:
            continue
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        if start <= d <= end:
            matched.append(path)
    return sorted(matched)


def scan_weekly_in_month(reports_dir: Path, year: int, month: int) -> list[Path]:
    """扫描 weekly/ 下所有 YYYY-WNN/report.md，包含与 (year, month) 有日期重叠的周。"""
    weekly_root = reports_dir / "weekly"
    if not weekly_root.exists():
        return []
    matched: list[Path] = []
    for folder in weekly_root.rglob("*"):
        if not folder.is_dir():
            continue
        m = WEEKLY_FOLDER_RE.match(folder.name)
        if not m:
            continue
        wy, wn = int(m.group(1)), int(m.group(2))
        try:
            week_monday = date.fromisocalendar(wy, wn, 1)
        except ValueError:
            continue
        week_sunday = week_monday + timedelta(days=6)
        first_of_month = date(year, month, 1)
        if month == 12:
            first_of_next = date(year + 1, 1, 1)
        else:
            first_of_next = date(year, month + 1, 1)
        last_of_month = first_of_next - timedelta(days=1)
        if week_monday <= last_of_month and week_sunday >= first_of_month:
            report_md = folder / "report.md"
            if report_md.exists():
                matched.append(report_md)
    return sorted(matched)


def scan_attachments(folder: Path) -> dict:
    """对 folder 下文件按类型分桶。folder 不存在返回三个空列表。"""
    out = {"xlsx": [], "image": [], "other": []}
    if not folder.exists() or not folder.is_dir():
        return out
    for f in sorted(folder.iterdir()):
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        if ext == ".xlsx":
            out["xlsx"].append(f)
        elif ext in IMAGE_EXTS:
            out["image"].append(f)
        else:
            out["other"].append(f)
    return out


def scan_samples(
    reports_dir: Path,
    report_type: str,
    max_count: int = 3,
) -> list[Path]:
    """返回 templates/<report_type>/ 下最近修改的最多 max_count 个文件。"""
    folder = reports_dir / "templates" / report_type
    if not folder.exists():
        return []
    files = [f for f in folder.iterdir() if f.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:max_count]
