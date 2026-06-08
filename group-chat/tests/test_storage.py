import json

from storage import read_json_by_id, read_markdown_by_id


def test_read_json_by_id(tmp_path):
    data = {"topic": "测试"}
    (tmp_path / "sample.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = read_json_by_id(tmp_path, "sample")
    assert result == data


def test_read_json_uses_utf8(tmp_path):
    data = {"topic": "中文"}
    (tmp_path / "sample.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = read_json_by_id(tmp_path, "sample")
    assert result["topic"] == "中文"


def test_read_markdown_by_id(tmp_path):
    content = "# Test\n中文内容"
    (tmp_path / "sample.md").write_text(content, encoding="utf-8")
    result = read_markdown_by_id(tmp_path, "sample")
    assert result == content
