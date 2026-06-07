import re
from pathlib import Path


SAFE_ID_RE = re.compile(r"^[\w\-\u4e00-\u9fff]+$")


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "***"
    return f"{value[:3]}***{value[-4:]}"


def contains_secret_text(text: str, secret: str) -> bool:
    return bool(secret and secret in text)


def validate_safe_id(value: str) -> str:
    if not value or not SAFE_ID_RE.match(value):
        raise ValueError("非法文件标识")
    return value


def ensure_child_path(base_dir: Path, target: Path) -> Path:
    resolved_base = base_dir.resolve()
    resolved_target = target.resolve()
    if resolved_base != resolved_target and resolved_base not in resolved_target.parents:
        raise ValueError("路径越界")
    return resolved_target
