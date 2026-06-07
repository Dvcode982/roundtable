import pytest

from models import StartChatRequest
from session_service import validate_start_request


def test_validate_start_request_rejects_empty_topic():
    request = StartChatRequest(topic=" ", characters=["费曼", "Naval"])

    with pytest.raises(ValueError, match="主题不能为空"):
        validate_start_request(request)


def test_validate_start_request_rejects_single_character():
    request = StartChatRequest(topic="测试主题", characters=["费曼"])

    with pytest.raises(ValueError, match="至少选择 2 个角色"):
        validate_start_request(request)


def test_validate_start_request_accepts_valid_payload():
    request = StartChatRequest(topic="测试主题", characters=["费曼", "Naval"])

    validate_start_request(request)
