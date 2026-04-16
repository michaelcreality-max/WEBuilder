from __future__ import annotations

import json
import re
from pathlib import Path


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def chunk_text(text: str, size: int) -> list[str]:
    return [text[index : index + size] for index in range(0, len(text), size)]


def delimiters_balanced(source: str, pairs: list[tuple[str, str]]) -> bool:
    stack: list[str] = []
    openings = {open_char: close_char for open_char, close_char in pairs}
    closings = {close_char: open_char for open_char, close_char in pairs}
    for char in source:
        if char in openings:
            stack.append(char)
        elif char in closings:
            if not stack or stack[-1] != closings[char]:
                return False
            stack.pop()
    return not stack


def read_latest_metrics(runs_dir: Path) -> list[dict]:
    metrics_files = sorted(runs_dir.glob("*/metrics.jsonl"), reverse=True)
    if not metrics_files:
        return []
    metrics_path = metrics_files[0]
    entries: list[dict] = []
    for line in metrics_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries[-100:]

