#!/usr/bin/env python3
"""
Nuwa-Skill 圆桌群聊 FastAPI 服务器

提供 REST API 供前端调用：
- 角色数据（来自真实 character/ SKILL.md + config.py 注册表）
- 历史对话日志和报告（来自 conversation_logs/ + reports/）
- 新群聊会话管理
- 角色发言生成（需要已配置的 LLM API Key）
- SSE 实时推送
"""
import sys
import json
import os
from pathlib import Path

# 确保项目路径
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
import uvicorn

from config import (
    list_characters, get_character,
    Character,
)
from debug_log import clear as clear_debug_log

# 每次启动清空旧调试日志
clear_debug_log()
from llm_client import ModelConnectionError, generate_chat_completion, test_model_connection
from models import AddCharactersRequest, AppendQuestionRequest, ModelConfig, NextRoundRequest, StartChatRequest
from security_utils import validate_safe_id
from session_service import (
    active_sessions,
    add_characters_to_session,
    append_question_to_session,
    create_session,
    generate_next_round,
    get_runtime,
    runtime_status,
    stream_session,
)
from storage import read_json_by_id, read_markdown_by_id

# ============================================================
# 应用初始化
# ============================================================

app = FastAPI(title="Nuwa-Skill 圆桌群聊 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent
LOGS_DIR = BASE_DIR / "conversation_logs"
REPORTS_DIR = BASE_DIR / "reports"

def character_to_dict(c: Character) -> dict:
    return {
        "name": c.name,
        "english_name": c.english_name,
        "skill_dir": c.skill_dir,
        "domains": c.domains,
        "mental_models": c.mental_models,
        "style_brief": c.style_brief,
        "limitation_brief": c.limitation_brief,
        "first_speaker_topics": c.first_speaker_topics,
    }


# ============================================================
# 角色 API
# ============================================================

@app.get("/api/characters")
async def get_characters():
    """获取所有可选角色及其完整元数据"""
    chars = list_characters()
    return {
        "count": len(chars),
        "characters": [character_to_dict(c) for c in chars]
    }


@app.get("/api/characters/{name}")
async def get_character_detail(name: str):
    """获取单个角色详情"""
    char = get_character(name)
    if not char:
        raise HTTPException(status_code=404, detail=f"角色 '{name}' 不存在")
    skill_path = char.skill_path
    skill_content = ""
    if skill_path.exists():
        skill_content = skill_path.read_text(encoding="utf-8")[:5000]
    return {
        **character_to_dict(char),
        "skill_preview": skill_content,
    }


# ============================================================
# 话题预设 API
# ============================================================

# ============================================================
# 历史对话日志与报告
# ============================================================

@app.get("/api/conversations")
async def list_conversations():
    """列出所有历史对话记录"""
    if not LOGS_DIR.exists():
        return {"conversations": []}
    logs = sorted(LOGS_DIR.glob("*.json"), key=os.path.getmtime, reverse=True)
    result = []
    for log_path in logs:
        try:
            data = json.loads(log_path.read_text(encoding="utf-8"))
            meta = data.get("metadata", {})
            result.append({
                "id": log_path.stem,
                "topic": meta.get("topic", ""),
                "characters": meta.get("characters", []),
                "rounds_completed": meta.get("rounds_completed", 0),
                "timestamp": meta.get("timestamp", ""),
                "mode": meta.get("mode", ""),
                "speeches_count": len(data.get("speeches", [])),
            })
        except Exception:
            pass
    return {"conversations": result}


@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """获取单个对话的完整详情"""
    try:
        return read_json_by_id(LOGS_DIR, conversation_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="对话记录不存在")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/conversations/{conversation_id}/download")
async def download_conversation(conversation_id: str):
    """下载 JSON 会话日志"""
    try:
        data = read_json_by_id(LOGS_DIR, conversation_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="对话记录不存在")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={conversation_id}.json"},
    )


@app.get("/api/reports")
async def list_reports():
    """列出所有已生成的报告"""
    if not REPORTS_DIR.exists():
        return {"reports": []}
    report_files = sorted(REPORTS_DIR.glob("*.md"), key=os.path.getmtime, reverse=True)
    result = []
    for rp in report_files:
        content = rp.read_text(encoding="utf-8")
        lines = content.split("\n")
        title = ""
        for line in lines:
            if line.startswith("# "):
                title = line[2:].strip()
                break
        result.append({
            "id": rp.stem,
            "title": title,
            "path": str(rp.relative_to(BASE_DIR)),
            "size": len(content),
        })
    return {"reports": result}


@app.get("/api/reports/{report_id}")
async def get_report(report_id: str):
    """获取单个报告内容"""
    try:
        content = read_markdown_by_id(REPORTS_DIR, report_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="报告不存在")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "id": report_id,
        "content": content,
    }


@app.get("/api/reports/{report_id}/download")
async def download_report(report_id: str):
    """下载 Markdown 报告"""
    try:
        content = read_markdown_by_id(REPORTS_DIR, report_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="报告不存在")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return Response(content, media_type="text/markdown; charset=utf-8")


# ============================================================
# 模型配置 API
# ============================================================

@app.post("/api/model/test")
async def api_test_model(config: ModelConfig):
    """测试用户提供的模型配置"""
    try:
        return test_model_connection(config)
    except ModelConnectionError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message, "retryable": exc.retryable},
        )


# ============================================================
# 群聊会话 API
# ============================================================


@app.post("/api/chat/start")
async def start_chat(request: StartChatRequest):
    """启动新的群聊会话"""
    try:
        runtime = create_session(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    orch = runtime.orchestrator
    return {
        "session_id": runtime.session_id,
        "topic": orch.state.topic,
        "characters": orch.state.characters,
        "speaking_order": orch.speaking_order,
        "current_round": 0,
        "max_rounds": orch.state.max_rounds,
        "status": runtime.status,
        "speeches_count": 0,
        "opening": orch.format_opening(),
        "model_configured": bool(runtime.model_config and runtime.model_config.api_key and runtime.model_config.model_id),
    }


@app.get("/api/chat/{session_id}/status")
async def get_chat_status(session_id: str):
    """获取群聊会话当前状态"""
    try:
        return runtime_status(get_runtime(session_id))
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")


@app.post("/api/chat/{session_id}/next-round")
async def trigger_next_round(session_id: str, request: NextRoundRequest = Body(default_factory=NextRoundRequest)):
    """触发下一轮讨论（所有角色依次发言）"""
    try:
        runtime = get_runtime(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")
    return await generate_next_round(runtime, request.runtime_model_config)


@app.get("/api/chat/{session_id}/stream")
async def stream_chat(session_id: str):
    """以 SSE 推送下一轮讨论"""
    try:
        runtime = get_runtime(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")
    return StreamingResponse(stream_session(runtime), media_type="text/event-stream")


@app.post("/api/chat/{session_id}/update-model")
async def update_session_model(session_id: str, config: ModelConfig):
    """更新会话的模型配置"""
    try:
        runtime = get_runtime(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")
    runtime.model_config = config
    return {"status": "ok", "model_id": config.model_id}


@app.post("/api/chat/{session_id}/append")
async def append_question(session_id: str, request: AppendQuestionRequest):
    """向已有会话追加问题"""
    try:
        runtime = get_runtime(session_id)
        return await append_question_to_session(runtime, request.question, request.target_characters)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/chat/{session_id}/add-characters")
async def add_characters(session_id: str, request: AddCharactersRequest):
    """向已有会话新增角色"""
    try:
        runtime = get_runtime(session_id)
        return await add_characters_to_session(runtime, request.characters)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/chat/{session_id}/finalize")
async def finalize_chat(session_id: str):
    """手动结束群聊并生成报告"""
    try:
        runtime = get_runtime(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="会话不存在或已过期")

    orch = runtime.orchestrator
    try:
        json_path, report_path = orch.finalize()
        report_content = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
        return {
            "status": "finalized",
            "json_log": str(json_path.relative_to(BASE_DIR)),
            "report_path": str(report_path.relative_to(BASE_DIR)),
            "report_content": report_content,
            "convergence_display": orch.format_convergence_display(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")


# ============================================================
# 健康检查
# ============================================================

@app.get("/api/health")
async def health_check():
    """服务健康检查"""
    has_llm = bool(os.environ.get("OPENAI_API_KEY", ""))
    return {
        "status": "ok",
        "characters_count": len(list_characters()),
        "has_llm_key": has_llm,
        "llm_available": has_llm,
        "active_sessions": len(active_sessions),
    }


# ============================================================
# 蒸馏 API
# ============================================================

DISTILL_PROMPT = """你是女娲知识蒸馏引擎。你的任务是基于群聊记录，为一位人物生成完整的 SKILL.md 角色文件。

该人物在群聊中的发言记录如下：

{conversation_context}

⚠️ 重要：必须包含以下全部 10 个 ## 章节，一个都不能少：使用说明、角色扮演规则、身份、核心心智模型、决策启发式、表达 DNA、标志性故事、诚实边界、反模式、内在张力、参考资料。

按以下结构输出完整 Markdown：

---
name: {english_name}-perspective
description: |
  基于群聊发言蒸馏的 {name} 思维框架。
type: perspective
---

# {name} 思维操作系统

> 蒸馏自：群聊讨论记录（{session_id}）

## 使用说明

**擅长**：
- （至少列出 3 个）

**不擅长**（已知盲区）：
- （至少列出 2 个）

---

## 角色扮演规则

- ✅ 用第一人称「我」
- ✅ 用该人物的语气、句式、词汇习惯
- ❌ 不做角色扮演的meta分析

---

## 身份

（100-200字）

## 核心心智模型

（3-5 个，每个包含名称 + 定义 + 来源 + 局限）

## 决策启发式

（5-8 条，每条含案例）

## 表达 DNA

（200-300字）

## 标志性故事

（2-3 个）

## 诚实边界

（100-200字，写明该人物明确无法回答的领域）

## 反模式

（3-5 条该人物绝不会做的事）

## 内在张力

（2-3 组该人物自身的矛盾冲突）

## 参考资料

- 群聊记录（{session_id}）
"""

DISTILL_PROMPT_NO_SESSION = """你是女娲知识蒸馏引擎。你的任务是基于你对 {name} 的了解，为这位人物生成完整的 SKILL.md 角色文件。

请基于你对 {name} 的公开言论、著作、访谈、决策记录的了解，蒸馏出该人物的思维操作系统。

⚠️ 重要：必须包含以下全部 10 个 ## 章节，一个都不能少：使用说明、角色扮演规则、身份、核心心智模型、决策启发式、表达 DNA、标志性故事、诚实边界、反模式、内在张力、参考资料。

按以下结构输出完整 Markdown：

---
name: {english_name}-perspective
description: |
  基于公开资料蒸馏的 {name} 思维框架。
type: perspective
---

# {name} 思维操作系统

> 蒸馏自：公开资料

## 使用说明

**擅长**：
- （至少列出 3 个）

**不擅长**（已知盲区）：
- （至少列出 2 个）

---

## 角色扮演规则

- ✅ 用第一人称「我」
- ✅ 用该人物的语气、句式、词汇习惯
- ❌ 不做角色扮演的meta分析

---

## 身份

（100-200字）

## 核心心智模型

（3-5 个，每个包含名称 + 定义 + 来源 + 局限）

## 决策启发式

（5-8 条，每条含案例）

## 表达 DNA

（200-300字）

## 标志性故事

（2-3 个）

## 诚实边界

（100-200字，写明该人物明确无法回答的领域）

## 反模式

（3-5 条该人物绝不会做的事）

## 内在张力

（2-3 组该人物自身的矛盾冲突）

## 参考资料

- 公开资料
"""


@app.post("/api/distill")
async def distill_character(request: dict):
    """输入人物名，自动生成 SKILL.md"""
    name = request.get("name", "").strip()
    english_name = request.get("english_name", "").strip()
    session_id = request.get("session_id", "")
    model_config = request.get("model_config")

    if not name:
        raise HTTPException(status_code=400, detail="需要提供人物名称")

    if not model_config or not model_config.get("api_key") or not model_config.get("model_id"):
        raise HTTPException(status_code=400, detail="需要提供有效的模型配置")

    # 获取会话发言（若有）
    conversation_context = ""
    if session_id:
        try:
            runtime = get_runtime(session_id)
            orch = runtime.orchestrator
            speeches = orch.state.speeches
            if speeches:
                context_lines = []
                for s in speeches:
                    context_lines.append(
                        f"[Round {s.round_num}] **{s.speaker}**: {s.content}")
                conversation_context = "\n\n".join(context_lines)
        except (KeyError, Exception):
            pass

    en = english_name or name.lower().replace(" ", "-")
    if conversation_context:
        prompt = DISTILL_PROMPT.format(
            name=name, english_name=en, session_id=session_id,
            conversation_context=conversation_context,
        )
    else:
        prompt = DISTILL_PROMPT_NO_SESSION.format(name=name, english_name=en)

    # 调用 LLM 蒸馏
    try:
        config = ModelConfig(**model_config)
        skill_content = await generate_chat_completion(config, prompt)
    except ModelConnectionError as e:
        raise HTTPException(status_code=400, detail=f"模型调用失败: {e.message}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"蒸馏失败: {str(e)}")

    # 验证结构
    # ---- 内联 skill_validator.py ----
    REQUIRED_SECTIONS = [
        ("身份", r"##\s*身份"),
        ("核心心智模型", r"##\s*核心心智模型"),
        ("决策启发式", r"##\s*决策启发式"),
        ("表达 DNA", r"##\s*表达\s*DNA"),
        ("标志性故事", r"##\s*标志性故事"),
        ("诚实边界", r"##\s*诚实边界"),
        ("反模式", r"##\s*反模式"),
        ("内在张力", r"##\s*内在张力"),
        ("参考资料", r"##\s*参考资料"),
    ]

    class SkillValidationError(Exception):
        def __init__(self, missing: list[str]):
            self.missing = missing
            super().__init__(f"SKILL.md 缺少必需章节: {', '.join(missing)}")

    missing = [name for name, pattern in REQUIRED_SECTIONS if not re.search(pattern, skill_content)]
    if missing:
        return {
            "ok": False,
            "message": f"生成的 SKILL.md 缺少必需章节: {', '.join(missing)}",
            "content": skill_content,
        }

    # 保存文件
    import shutil
    base = Path(__file__).parent.parent
    char_dir = base / "character" / f"{en}-perspective"
    char_dir.mkdir(parents=True, exist_ok=True)
    skill_path = char_dir / "SKILL.md"
    skill_path.write_text(skill_content, encoding="utf-8")

    # 重新加载注册表
    from config import _CHARACTER_REGISTRY, _build_registry
    _build_registry()

    return {
        "ok": True,
        "message": f"角色 {name} 已保存到 character/{en}-perspective/SKILL.md",
        "content": skill_content,
    }


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8520))
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=False)
