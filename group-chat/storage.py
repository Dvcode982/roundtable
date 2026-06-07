import json
import re
from datetime import datetime
from pathlib import Path

from security_utils import ensure_child_path, validate_safe_id


def safe_slug(value: str) -> str:
    cleaned = re.sub(r"[^\w\-\u4e00-\u9fff]+", "_", value.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned[:40] or "untitled"


def unique_name(prefix: str, topic: str, suffix: str, session_id: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{stamp}_{safe_slug(topic)}_{session_id[:8]}{suffix}"


def write_json(base_dir: Path, file_id: str, data: dict) -> Path:
    validate_safe_id(file_id)
    base_dir.mkdir(parents=True, exist_ok=True)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_markdown(base_dir: Path, file_id: str, content: str) -> Path:
    validate_safe_id(file_id)
    base_dir.mkdir(parents=True, exist_ok=True)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.md")
    path.write_text(content, encoding="utf-8")
    return path


def read_json_by_id(base_dir: Path, file_id: str) -> dict:
    validate_safe_id(file_id)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.json")
    return json.loads(path.read_text(encoding="utf-8"))


def read_markdown_by_id(base_dir: Path, file_id: str) -> str:
    validate_safe_id(file_id)
    path = ensure_child_path(base_dir, base_dir / f"{file_id}.md")
    return path.read_text(encoding="utf-8")
