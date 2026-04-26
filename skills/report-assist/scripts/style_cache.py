"""风格缓存 .report-style-cache.md 的读写与失效检测。

文件格式：
    ---
    last_analyzed: 2026-04-22T14:30:00
    sources:
      daily:
        - { path: "...", mtime: 1745300000 }
    ---
    （body 是 markdown 章节描述）
"""
from __future__ import annotations

from pathlib import Path

import yaml

CACHE_FILENAME = ".report-style-cache.md"
FRONTMATTER_DELIM = "---"


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """切分 frontmatter (YAML) 与 body。无 frontmatter 时返回 ({}, content)。"""
    lines = content.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_DELIM:
        return {}, content
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == FRONTMATTER_DELIM:
            end_idx = i
            break
    if end_idx == -1:
        return {}, content
    yaml_text = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :])
    meta = yaml.safe_load(yaml_text) or {}
    if not isinstance(meta, dict):
        meta = {}
    return meta, body


def serialize_frontmatter(metadata: dict, body: str) -> str:
    """把 metadata + body 组装成 frontmatter markdown 字符串。"""
    yaml_text = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).strip()
    return f"{FRONTMATTER_DELIM}\n{yaml_text}\n{FRONTMATTER_DELIM}\n{body}"


def load_cache(reports_dir: Path) -> tuple[dict, str]:
    """读缓存。文件不存在返回 ({}, "")。"""
    path = reports_dir / CACHE_FILENAME
    if not path.exists():
        return {}, ""
    return parse_frontmatter(path.read_text(encoding="utf-8"))


def save_cache(reports_dir: Path, metadata: dict, body: str) -> None:
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / CACHE_FILENAME
    path.write_text(serialize_frontmatter(metadata, body), encoding="utf-8")


def is_cache_valid(reports_dir: Path, report_type: str, samples_dir: Path) -> bool:
    """缓存有效条件：缓存存在 + 该 type 的 sources 与 samples_dir 当前文件清单/mtime 完全一致。"""
    metadata, _ = load_cache(reports_dir)
    sources_for_type = (metadata.get("sources") or {}).get(report_type) or []
    if not sources_for_type:
        return False
    cached_map = {item["path"]: int(item["mtime"]) for item in sources_for_type}
    if not samples_dir.exists():
        return False
    current_files = sorted(p for p in samples_dir.iterdir() if p.is_file())
    current_map = {str(p): int(p.stat().st_mtime) for p in current_files}
    return cached_map == current_map
