import json
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from config import list_characters
from debug_log import log as debug_log
from llm_client import ModelConnectionError, generate_chat_completion, stream_chat_completion
from models import ModelConfig, StartChatRequest
from orchestrator import GroupChatOrchestrator, ROUND_PROMPTS
from pydantic import BaseModel, ValidationError

# ============================================================
# 角色发言解析（原 response_validator.py）
# ============================================================

class CharacterResponse(BaseModel):
    content: str


class ResponseValidationError(Exception):
    pass


def parse_character_response(raw: str | dict) -> CharacterResponse:
    if isinstance(raw, str):
        try:
            m = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', raw, re.DOTALL)
            if m:
                raw = m.group(1).strip()
            start = raw.find('{')
            end = raw.rfind('}')
            if start != -1 and end > start:
                raw = raw[start:end + 1]
            data = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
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

# ============================================================

# 角色 Agent 协议文本（加载一次，全局复用）
_PROTOCOL_PATH = Path(__file__).parent / "character-agent-protocol.md"
_AGENT_PROTOCOL = _PROTOCOL_PATH.read_text(encoding="utf-8") if _PROTOCOL_PATH.exists() else ""


@dataclass
class SessionRuntime:
    session_id: str
    orchestrator: GroupChatOrchestrator
    model_config: ModelConfig | None
    selected_mental_models: dict[str, list[str]] = field(default_factory=dict)
    status: str = "setup"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    extension_rounds: int = 0


active_sessions: dict[str, SessionRuntime] = {}


def validate_start_request(request: StartChatRequest) -> None:
    if not request.topic.strip():
        raise ValueError("主题不能为空")
    if len(request.characters) < 2:
        raise ValueError("至少选择 2 个角色")


def create_session(request: StartChatRequest) -> SessionRuntime:
    validate_start_request(request)
    session_id = str(uuid4())
    orchestrator = GroupChatOrchestrator(topic=request.topic.strip(), characters=request.characters)
    orchestrator.state.max_rounds = request.max_rounds
    if not orchestrator.setup():
        available = [c.name for c in list_characters()]
        raise ValueError(f"部分角色无效。可用角色: {available}")
    runtime = SessionRuntime(
        session_id=session_id,
        orchestrator=orchestrator,
        model_config=request.runtime_model_config,
        selected_mental_models=request.selected_mental_models,
    )
    active_sessions[session_id] = runtime
    return runtime


def get_runtime(session_id: str) -> SessionRuntime:
    runtime = active_sessions.get(session_id)
    if not runtime:
        raise KeyError("会话不存在或已过期")
    return runtime


def speech_to_dict(speech) -> dict:
    return {
        "round": speech.round_num,
        "speaker": speech.speaker,
        "content": speech.content,
        "timestamp": speech.timestamp,
    }


def runtime_status(runtime: SessionRuntime) -> dict:
    orch = runtime.orchestrator
    converged, _ = orch.check_convergence()
    return {
        "session_id": runtime.session_id,
        "topic": orch.state.topic,
        "characters": orch.state.characters,
        "speaking_order": orch.speaking_order,
        "current_round": orch.state.rounds_completed,
        "max_rounds": orch.state.max_rounds,
        "status": "converged" if converged else runtime.status,
        "speeches": [speech_to_dict(s) for s in orch.state.speeches],
        "speeches_count": len(orch.state.speeches),
        "created_at": runtime.created_at,
        "updated_at": runtime.updated_at,
    }


def sse_event(event: dict) -> str:
    return "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"


def build_system_message(runtime: SessionRuntime, speaker: str, round_num: int) -> str:
    char = runtime.orchestrator.characters.get(speaker)
    skill_text = ''
    if char and char.skill_path.exists():
        try:
            skill_text = char.skill_path.read_text(encoding='utf-8').strip()
        except Exception:
            pass
    protocol_block = _AGENT_PROTOCOL
    dna_hint = f"你的表达风格：{char.style_brief}" if char and char.style_brief else ""

    return (
        # Layer 1: 身份 + 上下文（开头，设定角色）
        f"你是 {speaker}。你正在参与一场群聊讨论，主题是「{runtime.orchestrator.state.topic}」。"
        f"这是第 {round_num} 轮。\n"
        f"重要：你不是在模仿{speaker}的名言或语气。你是用他的思维框架——他拆解问题的独特角度、"
        f"他做决策的底层逻辑——来思考眼前这个具体主题。不要引用名言，用思维框架得出你自己的结论。\n"
        f"{dna_hint}\n\n"
        # Layer 2: 参考材料（中间，较长但非关键）
        f"---\n\n"
        f"{protocol_block}\n\n"
        f"---\n\n"
        f"{skill_text}\n\n"
        # Layer 3: 输出要求（结尾，注意力最高点，必须遵守）
        f"【输出要求】只返回以下 JSON，不要添加任何其他内容：\n"
        f'{{"content": "你的发言内容"}}'
    )


async def _generate_round_summary(runtime: SessionRuntime, round_num: int):
    """生成一轮讨论的白板更新，存入 orchestrator 状态。"""
    orch = runtime.orchestrator
    try:
        prompt = orch.build_round_summary_prompt(round_num)
        raw = await generate_chat_completion(runtime.model_config, prompt)
        # 解析 JSON 白板
        data = json.loads(raw) if raw.strip().startswith('{') else {}
        if isinstance(data, dict):
            if data.get("consensus"):
                orch.state.blackboard["consensus"] = data["consensus"]
            if data.get("disagreements"):
                orch.state.blackboard["disagreements"] = data["disagreements"]
            if data.get("abstract"):
                orch.state.blackboard["round_abstracts"].append(data["abstract"])
    except Exception:
        pass


async def _generate_host_summary(runtime: SessionRuntime):
    """生成最终主持总结，存入 orchestrator 状态。"""
    orch = runtime.orchestrator
    try:
        prompt = orch.build_host_summary_prompt()
        raw = await generate_chat_completion(runtime.model_config, prompt)
        if raw.strip():
            orch.state.host_summary = raw.strip()
    except Exception:
        pass


async def _maybe_supplement(
    runtime: SessionRuntime,
    speaker: str,
    speech_content: str,
    round_num: int,
) -> dict | None:
    """Rounds 2-5：如果有角色被点名，给一次简短补充回应机会。"""
    if round_num < 2:
        return None
    orch = runtime.orchestrator
    # 检查发言是否提到了其他角色
    targets = [n for n in orch.speaking_order if n != speaker and n in speech_content]
    if not targets:
        return None
    target = targets[0]
    supplement_prompt = orch.build_supplement_prompt(target, speaker, speech_content[:200])
    try:
        raw = await generate_chat_completion(
            runtime.model_config,
            supplement_prompt,
            build_system_message(runtime, target, round_num),
        )
        parsed = parse_character_response(raw)
        # ===== DEBUG: 补充回应 =====
        debug_log("补充回应 - {} -> {}".format(speaker, target),
                  parsed.content[:100] if parsed.content else "(空)")
        if parsed.content.strip():
            orch.handle_response(round_num, target, parsed.model_dump())
            return speech_to_dict(orch.state.speeches[-1])
    except Exception:
        pass
    return None


async def generate_next_round(runtime: SessionRuntime, model_config: ModelConfig | None = None) -> dict:
    if model_config and model_config.api_key and model_config.model_id:
        runtime.model_config = model_config
    orch = runtime.orchestrator
    next_round = orch.state.rounds_completed + 1
    if next_round > orch.state.max_rounds:
        return {"status": "max_rounds_reached", "round": orch.state.rounds_completed, "new_speeches": []}
    new_speeches = []
    errors = []
    runtime.status = "running"
    for index, speaker in enumerate(orch.speaking_order, 1):
        prompt = orch.build_prompt(next_round, index)
        parsed = None
        try:
            raw = await generate_chat_completion(runtime.model_config, prompt, build_system_message(runtime, speaker, next_round))
            parsed = parse_character_response(raw)
            # ===== DEBUG: 记录解析后的结构化响应 =====
            debug_log("解析后响应 - {} Round {}".format(speaker, next_round),
                      "content ({:d} chars): {}".format(
                          len(parsed.content), parsed.content[:200]))
            orch.handle_response(next_round, speaker, parsed.model_dump())
            new_speeches.append(speech_to_dict(orch.state.speeches[-1]))
        except (ModelConnectionError, ResponseValidationError) as exc:
            errors.append({"speaker": speaker, "error": str(exc)})
        # 补充回应（Rounds 2-5）
        if parsed:
            supplement = await _maybe_supplement(runtime, speaker, parsed.content, next_round)
            if supplement:
                supplement["is_supplement"] = True
                new_speeches.append(supplement)
    orch.state.rounds_completed = next_round
    runtime.updated_at = datetime.now().isoformat()
    if next_round >= orch.state.max_rounds:
        try:
            orch.save_log()
        except Exception:
            pass
    converged, reason = orch.check_convergence()
    if converged:
        runtime.status = "converged"
    return {"round": next_round, "new_speeches": new_speeches, "errors": errors, "converged": converged, "convergence_reason": reason if converged else ""}


async def stream_session(runtime: SessionRuntime, model_config: ModelConfig | None = None) -> AsyncIterator[str]:
    if model_config and model_config.api_key and model_config.model_id:
        runtime.model_config = model_config
    orch = runtime.orchestrator
    next_round = orch.state.rounds_completed + 1
    if next_round > orch.state.max_rounds:
        yield sse_event({"type": "session_converged", "session_id": runtime.session_id, "reason": "达到最大轮数"})
        return
    runtime.status = "running"
    yield sse_event({"type": "round_started", "session_id": runtime.session_id, "round": next_round, "title": ROUND_PROMPTS[next_round]["title"]})
    for index, speaker in enumerate(orch.speaking_order, 1):
        yield sse_event({"type": "speaker_started", "session_id": runtime.session_id, "round": next_round, "speaker": speaker})
        for stage in ["正在读取角色 Skill", "正在分析前序发言", "正在调用心智模型", "正在生成发言"]:
            yield sse_event({"type": "thinking", "session_id": runtime.session_id, "speaker": speaker, "stage": stage})
        prompt = orch.build_prompt(next_round, index)
        raw_buffer = ""
        json_stripped = False
        try:
            async for token_type, token in stream_chat_completion(runtime.model_config, prompt, build_system_message(runtime, speaker, next_round)):
                if token_type == "thinking":
                    yield sse_event({"type": "thinking_token", "session_id": runtime.session_id, "speaker": speaker, "content": token})
                else:
                    raw_buffer += token
                    # 流式输出时剥离 JSON 包装 {"content":" ... "}，前端只看到纯文本
                    display = token
                    if not json_stripped and len(raw_buffer) >= 13 and raw_buffer.startswith('{"content":"'):
                        json_stripped = True
                        display = raw_buffer[12:]  # 跳过前缀，从内容开始
                    if display:
                        yield sse_event({"type": "token", "session_id": runtime.session_id, "speaker": speaker, "content": display})
            parsed = parse_character_response(raw_buffer)
            # ===== DEBUG: 记录流式完成后解析结果 =====
            debug_log("流式完成 - {} Round {}".format(speaker, next_round),
                      "原始返回 ({:d} chars):\n{}\n\n解析后: content={:d}chars".format(
                          len(raw_buffer), raw_buffer[:500], len(parsed.content)))
            orch.handle_response(next_round, speaker, parsed.model_dump())
            speech = speech_to_dict(orch.state.speeches[-1])
            yield sse_event({"type": "speech_completed", "session_id": runtime.session_id, "speech": speech})
        except (ModelConnectionError, ResponseValidationError) as exc:
            yield sse_event({"type": "error", "session_id": runtime.session_id, "speaker": speaker, "message": str(exc), "retryable": True})
    orch.state.rounds_completed = next_round
    runtime.updated_at = datetime.now().isoformat()
    if next_round >= orch.state.max_rounds:
        try:
            orch.save_log()
        except Exception:
            pass
    # 生成本轮摘要 + 最终主持总结
    await _generate_round_summary(runtime, next_round)
    if next_round >= orch.state.max_rounds:
        await _generate_host_summary(runtime)
    yield sse_event({"type": "round_completed", "session_id": runtime.session_id, "round": next_round})
    converged, reason = orch.check_convergence()
    if converged:
        runtime.status = "converged"
        yield sse_event({"type": "session_converged", "session_id": runtime.session_id, "reason": reason})


async def append_question_to_session(runtime: SessionRuntime, question: str, target_characters: list[str]) -> dict:
    if not question.strip():
        raise ValueError("追加问题不能为空")
    runtime.extension_rounds += 1
    round_label = f"E{runtime.extension_rounds}"
    runtime.orchestrator.state.key_insights.append(f"追加问题 {round_label}: {question.strip()}")
    runtime.updated_at = datetime.now().isoformat()
    return {"status": "appended", "round_label": round_label, "question": question.strip(), "target_characters": target_characters}


async def add_characters_to_session(runtime: SessionRuntime, characters: list[str]) -> dict:
    if not characters:
        raise ValueError("新增角色不能为空")
    added = []
    for name in characters:
        if name not in runtime.orchestrator.state.characters:
            runtime.orchestrator.state.characters.append(name)
            added.append(name)
    if added:
        runtime.orchestrator.setup()
    runtime.updated_at = datetime.now().isoformat()
    return {"status": "characters_added", "characters": added, "speaking_order": runtime.orchestrator.speaking_order}
