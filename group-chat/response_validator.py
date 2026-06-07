import json
import re

from pydantic import BaseModel, ValidationError


class CharacterResponse(BaseModel):
    content: str


class ResponseValidationError(Exception):
    pass


def _extract_json(text: str) -> dict:
    """从 LLM 输出中提取 JSON，兼容 markdown 代码块和裸文本。"""
    # 去掉 markdown ```json...``` 包裹
    m = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if m:
        text = m.group(1).strip()
    # 尝试找第一个 { 到最后一个 } 之间的内容
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end > start:
        text = text[start:end + 1]
    return json.loads(text)


def parse_character_response(raw: str | dict) -> CharacterResponse:
    if isinstance(raw, str):
        try:
            data = _extract_json(raw)
        except (json.JSONDecodeError, ValueError):
            # 无法解析 JSON，把整段文本作为 content
            data = {"content": raw.strip()}
    else:
        data = raw

    try:
        parsed = CharacterResponse.model_validate(data)
    except ValidationError as exc:
        raise ResponseValidationError(str(exc)) from exc

    if not parsed.content.strip():
        raise ResponseValidationError("content 不能为空")
    return parsed
