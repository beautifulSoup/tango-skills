"""共享 pytest fixtures."""
import json
from pathlib import Path

import pytest


@pytest.fixture
def tmp_reports(tmp_path: Path) -> Path:
    """提供一个临时 reports/ 目录，结构与设计文档一致。"""
    reports = tmp_path / "reports"
    for sub in [
        "daily/2026/04",
        "weekly/2026",
        "monthly/2026",
        "templates/daily",
        "templates/weekly",
        "templates/monthly",
        "templates/emails/daily",
        "templates/emails/weekly",
        "templates/emails/monthly",
    ]:
        (reports / sub).mkdir(parents=True, exist_ok=True)
    return reports


@pytest.fixture
def sample_config() -> dict:
    """完整的 .report-config.json 示例。"""
    return {
        "smtp": {
            "host": "smtp.gmail.com",
            "port": 465,
            "use_ssl": True,
            "username": "you@example.com",
            "password": "app-pass",
            "from_name": "Tester",
        },
        "recipients": {
            "daily": {"to": ["self@example.com"], "cc": []},
            "weekly": {"to": ["boss@example.com"], "cc": ["team@example.com"]},
            "monthly": {"to": ["boss@example.com"], "cc": []},
        },
        "week": {"iso_week": True, "first_day": "monday"},
    }


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    """指向 tests/fixtures/ 目录。"""
    return FIXTURES_DIR
