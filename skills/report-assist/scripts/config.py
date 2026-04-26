"""SMTP 配置 / 收件人 / SMTP 推断 / .gitignore 维护。"""
from __future__ import annotations

import json
import re
from pathlib import Path

CONFIG_FILENAME = ".report-config.json"
GITIGNORE_FILENAME = ".gitignore"


class ConfigError(Exception):
    """配置文件相关错误。"""


# 邮箱后缀 → SMTP 预设
SMTP_PRESETS: dict[str, dict] = {
    "gmail.com": {"host": "smtp.gmail.com", "port": 465, "use_ssl": True},
    "outlook.com": {"host": "smtp.office365.com", "port": 587, "use_ssl": False},
    "hotmail.com": {"host": "smtp.office365.com", "port": 587, "use_ssl": False},
    "qq.com": {"host": "smtp.qq.com", "port": 465, "use_ssl": True},
    "foxmail.com": {"host": "smtp.qq.com", "port": 465, "use_ssl": True},
    "163.com": {"host": "smtp.163.com", "port": 465, "use_ssl": True},
    "126.com": {"host": "smtp.126.com", "port": 465, "use_ssl": True},
}

EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+)$")


def infer_smtp(email: str) -> dict | None:
    """根据邮箱后缀返回 SMTP 配置预设；未匹配返回 None。"""
    m = EMAIL_RE.match(email or "")
    if not m:
        return None
    domain = m.group(1).lower()
    return SMTP_PRESETS.get(domain)


def load_config(reports_dir: Path) -> dict:
    """从 reports_dir/.report-config.json 加载配置。"""
    path = reports_dir / CONFIG_FILENAME
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")
    raw = path.read_text(encoding="utf-8")
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ConfigError(
            f"{CONFIG_FILENAME} JSON 解析失败 (第 {e.lineno} 行): {e.msg}"
        ) from e


def save_config(reports_dir: Path, config: dict) -> None:
    """保存配置到 reports_dir/.report-config.json。"""
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / CONFIG_FILENAME
    path.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def ensure_gitignore(reports_dir: Path, entries: list[str]) -> None:
    """确保 .gitignore 中包含指定的每一行（不重复添加）。"""
    path = reports_dir / GITIGNORE_FILENAME
    existing_lines: list[str] = []
    if path.exists():
        existing_lines = path.read_text(encoding="utf-8").splitlines()
    existing_set = {line.strip() for line in existing_lines if line.strip()}
    new_lines = list(existing_lines)
    appended = False
    for entry in entries:
        if entry not in existing_set:
            new_lines.append(entry)
            existing_set.add(entry)
            appended = True
    if appended:
        text = "\n".join(new_lines)
        if not text.endswith("\n"):
            text += "\n"
        path.write_text(text, encoding="utf-8")
