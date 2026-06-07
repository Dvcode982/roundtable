import json

from storage import read_json_by_id, safe_slug, unique_name, write_json


def test_safe_slug_removes_unsafe_characters():
    assert safe_slug("../测试 主题!!!") == "测试_主题"


def test_unique_name_contains_session_prefix_and_suffix():
    name = unique_name("groupchat", "测试主题", ".json", "abcdef123456")

    assert name.startswith("groupchat_")
    assert "测试主题" in name
    assert name.endswith("abcdef12.json")


def test_write_and_read_json_by_id(tmp_path):
    path = write_json(tmp_path, "sample", {"topic": "测试"})
    data = read_json_by_id(tmp_path, path.stem)

    assert data == {"topic": "测试"}


def test_write_json_uses_utf8(tmp_path):
    path = write_json(tmp_path, "sample", {"topic": "中文"})
    raw = json.loads(path.read_text(encoding="utf-8"))

    assert raw["topic"] == "中文"
