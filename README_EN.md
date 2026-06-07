# Roundtable · Multi-Agent Group Chat

> Put Steve Jobs, Richard Feynman, and Zhang Yiming at the same table to discuss your questions.

A multi-agent group chat system built on the [Nuwa Skill framework](https://github.com/alchaincyf/nuwa-skill). Distills the thinking patterns of 22 notable figures into executable AI Skills, enabling multiple characters to discuss, debate, and converge on a single topic—producing structured reports.

## Architecture

```
Browser (Vue 3) ──SSE──→ FastAPI (server.py)
                           │
                    ┌──────┴──────┐
                    │  orchestrator │  Deterministic, no LLM decisions
                    │    (host)     │  5-round prompt orchestration
                    └──────┬──────┘
                           │  per-character prompt
                           │  + system message (protocol + SKILL.md)
                           ▼
                    ┌──────────────┐
                    │   LLM API    │  One call per character
                    │ (OpenAI-compat)│  Stateless, memory-free
                    └──────┬──────┘
                           │  JSON Response (content field only)
                           ▼
                    ┌──────────────┐
                    │  validator   │  Parse + validate
                    └──────────────┘
```

**Core design**: Character behavior is defined by the streamlined `character-agent-protocol.md`, injected into every LLM call's system message. Character agents follow just 3 basic rules (first person, in-character style, no filler), with zero metadata overhead. The host agent handles flow control and research dispatch.

## Quick Start

### Option 1: Web UI (Recommended)

```bash
# Terminal 1: Start backend
cd group-chat
pip install -r requirements.txt
python server.py          # → http://localhost:8520

# Terminal 2: Start frontend
cd frontend
npm install
npm run dev               # → http://localhost:5173
```

Open the browser, configure your API key → select characters → enter a topic → start the roundtable.

### Option 2: Python API

```python
from group_chat.orchestrator import GroupChatOrchestrator
from group_chat.llm_client import generate_chat_completion
from group_chat.response_validator import parse_character_response
from group_chat.models import ModelConfig
import asyncio

async def run():
    config = ModelConfig(
        api_key="sk-xxx",
        base_url="https://api.deepseek.com",
        model_id="deepseek-chat",
        temperature=0.8, max_tokens=4096,
    )
    orch = GroupChatOrchestrator(
        topic="Should I become an indie developer?",
        characters=["Naval", "Paul Graham", "Feynman"],
    )
    orch.setup()
    print(orch.format_opening())

    for r in range(1, 6):
        for i, name in enumerate(orch.speaking_order, 1):
            prompt = orch.build_prompt(r, i)
            raw = await generate_chat_completion(config, prompt)
            parsed = parse_character_response(raw)
            orch.handle_response(r, name, parsed.model_dump())
        orch.state.rounds_completed = r
        if orch.check_convergence()[0]:
            break

    json_path, report_path = orch.finalize()
    print(orch.format_convergence_display())

asyncio.run(run())
```

## Project Structure

```
v2/
├── frontend/                        # Vue 3 + Vite Web UI
│   └── src/
│       ├── components/              # 6 components (nav/characters/chat/status/config/distill)
│       ├── composables/useChat.js   # Frontend state management
│       └── data/index.js            # API client (20+ endpoints)
│
├── group-chat/                      # Python backend
│   ├── server.py                    # FastAPI server (port 8520, SSE streaming)
│   ├── orchestrator.py              # Group chat host (deterministic, lean prompts)
│   ├── session_service.py           # Session management + system message assembly
│   ├── llm_client.py                # OpenAI-compatible LLM client
│   ├── response_validator.py        # LLM JSON response parsing & validation
│   ├── config.py                    # Character registry + topic presets + auto-discovery
│   ├── research_agent.py            # Research dispatcher (approve/decompose/search/inject)
│   ├── web_search.py                # DuckDuckGo search + LLM knowledge fallback
│   ├── report_generator.py          # Markdown report generation
│   ├── storage.py                   # Safe file I/O
│   ├── security_utils.py            # Key masking + path traversal prevention
│   ├── skill_validator.py           # SKILL.md structure validation
│   ├── debug_log.py                 # Debug logging (terminal + file)
│   ├── models.py                    # Pydantic data models
│   ├── requirements.txt
│   ├── character-agent-protocol.md  # Character agent behavior rules (injected into system message)
│   ├── interaction-design.md        # Host ↔ Character communication protocol
│   ├── conversation_logs/           # JSON conversation logs
│   ├── reports/                     # Markdown reports
│   └── tests/                       # pytest unit tests
│
├── character/                       # 22 character Skills
│   ├── steve-jobs-perspective/      # Steve Jobs
│   ├── elon-musk-perspective/       # Elon Musk
│   ├── feynman-perspective/         # Richard Feynman
│   ├── naval-perspective/           # Naval Ravikant
│   └── ... (22 total)
│       ├── SKILL.md                 # 7-layer mental operating system
│       └── references/              # Research source data
│
├── nuwa-skill-main/                 # Nuwa character distillation framework
└── README.md                        # Full Chinese documentation
```

## Available Characters (22)

| Category | Characters |
|----------|-----------|
| Tech & Business | Steve Jobs, Elon Musk, Zhang Yiming, Ma Huateng, Lei Jun, Sam Altman |
| Investing & Decisions | Charlie Munger, Naval Ravikant, Nassim Taleb, Paul Graham |
| Scientific Thinking | Richard Feynman, Ilya Sutskever, Andrej Karpathy |
| Product & Culture | Jack Ma, Cai Haoyu, Liu Wei |
| Other | Donald Trump, Justin Sun, MrBeast, Zhang Xuefeng, Allen Zhang, X Mastery Mentor |

**Adding new characters**: Create a `{name}-perspective/SKILL.md` file under `character/`—no code changes needed. Alternatively, use the Web UI's "Distill New Character" feature for AI-assisted generation.

## Discussion Flow (Fixed 5 Rounds)

Every round, all characters speak in sequence, following just 3 rules: **use first person "I", match the character's style, no filler talk**. Word limits are soft suggestions (R1: 500, R2: 600, R3-5: 500)—exceeding for detailed explanations is fine, and there's no floor.

After a character speaks, any other character mentioned by name can make a brief supplemental response (`_maybe_supplement`).

## Research Feature

Research requests are managed and dispatched by the host agent (via `research_agent.py`), rather than being initiated by individual character agents. Flow: approve → decompose into search dimensions → DuckDuckGo search (3s timeout, fallback to LLM knowledge) → inject results as context announcements in subsequent rounds.

## Core API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/characters` | GET | List all characters |
| `/api/chat/start` | POST | Create new session |
| `/api/chat/{id}/stream` | GET | SSE streaming discussion |
| `/api/chat/{id}/next-round` | POST | Trigger next round (non-streaming) |
| `/api/chat/{id}/finalize` | POST | End session + generate report |
| `/api/chat/{id}/append` | POST | Append follow-up question |
| `/api/chat/{id}/add-characters` | POST | Add characters mid-session |
| `/api/conversations` | GET | List past conversations |
| `/api/reports` | GET | List reports |
| `/api/distill` | POST | Distill a new character |
| `/api/model/test` | POST | Test model connection |
| `/api/health` | GET | Health check |

## Technical Highlights

- **Host agent**: Fully deterministic, zero LLM calls for flow decisions
- **Character agent**: `character-agent-protocol.md` + SKILL.md injected as system message. Protocol streamlined to 3 basic rules—characters speak naturally with no metadata overhead (no mental model tags, stance tracking, etc.)
- **Output format**: Character agents return a single field: `{"content": "what they said"}`
- **Lean prompts**: Each round's prompt carries only 3 rules + word suggestions; the host handles all flow management
- **Streaming**: SSE token-by-token delivery with thinking-stage animation in the frontend
- **Research**: DuckDuckGo search + LLM knowledge fallback, 45s total timeout, dispatched by the host agent
- **Output**: Every discussion generates a JSON log + Markdown report, with support for follow-up questions

## License

MIT
