import pytest

from response_validator import ResponseValidationError, parse_character_response


def test_parse_valid_character_response_from_dict():
    result = parse_character_response(
        {
            "content": "我认为关键是先定义问题。",
        }
    )
    assert result.content == "我认为关键是先定义问题。"


def test_parse_valid_character_response_from_json_string():
    result = parse_character_response(
        '{"content":"有效内容"}'
    )
    assert result.content == "有效内容"


def test_reject_empty_content():
    with pytest.raises(ResponseValidationError, match="content"):
        parse_character_response(
            {
                "content": " ",
            }
        )


def test_ignores_extra_fields():
    """旧字段传入时不应报错——向后兼容"""
    result = parse_character_response(
        {
            "content": "有效内容",
            "mental_models_used": ["第一性原理"],
            "changed_position": False,
            "position_summary": "有效立场",
            "research_request": None,
        }
    )
    assert result.content == "有效内容"
