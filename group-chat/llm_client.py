import time
from collections.abc import AsyncIterator

from openai import AsyncOpenAI, OpenAI

from debug_log import log as debug_log
from models import ModelConfig
from security_utils import mask_secret


class ModelConnectionError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False):
        self.code = code
        self.message = message
        self.retryable = retryable
        super().__init__(message)


def sanitize_model_error(exc: Exception, api_key: str = "") -> str:
    message = str(exc)
    if api_key:
        message = message.replace(api_key, mask_secret(api_key))
    return message


def build_client(config: ModelConfig) -> OpenAI:
    return OpenAI(api_key=config.api_key, base_url=config.base_url or None, timeout=config.timeout_seconds)


def build_async_client(config: ModelConfig) -> AsyncOpenAI:
    return AsyncOpenAI(api_key=config.api_key, base_url=config.base_url or None, timeout=config.timeout_seconds)


def test_model_connection(config: ModelConfig) -> dict:
    started = time.perf_counter()
    try:
        client = build_client(config)
        client.chat.completions.create(
            model=config.model_id,
            messages=[{"role": "user", "content": "请只回复 OK"}],
            temperature=0,
            max_tokens=8,
        )
        return {
            "ok": True,
            "provider_name": config.provider_name,
            "model_id": config.model_id,
            "latency_ms": int((time.perf_counter() - started) * 1000),
            "message": "连接成功",
        }
    except Exception as exc:
        raise ModelConnectionError("MODEL_TEST_FAILED", sanitize_model_error(exc, config.api_key), True) from exc


async def generate_chat_completion(config: ModelConfig, prompt: str, system_message: str = "") -> str:
    if not config or not config.api_key or not config.model_id:
        raise ModelConnectionError("MODEL_CONFIG_MISSING", "未配置可用模型，无法生成真实新发言", False)
    try:
        client = build_async_client(config)
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        # ===== DEBUG: 记录发送给 LLM 的完整 system prompt =====
        debug_log("LLM 请求 - Model: " + config.model_id, "")
        if system_message:
            debug_log("System Message ({:d} chars)".format(len(system_message)),
                      system_message, max_len=800)
        debug_log("User Prompt ({:d} chars)".format(len(prompt)), prompt)

        kwargs: dict = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
        }
        if config.enable_thinking:
            kwargs["reasoning_effort"] = "high"
            kwargs["extra_body"] = {"thinking": {"type": "enabled"}}

        response = await client.chat.completions.create(**kwargs)
        raw = response.choices[0].message.content or ""

        # ===== DEBUG: 记录 LLM 原始返回 =====
        debug_log("LLM 原始返回 ({:d} chars)".format(len(raw)), raw)

        return raw
    except ModelConnectionError:
        raise
    except Exception as exc:
        raise ModelConnectionError("MODEL_CALL_FAILED", sanitize_model_error(exc, config.api_key), True) from exc


async def stream_chat_completion(config: ModelConfig, prompt: str, system_message: str = "") -> AsyncIterator[str]:
    if not config or not config.api_key or not config.model_id:
        raise ModelConnectionError("MODEL_CONFIG_MISSING", "未配置可用模型，无法生成真实新发言", False)
    try:
        client = build_async_client(config)
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        # ===== DEBUG: 记录流式请求的 prompt =====
        debug_log("LLM 流式请求 - Model: " + config.model_id, "")
        if system_message:
            debug_log("System Message ({:d} chars)".format(len(system_message)),
                      system_message, max_len=800)
        debug_log("User Prompt ({:d} chars)".format(len(prompt)), prompt)

        kwargs: dict = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "stream": True,
        }
        if config.enable_thinking:
            kwargs["reasoning_effort"] = "high"
            kwargs["extra_body"] = {"thinking": {"type": "enabled"}}

        stream = await client.chat.completions.create(**kwargs)
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            # 思考过程 token（DeepSeek thinking 模式）
            if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                yield ("thinking", delta.reasoning_content)
            elif delta.content:
                yield ("content", delta.content)
    except ModelConnectionError:
        raise
    except Exception as exc:
        raise ModelConnectionError("MODEL_STREAM_FAILED", sanitize_model_error(exc, config.api_key), True) from exc
