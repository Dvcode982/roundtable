from llm_client import sanitize_model_error


def test_sanitize_model_error_masks_api_key():
    key = "sk-abcdefghijklmnopqrstuvwxyz"
    message = sanitize_model_error(Exception(f"bad key {key}"), key)

    assert key not in message
    assert "sk-***wxyz" in message
