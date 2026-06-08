import json
from pathlib import Path

from security_utils import ensure_child_path, validate_safe_id


def read_json_by_id(base_dir: Path, file_id: str) -> dict:
    validate_safe_id(file_id)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.json")
    return json.loads(path.read_text(encoding="utf-8"))


def read_markdown_by_id(base_dir: Path, file_id: str) -> str:
    validate_safe_id(file_id)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.md")
    return path.read_text(encoding="utf-8")
