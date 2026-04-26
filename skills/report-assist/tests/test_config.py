"""Tests for config module (SMTP inference, config I/O, .gitignore management)."""
import json
from pathlib import Path

import pytest

from scripts import config as cfg


# ---------- infer_smtp ----------
def test_infer_smtp_gmail():
    result = cfg.infer_smtp("alice@gmail.com")
    assert result == {"host": "smtp.gmail.com", "port": 465, "use_ssl": True}


def test_infer_smtp_outlook():
    result = cfg.infer_smtp("alice@outlook.com")
    assert result == {"host": "smtp.office365.com", "port": 587, "use_ssl": False}


def test_infer_smtp_qq():
    result = cfg.infer_smtp("alice@qq.com")
    assert result == {"host": "smtp.qq.com", "port": 465, "use_ssl": True}


def test_infer_smtp_163():
    assert cfg.infer_smtp("a@163.com")["host"] == "smtp.163.com"


def test_infer_smtp_126():
    assert cfg.infer_smtp("a@126.com")["host"] == "smtp.126.com"


def test_infer_smtp_foxmail_uses_qq():
    assert cfg.infer_smtp("a@foxmail.com")["host"] == "smtp.qq.com"


def test_infer_smtp_unknown_returns_none():
    assert cfg.infer_smtp("a@unknown-domain.example") is None


def test_infer_smtp_invalid_email_returns_none():
    assert cfg.infer_smtp("not-an-email") is None


# ---------- load/save_config ----------
def test_save_then_load_roundtrip(tmp_reports: Path, sample_config: dict):
    cfg.save_config(tmp_reports, sample_config)
    loaded = cfg.load_config(tmp_reports)
    assert loaded == sample_config


def test_load_config_missing_raises(tmp_reports: Path):
    with pytest.raises(FileNotFoundError):
        cfg.load_config(tmp_reports)


def test_load_config_corrupt_json_raises_with_context(tmp_reports: Path):
    (tmp_reports / ".report-config.json").write_text("{not valid json")
    with pytest.raises(cfg.ConfigError) as exc_info:
        cfg.load_config(tmp_reports)
    assert "json" in str(exc_info.value).lower()


# ---------- ensure_gitignore ----------
def test_ensure_gitignore_creates_when_missing(tmp_reports: Path):
    cfg.ensure_gitignore(tmp_reports, [".report-config.json"])
    content = (tmp_reports / ".gitignore").read_text()
    assert ".report-config.json" in content


def test_ensure_gitignore_appends_when_exists(tmp_reports: Path):
    (tmp_reports / ".gitignore").write_text("*.tmp\n")
    cfg.ensure_gitignore(tmp_reports, [".report-config.json"])
    content = (tmp_reports / ".gitignore").read_text()
    assert "*.tmp" in content
    assert ".report-config.json" in content


def test_ensure_gitignore_does_not_duplicate(tmp_reports: Path):
    (tmp_reports / ".gitignore").write_text(".report-config.json\n")
    cfg.ensure_gitignore(tmp_reports, [".report-config.json"])
    content = (tmp_reports / ".gitignore").read_text()
    assert content.count(".report-config.json") == 1
