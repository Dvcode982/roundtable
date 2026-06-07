from pathlib import Path

import pytest

from security_utils import ensure_child_path, mask_secret, validate_safe_id


def test_mask_secret_keeps_prefix_and_suffix():
    assert mask_secret("sk-abcdefghijklmnopqrstuvwxyz") == "sk-***wxyz"


def test_mask_secret_handles_short_values():
    assert mask_secret("abc") == "***"


def test_validate_safe_id_accepts_chinese_and_dash():
    assert validate_safe_id("report_测试-01") == "report_测试-01"


def test_validate_safe_id_rejects_path_traversal():
    with pytest.raises(ValueError):
        validate_safe_id("../secret")


def test_ensure_child_path_rejects_outside_path(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("x", encoding="utf-8")

    with pytest.raises(ValueError):
        ensure_child_path(base, outside)


def test_ensure_child_path_accepts_child_path(tmp_path):
    base = tmp_path / "base"
    base.mkdir()
    child = base / "child.txt"

    assert ensure_child_path(base, child) == child.resolve()
