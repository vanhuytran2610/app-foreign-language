"""Nạp nội dung bài học từ app/seed/curriculum/<lang>/<domain>/level<N>.json.

Mỗi file là một mảng bài: [{"title", "objectives_vi", "est_minutes", "steps": [...]}, ...]
"""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def path_of(lang: str, domain: str, level: int) -> Path:
    return ROOT / lang / domain / f"level{level}.json"


def load(lang: str, domain: str, level: int) -> list[dict]:
    p = path_of(lang, domain, level)
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:  # file đang soạn dở → bỏ qua, lần seed sau sẽ nạp
        print(f"  [bỏ qua] {p.relative_to(ROOT)}: JSON chưa hợp lệ ({e})")
        return []
    return data if isinstance(data, list) else []
