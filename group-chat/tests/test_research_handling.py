import pytest

from research_tracker import ResearchState, extract_research_requests, format_research_not_available


def test_extract_research_request_from_speech():
    speech_response = {
        "content": "我需要数据支撑",
        "mental_models_used": ["第一性原理"],
        "changed_position": False,
        "position_summary": "需要数据",
        "research_request": {
            "question": "独立开发者月收入中位数？",
            "context": "讨论独立收入可行性",
            "urgency": "high",
        },
    }
    requests = extract_research_requests([speech_response])
    assert len(requests) == 1
    assert requests[0]["question"] == "独立开发者月收入中位数？"


def test_extract_returns_empty_for_null_research_request():
    speech_response = {
        "content": "我认为关键是定义问题",
        "mental_models_used": ["第一性原理"],
        "changed_position": False,
        "position_summary": "定义问题",
        "research_request": None,
    }
    requests = extract_research_requests([speech_response])
    assert requests == []


def test_format_research_not_available_returns_explicit_failure():
    result = format_research_not_available("独立开发者月收入中位数？", "张一鸣")
    assert "未启用" in result or "不可用" in result
    assert "独立开发者月收入中位数" in result


def test_research_state_records_pending_request():
    state = ResearchState()
    state.add_request("独立开发者月收入中位数？", "张一鸣", "high")
    assert len(state.requests) == 1
    assert state.requests[0]["status"] == "pending"
